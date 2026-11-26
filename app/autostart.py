# -*- coding: utf-8 -*-
"""开机自启：注册表 HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run。"""
import os
import sys

_NAME = "Toaster"
_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def _command() -> str:
    if getattr(sys, "frozen", False):
        return '"%s"' % sys.executable
    # 源码运行：用 pythonw 启动 main.py，避免开机弹出控制台
    pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    main = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "main.py"))
    return '"%s" "%s"' % (pyw if os.path.exists(pyw) else sys.executable, main)


def set_enabled(enabled: bool) -> bool:
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
            if enabled:
                winreg.SetValueEx(k, _NAME, 0, winreg.REG_SZ, _command())
            else:
                try:
                    winreg.DeleteValue(k, _NAME)
                except FileNotFoundError:
                    pass
        return True
    except Exception:
        return False
