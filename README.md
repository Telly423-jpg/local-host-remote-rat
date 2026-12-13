# 极简内网远控工具（仅 2 个文件）

只用于你自己的电脑之间，在同一局域网内使用。没有身份验证、没有加密，**不要**把被控端端口暴露到公网或不信任的网络。

## 文件
- `server.py` — 运行在**被控制**的那台电脑上（抓屏、执行鼠标键盘指令）
- `client.py` — 运行在**用来操作**的那台电脑上（看画面、发指令）

## 安装依赖

```bash
pip install mss pyautogui opencv-python numpy --break-system-packages
```

> Windows 上通常不需要 `--break-system-packages`，直接 `pip install mss pyautogui opencv-python numpy` 即可。
> macOS 需要在"系统设置 → 隐私与安全性 → 辅助功能/屏幕录制"里给终端/Python 授权，否则截屏和键鼠控制会被拒绝。
> **Linux 额外需要**：`sudo apt-get install python3-tk`（`pyautogui` 依赖 tkinter，不装的话 `server.py` 直接启动失败）。没有显示管理器的环境下可能看到 `Xlib.xauth: warning, no xauthority details available` 的警告，不影响使用，可以忽略。

## 只有一台电脑？用 127.0.0.1 自测

不需要两台电脑，开两个终端窗口，让它们互相连自己这台机器即可：

**终端 1（模拟被控端）：**
```bash
python server.py 5900
```

**终端 2（模拟控制端）：**
```bash
python client.py 127.0.0.1 5900
```

因为连的是本机回环地址，client 窗口里显示的就是你自己的桌面，鼠标移动/点击也会实际操作这台电脑——效果和真实远控完全一样，只是省了第二台设备，适合先验证代码能不能跑通。

## 两台电脑之间使用

**第一步，在被控端电脑上：**
```bash
python server.py 5900
```
记下这台电脑的内网 IP（Windows: `ipconfig`，Mac/Linux: `ifconfig` 或 `ip addr`）。

**第二步，在控制端电脑上：**
```bash
python client.py 192.168.1.xxx 5900
```
把 `192.168.1.xxx` 换成被控端的真实内网 IP。

## 使用
- 弹出的窗口里，鼠标移动/左右键点击/滚轮会实时转发给被控端
- 窗口获得焦点后，键盘可打印字符会转发；回车/退格/Tab 也支持
- 按 `ESC` 退出控制端窗口

## 已知限制（这是最小可用版本，不是生产级软件）
- 没有密码/加密，任何能连上这个端口的设备都能控制对方电脑 —— 务必只在你信任的内网里用，且用完关掉 server
- 键盘只覆盖了常用可打印字符 + 回车/退格/Tab/ESC，组合键（Ctrl+C 等）、功能键、中文输入法没做
- 单次只支持一个控制端连接
- 画质/帧率简单粗暴（JPEG + 轮询抓屏），没做增量编码，内网环境下够用，广域网会卡
- 如果想要更稳、更安全、功能更全的方案，建议直接用现成的 ToDesk / AnyDesk / RustDesk（RustDesk 是开源的，内网也能部署）

## 防火墙
Windows 首次运行 `server.py` 时系统可能弹防火墙提示，选择"允许"（专用网络即可，不需要公用网络）。
