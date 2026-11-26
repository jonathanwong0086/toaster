# -*- coding: utf-8 -*-
"""常量与默认配置。

title/tags/priority 由发送端 anotifier 设置；本端按 tags/priority 推断类别：
stop(任务完成) / permission(需要你处理) / idle(闲置提醒) / other(其他)。
"""
import os

APP_NAME = "Toaster"

# ntfy 数值优先级（anotifier: needs_input=urgent(5)，其余 default(3)）
PRIO_URGENT = 5
PRIO_DEFAULT = 3

CATEGORIES = ("stop", "permission", "idle", "other")

DEFAULT_CONFIG = {
    "server_url": "https://ntfy.sh",
    "topic": "",
    "token": "",
    "enabled": {"stop": True, "permission": True, "idle": True, "other": True},
    "sound_default": True,
    "sound_urgent_loop": True,
    "pause_all": False,
    "autostart": False,
    "history_size": 200,
}


def appdata_dir() -> str:
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    return os.path.join(base, APP_NAME)


CONFIG_PATH = os.path.join(appdata_dir(), "config.json")
LOG_PATH = os.path.join(appdata_dir(), "app.log")
