# -*- coding: utf-8 -*-
"""进程端口管家

输入端口号（如 8080）或程序名（如 chrome / 微信），查出占用它的进程，
每一行右侧都有一个「停止」按钮，点击即可结束该 PID（含子进程）。

纯标准库实现（tkinter + netstat + PowerShell），无需 pip 安装任何东西。
"""

import ctypes
import json
import os
import re
import subprocess
import sys
import tkinter as tk
from tkinter import messagebox

APP_TITLE = "进程端口管家"
BG = "#F5F6F8"
CARD = "#FFFFFF"
FG = "#1F2329"
MUTED = "#8A9099"
ACCENT = "#1664FF"
DANGER = "#D93026"
BORDER = "#E5E6EB"

FONT = ("Microsoft YaHei UI", 10)
FONT_SM = ("Microsoft YaHei UI", 9)
FONT_B = ("Microsoft YaHei UI", 10, "bold")
FONT_T = ("Microsoft YaHei UI", 14, "bold")

CREATE_NO_WINDOW = 0x08000000

# 结束这些进程会导致系统蓝屏 / 注销，直接拒绝
CRITICAL = {
    "system", "system idle process", "smss.exe", "csrss.exe", "wininit.exe",
    "winlogon.exe", "services.exe", "lsass.exe", "lsaiso.exe",
}

PS_PROCS = r"""
[Console]::OutputEncoding=[System.Text.Encoding]::UTF8
$titles=@{}
try { Get-Process -ErrorAction SilentlyContinue | ForEach-Object { $titles[[int]$_.Id]=$_.MainWindowTitle } } catch {}
$rows = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | ForEach-Object {
  [PSCustomObject]@{
    pid   = [int]$_.ProcessId
    name  = $_.Name
    path  = $_.ExecutablePath
    cmd   = $_.CommandLine
    mem   = $_.WorkingSetSize
    title = $titles[[int]$_.ProcessId]
  }
}
$rows | ConvertTo-Json -Compress -Depth 3
"""


# --------------------------------------------------------------------------- #
# 基础工具
# --------------------------------------------------------------------------- #
def _run(cmd, timeout=30):
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    return subprocess.run(
        cmd,
        capture_output=True,
        creationflags=CREATE_NO_WINDOW,
        startupinfo=startup,
        timeout=timeout,
    )


def _decode(raw):
    for enc in ("utf-8", "gbk"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", "replace")


def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except Exception:
        return False


def list_processes():
    """返回 {pid(str): {name,path,cmd,mem,title}}"""
    try:
        out = _decode(_run(["powershell", "-NoProfile", "-NonInteractive", "-Command", PS_PROCS]).stdout)
        data = json.loads(out) if out.strip() else []
    except Exception:
        return {}
    if isinstance(data, dict):
        data = [data]
    procs = {}
    for row in data:
        pid = str(row.get("pid"))
        procs[pid] = {
            "name": row.get("name") or "",
            "path": row.get("path") or "",
            "cmd": row.get("cmd") or "",
            "mem": row.get("mem") or 0,
            "title": row.get("title") or "",
        }
    return procs


def port_table():
    """返回 (listening, any)：{pid: set(端口)}
    listening 只统计 TCP LISTENING（真正的"占用端口"），any 包含所有已建立连接。
    """
    listening, anyport = {}, {}
    try:
        out = _decode(_run(["netstat", "-ano"]).stdout)
    except Exception:
        return listening, anyport
    for line in out.splitlines():
        parts = line.split()
        if len(parts) < 4 or parts[0].upper() not in ("TCP", "UDP"):
            continue
        proto = parts[0].upper()
        if proto == "TCP":
            if len(parts) < 5:
                continue
            pid, local, state = parts[4], parts[1], parts[3].upper()
        else:
            pid, local, state = parts[3], parts[1], "UDP"
        m = re.search(r":(\d+)$", local)
        if not m:
            continue
        port = int(m.group(1))
        anyport.setdefault(pid, set()).add(port)
        if state == "LISTENING" or proto == "UDP":
            listening.setdefault(pid, set()).add(port)
    return listening, anyport


def kill_pid(pid):
    """结束进程树，返回 (成功?, 提示文本)"""
    try:
        r = _run(["taskkill", "/PID", str(pid), "/T", "/F"])
    except Exception as exc:
        return False, str(exc)
    msg = (_decode(r.stdout or b"") + _decode(r.stderr or b"")).strip()
    return r.returncode == 0, msg


def _fmt_ports(ports):
    if not ports:
        return "—"
    lst = sorted(ports)
    text = ", ".join(str(p) for p in lst[:4])
    if len(lst) > 4:
        text += " …"
    return text


def _truncate(text, limit):
    return text if len(text) <= limit else text[: limit - 1] + "…"


# --------------------------------------------------------------------------- #
# 查询
# --------------------------------------------------------------------------- #
def search(query):
    """按端口或程序名查询，返回 [(pid, name, ports, mem, path, title)]"""
    q = (query or "").strip()
    if not q:
        return []
    procs = list_processes()
    listening, anyport = port_table()
    pids = []

    if q.isdigit():
        num = int(q)
        pids = [pid for pid, ps in listening.items() if num in ps]
        if not pids:                          # 没有监听，退化为"任意连接涉及该端口"
            pids = [pid for pid, ps in anyport.items() if num in ps]
        if not pids and q in procs:           # 输入的就是 PID
            pids = [q]
    else:
        needle = q.lower()
        if needle.endswith(".exe"):
            needle = needle[:-4]
        for pid, info in procs.items():
            haystack = " ".join(
                [info["name"], info["path"], info["cmd"], info["title"]]
            ).lower()
            if needle in haystack:
                pids.append(pid)

    results = []
    for pid in pids:
        info = procs.get(pid, {})
        shown = listening.get(pid) or anyport.get(pid) or set()
        results.append((
            int(pid),
            info.get("name") or "(已退出)",
            shown,
            info.get("mem") or 0,
            info.get("path") or info.get("cmd") or "",
            info.get("title") or "",
        ))
    results.sort(key=lambda r: (0 if r[2] else 1, r[1].lower(), r[0]))
    return results


# --------------------------------------------------------------------------- #
# 界面
# --------------------------------------------------------------------------- #
class App:
    def __init__(self, root):
        self.root = root
        self.rows = []
        self.last_query = ""

        root.title(APP_TITLE)
        root.geometry("1020x640")
        root.minsize(860, 480)
        root.configure(bg=BG)

        self._build_header()
        self._build_toolbar()
        self._build_list()
        self._build_statusbar()

        root.bind("<Return>", lambda e: self.do_search())
        root.bind("<F5>", lambda e: self.refresh())

    # -- 顶部 ------------------------------------------------------------- #
    def _build_header(self):
        bar = tk.Frame(self.root, bg=CARD, height=64)
        bar.pack(fill="x")
        bar.pack_propagate(False)

        tk.Label(bar, text=APP_TITLE, font=FONT_T, bg=CARD, fg=FG).pack(side="left", padx=18)
        tk.Label(
            bar, text="输入端口或程序名 → 定位 PID → 一键停止",
            font=FONT_SM, bg=CARD, fg=MUTED,
        ).pack(side="left", padx=(10, 0))

        self.admin_btn = tk.Button(
            bar, text="以管理员身份重启", font=FONT_SM, bd=0, bg=CARD, fg=ACCENT,
            activebackground=CARD, activeforeground=ACCENT, cursor="hand2",
            command=self.elevate,
        )
        if not is_admin():
            self.admin_btn.pack(side="right", padx=16)
        tk.Frame(self.root, bg=BORDER, height=1).pack(fill="x")

    # -- 搜索栏 ----------------------------------------------------------- #
    def _build_toolbar(self):
        bar = tk.Frame(self.root, bg=BG)
        bar.pack(fill="x", padx=18, pady=(14, 8))

        box = tk.Frame(bar, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        box.pack(side="left", fill="x", expand=True)

        tk.Label(box, text="🔍", font=FONT, bg=CARD, fg=MUTED).pack(side="left", padx=(10, 4))
        self.entry = tk.Entry(
            box, font=FONT, bd=0, bg=CARD, fg=FG, insertbackground=FG,
        )
        self.entry.pack(side="left", fill="x", expand=True, ipady=7)
        self.entry.insert(0, "")
        self.entry.bind("<FocusIn>", self._on_focus_in)
        self.entry.bind("<FocusOut>", self._on_focus_out)
        self.entry.bind("<KeyRelease>", self._sync_placeholder)

        self.placeholder = tk.Label(
            box, text="例如：8080（端口）   chrome / 微信 / java（程序名）",
            font=FONT_SM, bg=CARD, fg=MUTED,
        )
        self.placeholder.place(x=34, y=8)
        self.placeholder.bind("<Button-1>", lambda e: self.entry.focus_set())

        self.search_btn = tk.Button(
            bar, text="查询", font=FONT_B, bd=0, bg=ACCENT, fg="white", width=8,
            activebackground="#0E4FD1", activeforeground="white",
            cursor="hand2", command=self.do_search,
        )
        self.search_btn.pack(side="left", padx=(10, 6), ipady=5)

        tk.Button(
            bar, text="刷新", font=FONT, bd=0, bg=CARD, fg=FG, width=6,
            activebackground="#EDEEF0", cursor="hand2", command=self.refresh,
            highlightbackground=BORDER, highlightthickness=1,
        ).pack(side="left", ipady=5)

    def _sync_placeholder(self, *_):
        if self.entry.get().strip():
            self.placeholder.place_forget()
        else:
            self.placeholder.place(x=34, y=8)

    def _on_focus_in(self, _e):
        self._sync_placeholder()

    def _on_focus_out(self, _e):
        self._sync_placeholder()

    # -- 列表 ------------------------------------------------------------- #
    def _build_list(self):
        wrap = tk.Frame(self.root, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
        wrap.pack(fill="both", expand=True, padx=18, pady=(0, 10))

        head = tk.Frame(wrap, bg="#FAFAFB")
        head.pack(fill="x")
        for text, width in (("程序名", 175), ("PID", 80), ("端口", 140), ("内存", 85)):
            self._cell(head, width, text, fg=MUTED, font=FONT_SM)
        tk.Label(head, text="路径", font=FONT_SM, bg="#FAFAFB", fg=MUTED).pack(
            side="left", fill="x", expand=True
        )
        self._cell(head, 76, "操作", fg=MUTED, font=FONT_SM)
        tk.Frame(wrap, bg=BORDER, height=1).pack(fill="x")

        body = tk.Frame(wrap, bg=CARD)
        body.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(body, bg=CARD, highlightthickness=0)
        self.vsb = tk.Scrollbar(body, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.vsb.set)
        self.vsb.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.inner = tk.Frame(self.canvas, bg=CARD)
        self._win = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")),
        )
        self.canvas.bind(
            "<Configure>", lambda e: self.canvas.itemconfigure(self._win, width=e.width)
        )
        self.canvas.bind("<Enter>", lambda e: self.canvas.bind_all("<MouseWheel>", self._on_wheel))
        self.canvas.bind("<Leave>", lambda e: self.canvas.unbind_all("<MouseWheel>"))

    def _on_wheel(self, event):
        self.canvas.yview_scroll(int(-event.delta / 120), "units")

    @staticmethod
    def _cell(parent, width, text, fg=FG, font=FONT):
        holder = tk.Frame(parent, width=width, height=24, bg=parent["bg"])
        holder.pack(side="left")
        holder.pack_propagate(False)
        lbl = tk.Label(holder, text=text, font=font, bg=holder["bg"], fg=fg, anchor="w")
        lbl.pack(side="left", fill="y")
        return lbl

    # -- 状态栏 ----------------------------------------------------------- #
    def _build_statusbar(self):
        bar = tk.Frame(self.root, bg=BG)
        bar.pack(fill="x", padx=20, pady=(0, 10))
        self.status = tk.Label(bar, text="就绪", font=FONT_SM, bg=BG, fg=MUTED)
        self.status.pack(side="left")
        tk.Label(
            bar, text="● 管理员权限" if is_admin() else "○ 普通权限",
            font=FONT_SM, bg=BG,
            fg="#00A870" if is_admin() else MUTED,
        ).pack(side="right")

    # -- 行为 ------------------------------------------------------------- #
    def set_status(self, text, ok=True):
        self.status.configure(text=text, fg="#00A870" if ok else DANGER)

    def do_search(self):
        query = self.entry.get().strip()
        self._sync_placeholder()
        if not query:
            self.set_status("请先输入端口号或程序名", ok=False)
            return
        self.last_query = query
        self.set_status("查询中…")
        self.root.update_idletasks()
        try:
            results = search(query)
        except Exception as exc:
            self.set_status("查询失败：%s" % exc, ok=False)
            return
        self.render(results)
        if results:
            self.set_status("找到 %d 个进程（来源：%s）" % (len(results), query))
        else:
            self.set_status("没有找到与「%s」匹配的进程或端口" % query, ok=False)

    def refresh(self):
        if self.last_query:
            self.entry.delete(0, "end")
            self.entry.insert(0, self.last_query)
            self.do_search()

    def clear_rows(self):
        for w in self.inner.winfo_children():
            w.destroy()
        self.rows = []

    def render(self, results):
        self.clear_rows()
        if not results:
            tk.Label(
                self.inner, text="没有匹配结果", font=FONT, bg=CARD, fg=MUTED,
            ).pack(pady=40)
            return
        for i, (pid, name, ports, mem, path, title) in enumerate(results):
            self._add_row(i, pid, name, ports, mem, path, title)

    def _add_row(self, index, pid, name, ports, mem, path, title):
        row = tk.Frame(self.inner, bg=CARD, height=34)
        row.pack(fill="x")
        row.pack_propagate(False)

        self._cell(row, 175, _truncate(name, 22), font=FONT)
        self._cell(row, 80, str(pid), fg=MUTED)
        self._cell(row, 140, _fmt_ports(ports), fg=MUTED)
        self._cell(row, 85, "%.0f MB" % (mem / 1048576.0) if mem else "—", fg=MUTED)

        tip = path or "（无法读取路径，可能需要管理员权限）"
        path_lbl = tk.Label(
            row, text=_truncate(tip, 96), font=FONT_SM, bg=CARD, fg=MUTED, anchor="w",
        )
        path_lbl.pack(side="left", fill="x", expand=True)

        btn = tk.Button(
            row, text="停止", font=FONT_SM, bd=0, bg="#FDECEA", fg=DANGER, width=7,
            activebackground=DANGER, activeforeground="white", cursor="hand2",
            command=lambda: self.on_stop(pid, name),
        )
        btn.pack(side="left", padx=(6, 10), pady=5)

        sep = tk.Frame(self.inner, bg=BORDER, height=1)
        sep.pack(fill="x")

        for widget in (row, path_lbl):
            widget.bind("<Enter>", lambda e, r=row: self._hover(r, True))
            widget.bind("<Leave>", lambda e, r=row: self._hover(r, False))

        self.rows.append(row)

    @staticmethod
    def _hover(row, on):
        color = "#F7F8FA" if on else CARD
        row.configure(bg=color)
        for child in row.winfo_children():
            try:
                child.configure(bg=color)
            except tk.TclError:
                pass

    def on_stop(self, pid, name):
        if pid in (0, 4):
            messagebox.showwarning(APP_TITLE, "PID %d 是系统核心进程，不允许结束。" % pid)
            return
        if pid == os.getpid():
            messagebox.showwarning(APP_TITLE, "不能结束工具自己。")
            return
        if (name or "").lower() in CRITICAL:
            if not messagebox.askyesno(
                APP_TITLE,
                "「%s」是系统关键进程，结束它可能导致蓝屏或强制注销。\n确定继续吗？" % name,
                icon="warning",
            ):
                return
        if (name or "").lower() in ("deepseek harness.exe", "dsh.exe"):
            if not messagebox.askyesno(
                APP_TITLE,
                "「%s」是当前 AI 助手主程序，结束它会让正在进行的会话中断。\n确定继续吗？" % name,
                icon="warning",
            ):
                return
        if not messagebox.askyesno(
            APP_TITLE,
            "确定结束「%s」（PID %d）吗？\n未保存的数据会丢失。" % (name, pid),
            icon="warning",
        ):
            return

        ok, msg = kill_pid(pid)
        if ok:
            self.set_status("已结束 %s（PID %d）" % (name, pid))
            self.refresh()
        else:
            lower = msg.lower()
            if "拒绝访问" in msg or "access is denied" in lower or "5" == str(msg):
                self.set_status("结束失败：权限不足", ok=False)
                if messagebox.askyesno(
                    APP_TITLE,
                    "结束该进程需要管理员权限。\n是否以管理员身份重新打开本工具？",
                ):
                    self.elevate()
            else:
                self.set_status("结束失败：%s" % (msg or "未知错误"), ok=False)

    def elevate(self):
        script = os.path.abspath(__file__)
        params = '"%s"' % script
        try:
            ctypes.windll.shell32.ShellExecuteW(
                None, "runas", sys.executable, params, os.path.dirname(script), 1
            )
            self.root.destroy()
        except Exception as exc:
            messagebox.showerror(APP_TITLE, "提权失败：%s" % exc)


def main():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
