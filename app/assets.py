# -*- coding: utf-8 -*-
import os
import sys


def base_dir() -> str:
    # PyInstaller 打包后资源在 sys._MEIPASS 下
    if getattr(sys, "frozen", False):
        return getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    return os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))


def asset_path(name: str) -> str:
    return os.path.join(base_dir(), "assets", name)
