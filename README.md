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

## 让 AI agent 帮你装

把下面对应的小节发给那台电脑上的 agent（Claude Code / Codex），让它照做。两台电脑要用同一个 topic，所以先装 agent 电脑，拿到 topic 再装这台。

### 给 agent 电脑上的 agent：安装 anotifier

目标：让本机的 Claude Code / Codex 在任务完成或需要用户回复时，把事件推到 ntfy 的一个 topic。所有命令在 PowerShell 里执行。

1. 检查 Node.js 18 或更高版本：`node -v`。没有就装：`winget install -e --id OpenJS.NodeJS.LTS`，装完开一个新的 PowerShell。
2. 确定 topic。如果 `~\.anotifier\config.json` 已存在且 `ntfy.topic` 非空，沿用它；否则生成一个：
   ```powershell
   $topic = "toaster-" + [guid]::NewGuid().ToString("N")
   ```
3. 非交互运行安装向导。向导在 stdin 不是终端时按行读取答案，顺序是：是否启用 ntfy、服务器、topic。
   ```powershell
   npm i -g anotifier
   "y`nhttps://ntfy.sh`n$topic" | anotifier setup
   ```
   如果向导先问是否重建损坏的配置，在最前面多加一行 `y`。如果报错说没检测到任何 AI 工具，停下来告诉用户。
4. 检查 `~\.anotifier\config.json`：`ntfy.enabled` 为 `true`，`ntfy.server` 为 `https://ntfy.sh`，`ntfy.topic` 为上面的值。不要把 `ntfy.richContent` 改成 `true`，否则会话内容会发到公共服务器。
5. 验证：运行 `anotifier status` 确认 hooks 已安装，运行 `anotifier test ntfy` 发一条测试消息。出问题时运行 `anotifier doctor --deep`。
6. 告诉用户：
   - topic 的值（提醒用户它相当于密码，不要公开）；
   - 需要完全退出并重新打开 Claude 桌面端和 ChatGPT 桌面端，hooks 才会生效。

### 给这台电脑上的 agent：安装 Toaster

目标：在本机安装 Toaster 托盘程序，订阅用户提供的 topic。所有命令在 PowerShell 里执行。开始前向用户要 topic（agent 电脑那边得到的值），下文记为 `$topic`。

1. 下载最新 release 并解压到 `%LOCALAPPDATA%\Programs\Toaster`：
   ```powershell
   $rel = Invoke-RestMethod https://api.github.com/repos/jonathanwong0086/toaster/releases/latest
   $url = ($rel.assets | Where-Object name -like "*win64.zip" | Select-Object -First 1).browser_download_url
   $zip = Join-Path $env:TEMP "Toaster.zip"
   Invoke-WebRequest $url -OutFile $zip
   $dest = Join-Path $env:LOCALAPPDATA "Programs"
   Get-Process Toaster -ErrorAction SilentlyContinue | Stop-Process
   Expand-Archive $zip -DestinationPath $dest -Force
   $exe = Join-Path $dest "Toaster\Toaster.exe"
   ```
2. 写配置文件。必须是不带 BOM 的 UTF-8，否则 Toaster 读不出来：
   ```powershell
   $dir = Join-Path $env:APPDATA "Toaster"
   New-Item -ItemType Directory -Force $dir | Out-Null
   $json = @{ server_url = "https://ntfy.sh"; topic = $topic; autostart = $true } | ConvertTo-Json
   [IO.File]::WriteAllText((Join-Path $dir "config.json"), $json, (New-Object Text.UTF8Encoding $false))
   ```
   如果文件已存在，只改 `topic`、`server_url`、`autostart` 三个字段，保留其他字段。
3. 设置开机自启：
   ```powershell
   Set-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\Run" -Name Toaster -Value "`"$exe`""
   ```
4. 启动：`Start-Process $exe`。等几秒，`%APPDATA%\Toaster\app.log` 里应出现 `订阅状态: connected`。
5. 发一条测试消息：
   ```powershell
   Invoke-RestMethod -Method Post -Uri "https://ntfy.sh/$topic" -Headers @{ Title = "Toaster test"; Tags = "white_check_mark" } -Body "hello"
   ```
   屏幕右下角应出现一条不会自动消失的通知。没出现就看日志，并按上面"通知不出现？"一节排查；首次启动时开始菜单快捷方式刚创建，可能需要退出 Toaster 再启动一次。
6. 让用户确认看到了通知，并在 设置 → 系统 → 通知 里确认 "Toaster" 处于开启状态。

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
