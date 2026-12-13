"""
远控 - 控制端（运行在你用来操作的这台电脑上）
用法: python client.py <被控端IP> [端口，默认 5900]
窗口内：鼠标移动/点击/滚轮会转发到对方；键盘聚焦窗口后输入会转发（支持可打印字符+常用按键）。
按 ESC 退出。
"""
import sys
import socket
import struct
import json
import threading

import cv2
import numpy as np

if len(sys.argv) < 2:
    print("用法: python client.py <被控端IP> [端口]")
    sys.exit(1)

HOST = sys.argv[1]
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 5900

sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
sock.connect((HOST, PORT))
print(f"[*] 已连接 {HOST}:{PORT}")

send_lock = threading.Lock()


def send_cmd(cmd: dict):
    try:
        with send_lock:
            sock.sendall((json.dumps(cmd) + "\n").encode("utf-8"))
    except Exception:
        pass


def recv_exact(n):
    buf = b""
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            return None
        buf += chunk
    return buf


WINDOW = "Remote Control (ESC to quit)"
cv2.namedWindow(WINDOW)

BTN_MAP = {cv2.EVENT_LBUTTONDOWN: "left", cv2.EVENT_RBUTTONDOWN: "right"}


def on_mouse(event, x, y, flags, param):
    if event == cv2.EVENT_MOUSEMOVE:
        send_cmd({"t": "move", "x": x, "y": y})
    elif event in (cv2.EVENT_LBUTTONDOWN, cv2.EVENT_RBUTTONDOWN):
        send_cmd({"t": "down", "x": x, "y": y, "btn": BTN_MAP[event]})
    elif event in (cv2.EVENT_LBUTTONUP, cv2.EVENT_RBUTTONUP):
        btn = "left" if event == cv2.EVENT_LBUTTONUP else "right"
        send_cmd({"t": "up", "x": x, "y": y, "btn": btn})
    elif event == cv2.EVENT_MOUSEWHEEL:
        dy = 1 if flags > 0 else -1
        send_cmd({"t": "scroll", "dy": dy * 20})


cv2.setMouseCallback(WINDOW, on_mouse)

# 常用按键映射（OpenCV waitKey 返回的是按键码，范围有限，覆盖可打印字符 + 回车/退格/方向键够用）
SPECIAL_KEYS = {
    13: "enter",
    8: "backspace",
    27: "esc",
    9: "tab",
}


def main():
    while True:
        header = recv_exact(4)
        if header is None:
            print("[-] 连接已断开")
            break
        (length,) = struct.unpack(">I", header)
        data = recv_exact(length)
        if data is None:
            break
        frame = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
        if frame is None:
            continue
        cv2.imshow(WINDOW, frame)

        key = cv2.waitKey(1) & 0xFF
        if key == 255:
            continue
        if key == 27:  # ESC 退出
            break
        if key in SPECIAL_KEYS:
            send_cmd({"t": "key", "key": SPECIAL_KEYS[key]})
        elif 32 <= key <= 126:
            send_cmd({"t": "text", "s": chr(key)})

    cv2.destroyAllWindows()
    sock.close()


if __name__ == "__main__":
    main()
