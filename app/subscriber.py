# -*- coding: utf-8 -*-
"""ntfy 流式订阅线程。

GET <url>/<topic>/json（long-poll），逐行解析；断线指数退避；
心跳看门狗：ntfy 每 ~30s 发 keepalive，>90s 无任何行即强制重连。
连接由本机主动发起 -> 天然穿透 NAT，无需开端口。
"""
import json
import logging
import threading
import time
import traceback

import requests

log = logging.getLogger("toaster.subscriber")

# 退避参数：错误越多间隔越长，避免 hammer ntfy 触发 429。
_BACKOFF_MIN = 2.0
_BACKOFF_MAX = 300.0
_BACKOFF_FACTOR = 2.0
# 429 专用：直接跳到较大间隔。
_BACKOFF_429 = 30.0

# 断线重连时最多补收多久前的消息（睡眠唤醒后不回放太旧的）
_CATCHUP_MAX_S = 600

# anotifier 的英文消息模板 -> 中文（见 anotifier src/router.mjs）
_ZH = (
    ("Needs your permission", "等你授权"),
    ("Needs your input", "等你回复"),
    ("Needs your attention", "需要你处理"),
    ("Needs you to resume", "等你恢复（用量限额已重置）"),
    ("Background agent finished", "后台 agent 已完成"),
    ("Resumed after the usage limit", "用量限额重置后已继续"),
    ("Stopped at the usage limit", "已达用量限额，已停止"),
    ("Task complete", "任务完成"),
    ("Task failed", "任务失败"),
    ("Session started", "会话已开始"),
    ("(took ", "（耗时 "),
)


def to_zh(text: str) -> str:
    for en, zh in _ZH:
        text = text.replace(en, zh)
    if "（耗时 " in text and text.endswith(")"):
        text = text[:-1] + "）"
    return text


def category_of(tags, priority: int) -> str:
    tags = tags or []
    if "white_check_mark" in tags:
        return "stop"
    if "hourglass_flowing_sand" in tags:
        return "idle"
    if "bell" in tags or priority >= 5:
        return "permission"
    return "other"


class NtfySubscriber(threading.Thread):
    def __init__(self, config, on_message, on_status):
        super().__init__(daemon=True, name="ntfy-subscriber")
        self._cfg = config
        self._on_message = on_message  # callable(item: dict)
        self._on_status = on_status    # callable(status: str)
        self._stop_evt = threading.Event()
        self._resp = None
        self._guard = None  # 当前轮的 watchdog 协调 Event
        self._lock = threading.Lock()
        self._last_id = None
        self._last_ts = 0.0

    def stop(self) -> None:
        self._stop_evt.set()
        with self._lock:
            resp = self._resp
            guard = self._guard
        if guard is not None:
            try:
                guard.set()
            except Exception:
                pass
        try:
            if resp is not None:
                resp.close()
        except Exception:
            pass

    def run(self) -> None:
        backoff = _BACKOFF_MIN
        while not self._stop_evt.is_set():
            ok = False
            try:
                self._on_status("connecting")
                resp = requests.get(
                    self._stream_url(),
                    stream=True,
                    headers=self._headers(),
                    timeout=(10, 90),
                )
                resp.raise_for_status()
                with self._lock:
                    self._resp = resp
                    # 每轮新建一个 guard，旧 guard 置位后旧 watchdog 自然退出。
                    if self._guard is not None:
                        try:
                            self._guard.set()
                        except Exception:
                            pass
                    self._guard = threading.Event()
                    guard = self._guard
                self._on_status("connected")
                # 成功建连后重置退避（但保留最小值），交给心跳看门狗。
                backoff = _BACKOFF_MIN
                last_line_ts = [time.monotonic()]
                threading.Thread(
                    target=self._watchdog,
                    args=(resp, last_line_ts, guard),
                    daemon=True,
                ).start()
                for line in _iter_lines_unbuffered(resp):
                    if self._stop_evt.is_set():
                        break
                    last_line_ts[0] = time.monotonic()
                    if not line:
                        continue  # keepalive 空行
                    self._on_line(line)
                ok = True
            except Exception as e:
                if self._stop_evt.is_set():
                    break
                # 完整 traceback，便于定位偶发错误（如历史 _ThreadHandle TypeError）。
                log.warning("subscribe error: %s\n%s", repr(e), traceback.format_exc())
                self._on_status("reconnecting")
                # 429 / 其它限流直接跳到较大退避。
                if _is_rate_limited(e):
                    backoff = max(backoff, _BACKOFF_429)
                    log.warning("被限流(429)，%ss 后重试", int(backoff))
            finally:
                with self._lock:
                    resp = self._resp
                    guard = self._guard
                    self._resp = None
                if guard is not None:
                    try:
                        guard.set()
                    except Exception:
                        pass
                try:
                    if resp is not None:
                        resp.close()
                except Exception:
                    pass
            if self._stop_evt.is_set():
                break
            if ok:
                # 正常流结束（服务器关流）也按退避重连。
                backoff = _BACKOFF_MIN
            time.sleep(backoff)
            backoff = min(backoff * _BACKOFF_FACTOR, _BACKOFF_MAX)

    def _stream_url(self) -> str:
        base = (self._cfg.server_url or "https://ntfy.sh").rstrip("/")
        # 首次只取近 1 秒避免回放历史；重连时从上一条消息之后补收断线期间的消息
        if self._last_id and time.time() - self._last_ts < _CATCHUP_MAX_S:
            since = self._last_id
        else:
            since = "1s"
        return "%s/%s/json?since=%s" % (base, self._cfg.topic, since)

    def _headers(self) -> dict:
        h = {}
        if self._cfg.token:
            h["Authorization"] = "Bearer " + self._cfg.token
        return h

    def _watchdog(self, resp, last_line_ts, guard) -> None:
        """守护某一轮的具体 resp。guard 被置位即本轮结束，退出。"""
        while not self._stop_evt.is_set():
            if guard.is_set():
                return
            time.sleep(15)
            if self._stop_evt.is_set() or guard.is_set():
                return
            if time.monotonic() - last_line_ts[0] > 90:
                log.warning("watchdog: 无数据 >90s，强制重连")
                try:
                    resp.close()
                except Exception:
                    pass
                return

    # 注意：方法名不能叫 _handle —— Python 3.13 的 threading.Thread.__init__
    # 会设置实例属性 self._handle（_thread._ThreadHandle），会覆盖同名方法，
    # 导致 self._handle(line) 报 "_thread._ThreadHandle object is not callable"。
    def _on_line(self, line: str) -> None:
        try:
            m = json.loads(line)
        except Exception:
            return
        if m.get("event") != "message":
            return
        self._last_id = m.get("id")
        self._last_ts = time.time()
        prio = int(m.get("priority") or 3)
        item = {
            "title": m.get("title") or "Toaster",
            "body": to_zh(m.get("message") or ""),
            "priority": prio,
            "category": category_of(m.get("tags"), prio),
        }
        try:
            self._on_message(item)
        except Exception as e:
            log.exception("on_message failed: %r", e)


def _iter_lines_unbuffered(resp):
    # requests 的 iter_lines 会攒满缓冲区才吐数据，短消息会被卡住；read1 有数据就返回
    raw = resp.raw
    raw.decode_content = True
    buf = b""
    while True:
        chunk = raw.read1(65536)
        if not chunk:
            break
        buf += chunk
        *lines, buf = buf.split(b"\n")
        for line in lines:
            yield line.decode("utf-8", errors="replace").strip()
    if buf.strip():
        yield buf.decode("utf-8", errors="replace").strip()


def _is_rate_limited(e: BaseException) -> bool:
    """识别 ntfy.sh 429 限流（requests 的 HTTPError，状态码 429）。"""
    if isinstance(e, requests.HTTPError):
        resp = getattr(e, "response", None)
        if resp is not None and resp.status_code == 429:
            return True
    return getattr(e, "status_code", None) == 429
