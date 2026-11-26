<p align="center"><img src="assets/logo.png" width="128" alt="Toaster logo"></p>

# Toaster

Windows 托盘小程序：另一台电脑上的 Claude Code / Codex 跑完任务或等你回复时，在这台电脑右下角弹出 Windows 原生通知，一直显示到你点掉为止。

消息链路：跑 agent 的电脑装 [anotifier](https://github.com/DevinoSolutions/anotifier-for-claude-codex-cursor)，它把事件推到 [ntfy](https://ntfy.sh) 的一个 topic；Toaster 订阅同一个 topic。手机装 ntfy App 订阅同一个 topic 也能收到。

```
agent 电脑 (Claude Code / Codex hooks) → anotifier → ntfy.sh/<topic> → Toaster（这台电脑）
                                                                  → ntfy App（手机）
```

两台电脑不需要在同一局域网，也不用开端口。

## 安装

1. 从 [Releases](https://github.com/jonathanwong0086/toaster/releases) 下载 `Toaster-<版本>-win64.zip`，解压到任意位置（例如 `D:\Apps\Toaster`）。
2. 运行 `Toaster.exe`。首次启动会弹设置框，填入 ntfy topic，服务器保持 `https://ntfy.sh`。
3. 托盘图标右键，勾选"开机自启"。

只支持 Windows 10/11 64 位。

## 配置 agent 电脑

1. 安装 anotifier，按向导开启 ntfy 推送。
2. 在 anotifier 配置里找到 `ntfy.topic`，把这个值填进 Toaster。

topic 相当于密码，任何知道它的人都能给你发消息或读你的消息。用一个长的随机字符串。

## 手机（可选）

安装 ntfy App（[Google Play](https://play.google.com/store/apps/details?id=io.heckel.ntfy) / [F-Droid](https://f-droid.org/packages/io.heckel.ntfy/)），订阅同一个 topic。

## 通知

| anotifier 事件 | 标题前缀 | 声音 |
|---|---|---|
| 任务完成 | ✅ | 系统默认提示音 |
| 等你回复 / 授权 | 🚨 | 循环闹铃直到关闭（设置里可关） |
| 闲置提醒 | 💬 | 系统默认提示音 |
| 其他（后台 agent 完成、用量提醒等） | 🔔 | 系统默认提示音 |

所有通知都停在屏幕上，点"关闭"或 × 才消失。anotifier 的英文消息会翻译成中文。设置里可以按类别关闭某类通知，托盘菜单里有历史记录和"暂停全部"。

电脑睡眠或断网后重连，会补收断线期间（最多 10 分钟内）的消息。

## 通知不出现？

- Toaster 启动时会在开始菜单建一个 "Toaster" 快捷方式。Windows 靠它识别通知来源，没有它通知会被静默丢弃。删了也没关系，下次启动会重建。
- 检查 设置 → 系统 → 通知 里 "Toaster" 是否开启，以及是否开了勿扰。
- 托盘图标是红色 "!" 表示没连上 ntfy，看日志。

## 文件位置

- 配置：`%APPDATA%\Toaster\config.json`
- 日志：`%APPDATA%\Toaster\app.log`

## 从源码运行 / 打包

需要 Python 3.12。

```bat
py -3.12 -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python main.py
```

打包：运行 `build.bat`，产物在 `dist\Toaster\`，整个文件夹一起拷贝。

## 致谢

托盘、订阅和设置界面代码改自 [Oreofilling/claude-notify](https://github.com/Oreofilling/claude-notify)（MIT）。

## License

MIT
