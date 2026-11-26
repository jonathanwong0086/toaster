# -*- coding: utf-8 -*-
"""Windows 原生 toast 通知（WinRT）。

scenario="reminder" + 一个按钮：toast 常驻屏幕，直到点按钮或 ×。
非打包程序必须有一个带同名 AUMID 的开始菜单快捷方式，否则 toast 被系统静默丢弃。
"""
import logging
import os
import subprocess
import sys
import threading
from xml.sax.saxutils import escape

from winrt.windows.data.xml.dom import XmlDocument
from winrt.windows.ui.notifications import ToastNotification, ToastNotificationManager

from .assets import asset_path, base_dir
from .constants import APP_NAME, PRIO_URGENT

log = logging.getLogger("toaster.notifier")

AUMID = APP_NAME
_ICON = {"stop": "✅", "permission": "🚨", "idle": "💬", "other": "🔔"}

_lock = threading.Lock()
_notifier = None


_LOGO_URI = "file:///" + asset_path("logo.png").replace("\\", "/")


def ensure_shortcut() -> None:
    icon = asset_path("Toaster.ico")
    if getattr(sys, "frozen", False):
        target, args = sys.executable, ""
    else:
        exe = sys.executable
        pyw = os.path.join(os.path.dirname(exe), "pythonw.exe")
        target = pyw if os.path.exists(pyw) else exe
        args = '"%s"' % os.path.join(base_dir(), "main.py")
    ps = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"),
                      "System32", "WindowsPowerShell", "v1.0", "powershell.exe")
    cmd = [ps, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
           "-File", os.path.join(base_dir(), "shortcut.ps1"),
           "-Target", target, "-Arguments", args, "-Icon", icon, "-Aumid", AUMID]
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=30, creationflags=0x08000000)
        if r.returncode:
            log.warning("创建开始菜单快捷方式失败: %s", r.stderr.decode("gbk", "replace"))
    except Exception as e:
        log.warning("创建开始菜单快捷方式失败: %r", e)


def _get_notifier():
    global _notifier
    with _lock:
        if _notifier is None:
            _notifier = ToastNotificationManager.create_toast_notifier_with_id(AUMID)
        return _notifier


def _audio_xml(urgent: bool, cfg) -> str:
    if urgent:
        if cfg is None or cfg.sound_urgent_loop:
            return '<audio src="ms-winsoundevent:Notification.Looping.Alarm" loop="true"/>'
        return '<audio src="ms-winsoundevent:Notification.Reminder"/>'
    if cfg is not None and not cfg.sound_default:
        return '<audio silent="true"/>'
    return '<audio src="ms-winsoundevent:Notification.Default"/>'


def show(title: str, body: str, priority: int = 3, config=None,
         category: str = "other") -> None:
    cfg = config
    if cfg is not None and cfg.pause_all:
        log.info("pause_all=on，跳过: %s", title)
        return

    urgent = category == "permission" or priority >= PRIO_URGENT
    icon = _ICON.get("permission" if urgent else category, _ICON["other"])
    xml = (
        '<toast scenario="reminder">'
        '<visual><binding template="ToastGeneric">'
        '<text>%s %s</text><text>%s</text>'
        '<image placement="appLogoOverride" src="%s"/>'
        '</binding></visual>'
        '<actions><action content="关闭" arguments="dismiss" activationType="system"/></actions>'
        '%s</toast>'
    ) % (icon, escape(title), escape(body), escape(_LOGO_URI, {'"': "&quot;"}),
         _audio_xml(urgent, cfg))

    try:
        doc = XmlDocument()
        doc.load_xml(xml)
        _get_notifier().show(ToastNotification(doc))
        log.info("[toast] cat=%s prio=%s | %s", category, priority, title)
    except Exception as e:
        log.warning("[toast-fail] %r | %s", e, title)
