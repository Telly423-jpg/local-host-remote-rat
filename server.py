"""
远控 - 被控端（运行在要被远程控制的那台电脑上）
用法: python server.py [监听端口，默认 5900]
仅限内网使用，默认不做身份验证，请勿暴露到公网。
"""
import sys
import socket
import struct
import threading
import json

import mss
import cv2
import numpy as np
import pyautogui

pyautogui.FAILSAFE = False
HOST = "0.0.0.0"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 5900
JPEG_QUALITY = 60  # 越低越流畅，越高越清晰


def recv_exact(sock, n):
    buf = b""
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            return None
        buf += chunk
    return buf


def handle_control(conn):
    """接收并执行控制端发来的鼠标/键盘指令"""
    buf = b""
    try:
        while True:
            data = conn.recv(4096)
            if not data:
                break
            buf += data
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                if not line:
                    continue
                try:
                    cmd = json.loads(line.decode("utf-8"))
                except Exception:
                    continue
                apply_command(cmd)
    except Exception:
        pass


def apply_command(cmd):
    t = cmd.get("t")
    if t == "move":
        pyautogui.moveTo(cmd["x"], cmd["y"], _pause=False)
    elif t == "click":
        pyautogui.click(cmd["x"], cmd["y"], button=cmd.get("btn", "left"), _pause=False)
    elif t == "down":
        pyautogui.mouseDown(cmd["x"], cmd["y"], button=cmd.get("btn", "left"), _pause=False)
    elif t == "up":
        pyautogui.mouseUp(cmd["x"], cmd["y"], button=cmd.get("btn", "left"), _pause=False)
    elif t == "scroll":
        pyautogui.scroll(cmd["dy"], _pause=False)
    elif t == "key":
        try:
            pyautogui.press(cmd["key"], _pause=False)
        except Exception:
            pass
    elif t == "text":
        pyautogui.typewrite(cmd["s"], _pause=False)


def handle_client(conn, addr):
    print(f"[+] 控制端已连接: {addr}")
    conn_control = conn  # 同一条连接，复用：先起线程收控制指令，再主线程发画面
    stop = threading.Event()

    def ctrl_thread():
        handle_control(conn_control)
        stop.set()

    threading.Thread(target=ctrl_thread, daemon=True).start()

    try:
        with mss.mss() as sct:
            monitor = sct.monitors[1]  # 主显示器
            while not stop.is_set():
                img = np.array(sct.grab(monitor))
                img = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
                ok, jpg = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY])
                if not ok:
                    continue
                payload = jpg.tobytes()
                header = struct.pack(">I", len(payload))
                conn.sendall(header + payload)
    except Exception as e:
        print(f"[-] 连接断开: {e}")
    finally:
        conn.close()
        print(f"[-] 控制端已断开: {addr}")


def main():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((HOST, PORT))
    srv.listen(1)
    print(f"[*] 被控端已启动，监听 0.0.0.0:{PORT}（仅限内网）")
    while True:
        conn, addr = srv.accept()
        handle_client(conn, addr)  # 单连接阻塞即可，内网个人用够用


if __name__ == "__main__":
    main()
