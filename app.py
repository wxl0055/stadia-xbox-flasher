#!/usr/bin/env python3
"""Stadia Xbox flasher GUI.

This build is intentionally safe: it verifies the project firmware manifest
and exposes the device/fuse workflow, but the real USB/SDP backend is not
enabled until G0 is passed and device access is separately authorized. The
GUI shows the real backend as unavailable until then.
"""
from __future__ import annotations

import sys
import tkinter as tk
import webbrowser
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from core.device import DeviceBackend, DeviceInfo, UnavailableBackend
from core.fuse_policy import FuseAction, evaluate_fuse
from core.manifest import FirmwareEntry, ManifestError, find_entry, load_manifest

PROJECT_URL = "https://github.com/wxl0055/stadia-xbox-controller-firmware"

BG = "#FFFFFF"
CARD = "#FFFFFF"
BORDER = "#E5E7EB"
TEXT = "#111827"
MUTED = "#6B7280"
GREEN = "#107C10"
GREEN_DARK = "#0B5A0B"
RED = "#B91C1C"
RED_DARK = "#991B1B"
SOFT = "#F3F4F6"
SOFT_HOVER = "#E5E7EB"


class RoundedCard(tk.Frame):
    """A white card with a rounded border drawn on a canvas."""

    def __init__(self, parent: tk.Widget, *, padding: int = 14, radius: int = 16) -> None:
        super().__init__(parent, bg=BG)
        self.padding = padding
        self.radius = radius
        self.canvas = tk.Canvas(self, bg=BG, highlightthickness=0, bd=0)
        self.canvas.pack(fill="both", expand=True)
        self.inner = tk.Frame(self.canvas, bg=CARD)
        self._window = self.canvas.create_window(
            (padding, padding), window=self.inner, anchor="nw"
        )
        self._height = 0
        self.inner.bind("<Configure>", self._on_inner)
        self.canvas.bind("<Configure>", self._on_canvas)

    def _on_inner(self, _event: tk.Event | None = None) -> None:
        height = self.inner.winfo_reqheight() + 2 * self.padding
        if height != self._height:
            self._height = height
            self.canvas.configure(height=height)
        self._draw()

    def _on_canvas(self, _event: tk.Event | None = None) -> None:
        width = self.canvas.winfo_width()
        if width > 1:
            self.canvas.itemconfigure(self._window, width=width - 2 * self.padding)
        self._draw()

    def _draw(self) -> None:
        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()
        if width <= 2 or height <= 2:
            return
        self.canvas.delete("card")
        self.canvas.create_polygon(
            self._points(width, height),
            smooth=True,
            splinesteps=24,
            fill=CARD,
            outline=BORDER,
            width=1,
            tags="card",
        )
        self.canvas.tag_lower("card")

    def _points(self, width: int, height: int) -> list[int]:
        r = self.radius
        w = width - 1
        h = height - 1
        return [
            r, 1, w - r, 1, w, 1, w, r,
            w, h - r, w, h, w - r, h, r, h,
            1, h, 1, h - r, 1, r, 1, 1, r, 1,
        ]


class FlasherApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Stadia Xbox 刷机工具")
        self.configure(bg=BG)
        self._set_window_icon()
        self.geometry("980x820")
        self.minsize(900, 720)

        self.backend: DeviceBackend = UnavailableBackend()
        self.entries: list[FirmwareEntry] = []
        self.selected: FirmwareEntry | None = None
        self.selected_data: bytes | None = None
        self.info: DeviceInfo | None = None
        self.risk_accepted = False

        self._setup_styles()
        self._build_ui()
        self._log("工具启动。真实设备后端未启用。")
        self._load_firmware()
        self.refresh_device()

    # ---------------------------------------------------------------- UI

    def _set_window_icon(self) -> None:
        candidates = (
            Path(__file__).resolve().parent / "assets" / "app.ico",
            Path(sys.executable).resolve().parent / "assets" / "app.ico",
        )
        for icon in candidates:
            if icon.is_file():
                try:
                    self.iconbitmap(str(icon))
                    return
                except tk.TclError:
                    pass

    def _open_project(self) -> None:
        webbrowser.open(PROJECT_URL)

    def _setup_styles(self) -> None:
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(".", font=("Segoe UI", 9))
        style.configure("TFrame", background=BG)
        style.configure("TButton", font=("Segoe UI", 9), borderwidth=0, focusthickness=0)

        style.configure(
            "Accent.TButton",
            background=GREEN,
            foreground="#FFFFFF",
            padding=(14, 7),
        )
        style.map(
            "Accent.TButton",
            background=[("active", GREEN_DARK), ("disabled", SOFT)],
            foreground=[("disabled", "#9CA3AF")],
        )

        style.configure(
            "Secondary.TButton",
            background=SOFT,
            foreground=TEXT,
            padding=(12, 7),
        )
        style.map(
            "Secondary.TButton",
            background=[("active", SOFT_HOVER), ("disabled", "#F9FAFB")],
            foreground=[("disabled", "#9CA3AF")],
        )

        style.configure(
            "Danger.TButton",
            background=RED,
            foreground="#FFFFFF",
            padding=(14, 7),
        )
        style.map(
            "Danger.TButton",
            background=[("active", RED_DARK), ("disabled", SOFT)],
            foreground=[("disabled", "#9CA3AF")],
        )

    def _build_ui(self) -> None:
        footer = tk.Frame(self, bg=BG, padx=24, pady=12)
        footer.pack(side="bottom", fill="x")
        tk.Frame(footer, bg=BORDER, height=1).pack(fill="x", pady=(0, 10))

        link_row = tk.Frame(footer, bg=BG)
        link_row.pack(fill="x")
        tk.Label(link_row, text="项目地址：", bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(side="left")
        link = tk.Label(
            link_row,
            text=PROJECT_URL,
            bg=BG,
            fg="#0563C1",
            cursor="hand2",
            font=("Segoe UI", 9, "underline"),
        )
        link.pack(side="left")
        link.bind("<Button-1>", lambda _event: self._open_project())

        tk.Label(
            footer,
            text="⚠ 本工具仅供个人研究学习，严禁商用、转售或用于商业改装；刷机风险自负。",
            bg=BG,
            fg=RED,
            font=("Segoe UI", 9),
            anchor="w",
        ).pack(fill="x", pady=(6, 0))

        main = tk.Frame(self, bg=BG, padx=22, pady=16)
        main.pack(fill="both", expand=True)

        header = tk.Frame(main, bg=BG)
        header.pack(fill="x", pady=(0, 14))
        title_box = tk.Frame(header, bg=BG)
        title_box.pack(side="left")
        tk.Label(
            title_box,
            text="Stadia Xbox 刷机工具",
            bg=BG,
            fg=TEXT,
            font=("Segoe UI", 20, "bold"),
        ).pack(anchor="w")
        tk.Label(
            title_box,
            text="设备状态、固件校验与熔断",
            bg=BG,
            fg=MUTED,
            font=("Segoe UI", 9),
        ).pack(anchor="w", pady=(2, 0))
        ttk.Button(
            header,
            text="刷新设备状态",
            style="Secondary.TButton",
            command=self.refresh_device,
        ).pack(side="right", pady=(4, 0))

        self._build_device_card(main)

        pair = tk.Frame(main, bg=BG)
        pair.pack(fill="x")
        left = tk.Frame(pair, bg=BG)
        left.pack(side="left", fill="both", expand=True, padx=(0, 8))
        right = tk.Frame(pair, bg=BG)
        right.pack(side="left", fill="both", expand=True)
        self._build_firmware_card(left)
        self._build_fuse_card(right)

        self._build_instructions_card(main)
        self._build_log_card(main)

    def _card(self, parent: tk.Frame, title: str) -> tk.Frame:
        card = RoundedCard(parent)
        card.pack(fill="x", pady=(0, 10))
        tk.Label(
            card.inner,
            text=title,
            bg=CARD,
            fg=TEXT,
            font=("Segoe UI", 10, "bold"),
        ).pack(anchor="w")
        body = tk.Frame(card.inner, bg=CARD)
        body.pack(fill="both", expand=True, pady=(8, 0))
        return body

    def _build_device_card(self, parent: tk.Frame) -> None:
        body = self._card(parent, "设备状态")
        self.conn_var = tk.StringVar(value="-")
        self.transport_var = tk.StringVar(value="-")
        self.fused_var = tk.StringVar(value="-")
        self.fw_kind_var = tk.StringVar(value="-")
        self.version_var = tk.StringVar(value="-")
        self.detail_var = tk.StringVar(value="尚未检测")

        grid = tk.Frame(body, bg=CARD)
        grid.pack(fill="x")
        for index in range(3):
            grid.columnconfigure(index, weight=1)

        cells = (
            ("连接状态", self.conn_var),
            ("传输方式", self.transport_var),
            ("熔断状态", self.fused_var),
            ("内部固件", self.fw_kind_var),
            ("固件版本", self.version_var),
        )
        for index, (label, variable) in enumerate(cells):
            cell = tk.Frame(grid, bg=CARD)
            cell.grid(row=index // 3, column=index % 3, sticky="w", pady=(0, 10), padx=(0, 20))
            tk.Label(cell, text=label, bg=CARD, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w")
            tk.Label(
                cell,
                textvariable=variable,
                bg=CARD,
                fg=TEXT,
                font=("Segoe UI", 11),
            ).pack(anchor="w", pady=(2, 0))

        tk.Label(
            body,
            textvariable=self.detail_var,
            bg=CARD,
            fg=MUTED,
            font=("Segoe UI", 9),
            anchor="w",
        ).pack(fill="x")

    def _build_instructions_card(self, parent: tk.Frame) -> None:
        body = self._card(parent, "进入刷机模式")
        tk.Label(
            body,
            text="按住菜单键「···」插 USB；松开后同时按「···」+ 助理 + A + Y。",
            bg=CARD,
            fg=MUTED,
            font=("Segoe UI", 9),
            justify="left",
            wraplength=880,
        ).pack(anchor="w")
        ttk.Button(
            body,
            text="查看完整步骤",
            style="Secondary.TButton",
            command=self._open_instructions_dialog,
        ).pack(anchor="w", pady=(8, 0))

    def _open_instructions_dialog(self) -> None:
        dialog = tk.Toplevel(self)
        dialog.title("进入刷机模式")
        dialog.configure(bg=BG)
        dialog.geometry("640x560")
        dialog.transient(self)
        dialog.grab_set()

        tk.Label(
            dialog,
            text="进入刷机模式",
            bg=BG,
            fg=TEXT,
            font=("Segoe UI", 14, "bold"),
        ).pack(anchor="w", padx=22, pady=(20, 4))
        tk.Label(
            dialog,
            text="按住菜单键「···」插 USB；松开后同时按「···」+ 助理 + A + Y。",
            bg=BG,
            fg=MUTED,
            font=("Segoe UI", 9),
            wraplength=590,
            justify="left",
        ).pack(anchor="w", padx=22, pady=(0, 12))

        content = tk.Frame(dialog, bg=BG)
        content.pack(fill="both", expand=True, padx=22)
        tk.Label(
            content,
            text="按键位置",
            bg=BG,
            fg=TEXT,
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w", pady=(0, 4))
        positions = (
            "· Stadia 键：手柄正下方，带 Wi-Fi 标志的圆键。",
            "· 菜单键：十字键右上方，椭圆「···」键；不是右侧「≡」。",
            "· 助理键：菜单键下方，圆形四色点键。",
            "· A / Y：右侧四键组，A 在下、Y 在上。",
        )
        for line in positions:
            tk.Label(
                content,
                text=line,
                bg=BG,
                fg=MUTED,
                font=("Segoe UI", 9),
                justify="left",
                wraplength=580,
            ).pack(anchor="w", pady=(1, 0))

        tk.Label(
            content,
            text="操作步骤",
            bg=BG,
            fg=TEXT,
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w", pady=(12, 4))
        steps = (
            "1. 拔掉 USB，按住 Stadia 键 10 秒，直到灯全灭。",
            "2. 松手，等 5 秒。",
            "3. 按住菜单键「···」不放，插上 USB。",
            "4. 松开菜单键，同时按住：菜单键 + 助理键 + A + Y。",
            "5. 设备管理器出现 1FC9:0135（SP Blank RT Family）。",
            "6. 回到本工具，点「刷新设备状态」。",
        )
        for line in steps:
            tk.Label(
                content,
                text=line,
                bg=BG,
                fg=MUTED,
                font=("Segoe UI", 9),
                justify="left",
                wraplength=580,
            ).pack(anchor="w", pady=(1, 0))

        ttk.Button(
            dialog,
            text="关闭",
            style="Secondary.TButton",
            command=dialog.destroy,
        ).pack(anchor="e", padx=22, pady=(0, 16))

    def _build_firmware_card(self, parent: tk.Frame) -> None:
        body = self._card(parent, "固件选择与校验")
        row = tk.Frame(body, bg=CARD)
        row.pack(fill="x")
        tk.Label(row, text="固件文件", bg=CARD, fg=MUTED, font=("Segoe UI", 9)).pack(side="left")
        self.fw_status_var = tk.StringVar(value="未选择固件")
        tk.Label(
            row,
            textvariable=self.fw_status_var,
            bg=CARD,
            fg=TEXT,
            font=("Segoe UI", 10),
        ).pack(side="left", padx=(14, 0))
        ttk.Button(
            row,
            text="浏览固件…",
            style="Secondary.TButton",
            command=self._browse_firmware,
        ).pack(side="right")

        action_row = tk.Frame(body, bg=CARD)
        action_row.pack(fill="x", pady=(12, 0))
        self.flash_button = ttk.Button(
            action_row,
            text="刷入固件",
            style="Accent.TButton",
            command=self._flash,
        )
        self.flash_button.pack(side="left")
        tk.Label(
            action_row,
            text="只接受本项目固件；不匹配会直接拒绝。",
            bg=CARD,
            fg=MUTED,
            font=("Segoe UI", 9),
        ).pack(side="left", padx=(14, 0))

    def _build_fuse_card(self, parent: tk.Frame) -> None:
        body = self._card(parent, "熔断（不可逆）")
        self.fuse_status_var = tk.StringVar(value="等待设备状态")
        tk.Label(
            body,
            textvariable=self.fuse_status_var,
            bg=CARD,
            fg=TEXT,
            font=("Segoe UI", 9),
            justify="left",
            wraplength=960,
        ).pack(anchor="w")

        buttons = tk.Frame(body, bg=CARD)
        buttons.pack(fill="x", pady=(10, 0))
        self.risk_button = ttk.Button(
            buttons,
            text="阅读并确认风险声明",
            style="Secondary.TButton",
            command=self._open_risk_dialog,
        )
        self.risk_button.pack(side="left")
        self.fuse_button = ttk.Button(
            buttons,
            text="熔断",
            style="Danger.TButton",
            command=self._fuse,
        )
        self.fuse_button.pack(side="left", padx=(8, 0))

    def _build_log_card(self, parent: tk.Frame) -> None:
        body = self._card(parent, "操作日志")
        self.log_text = tk.Text(
            body,
            height=5,
            bg="#F9FAFB",
            fg=TEXT,
            insertbackground=TEXT,
            relief="flat",
            bd=0,
            wrap="word",
            font=("Consolas", 9),
            padx=8,
            pady=6,
        )
        self.log_text.pack(fill="both", expand=True)
        self.log_text.configure(state="disabled")

    # ------------------------------------------------------------ actions

    def _load_firmware(self) -> None:
        try:
            self.entries = load_manifest()
        except ManifestError as exc:
            self.entries = []
            self.selected = None
            self.selected_data = None
            self.fw_status_var.set("固件不可用")
            self._log(f"固件清单校验失败：{exc}")
            self.flash_button.state(["disabled"])
            messagebox.showerror("固件校验失败", "本项目固件清单无效或已被修改，已拒绝。")
            return

        if not self.entries:
            self.fw_status_var.set("固件不可用")
            self.flash_button.state(["disabled"])
            return
        self.fw_status_var.set("未选择固件")
        self._log("本项目固件清单已加载。")

    def _browse_firmware(self) -> None:
        chosen = filedialog.askopenfilename(
            title="选择固件文件",
            filetypes=[("固件文件", "*.bin"), ("所有文件", "*.*")],
        )
        if not chosen:
            return
        path = Path(chosen)
        try:
            if path.stat().st_size > 16 * 1024 * 1024:
                raise OSError("固件文件过大")
            data = path.read_bytes()
        except OSError as exc:
            messagebox.showerror("读取失败", str(exc))
            return
        entry = find_entry(self.entries, data)
        if entry is None:
            self.selected = None
            self.selected_data = None
            self.fw_status_var.set("未选择固件")
            self._update_flash_button()
            messagebox.showerror("拒绝刷入", "该固件不符合刷机要求，已拒绝。")
            self._log("拒绝不符合刷机要求的固件。")
            return
        self.selected = entry
        self.selected_data = data
        self.fw_status_var.set("固件可用")
        self._update_flash_button()
        self._log("已选择固件。")

    def refresh_device(self) -> None:
        try:
            info = self.backend.probe()
        except Exception as exc:  # noqa: BLE001 - show backend failure in the UI
            self._log(f"检测设备失败：{exc}")
            messagebox.showerror("检测设备失败", str(exc))
            return
        self.info = info
        self.conn_var.set("已连接" if info.connected else "未连接")
        self.transport_var.set(info.transport)
        self.fused_var.set(info.fused_label)
        self.fw_kind_var.set(info.firmware_kind.label)
        self.version_var.set(info.version)
        self.detail_var.set(info.detail)
        self.risk_accepted = False
        self._update_fuse_button()
        self._update_flash_button()
        self._log(
            f"设备状态：{'已连接' if info.connected else '未连接'}｜"
            f"{info.fused_label}｜{info.firmware_kind.label}｜{info.version}"
        )

    def _update_flash_button(self) -> None:
        allowed = (
            self.selected is not None
            and self.selected_data is not None
            and self.info is not None
            and self.info.connected
        )
        self.flash_button.state(["!disabled"] if allowed else ["disabled"])

    def _update_fuse_button(self) -> None:
        if self.info is None:
            self.fuse_button.state(["disabled"])
            self.risk_button.state(["disabled"])
            self.fuse_status_var.set("等待设备状态")
            return
        state = evaluate_fuse(self.info, self.risk_accepted)
        self.fuse_status_var.set(f"{state.label}：{state.detail}")
        self.fuse_button.configure(text=state.label)
        self.fuse_button.state(["!disabled"] if state.enabled else ["disabled"])
        can_accept = (
            self.info.connected
            and self.info.fused is False
            and not self.risk_accepted
        )
        self.risk_button.state(["!disabled"] if can_accept else ["disabled"])

    def _open_risk_dialog(self) -> None:
        dialog = tk.Toplevel(self)
        dialog.title("熔断风险声明")
        dialog.configure(bg=BG)
        dialog.geometry("640x440")
        dialog.transient(self)
        dialog.grab_set()

        tk.Label(
            dialog,
            text="熔断风险声明",
            bg=BG,
            fg=TEXT,
            font=("Segoe UI", 14, "bold"),
        ).pack(anchor="w", padx=22, pady=(20, 8))

        text = (
            "熔断是不可逆操作。\n\n"
            "· 可能永久改变设备的启动与安全配置；\n"
            "· 过程中断或失败可能导致设备无法启动；\n"
            "· 本工具不能保证熔断后可以恢复；\n"
            "· 请确认你拥有备用设备或明确的恢复方案；\n"
            "· 一旦继续，全部后果由你自行承担。"
        )
        tk.Label(
            dialog,
            text=text,
            bg=BG,
            fg=MUTED,
            font=("Segoe UI", 9),
            justify="left",
            wraplength=580,
        ).pack(anchor="w", padx=22)

        accepted = tk.BooleanVar(value=False)
        check = tk.Checkbutton(
            dialog,
            text="我已知晓并自行承担全部风险",
            variable=accepted,
            bg=BG,
            fg=TEXT,
            activebackground=BG,
            selectcolor=BG,
            font=("Segoe UI", 9),
        )
        check.pack(anchor="w", padx=22, pady=(16, 8))

        buttons = tk.Frame(dialog, bg=BG)
        buttons.pack(fill="x", padx=22, pady=(0, 16))
        ok_button = ttk.Button(buttons, text="确认承担", style="Danger.TButton", state="disabled")
        ok_button.pack(side="right")
        ttk.Button(
            buttons,
            text="取消",
            style="Secondary.TButton",
            command=dialog.destroy,
        ).pack(side="right", padx=(0, 8))

        def update_ok() -> None:
            ok_button.state(["!disabled"] if accepted.get() else ["disabled"])

        check.configure(command=update_ok)

        def accept() -> None:
            if not accepted.get():
                return
            self.risk_accepted = True
            dialog.destroy()
            self._log("用户已确认熔断风险，熔断按钮已解锁。")
            self._update_fuse_button()

        ok_button.configure(command=accept)

    def _flash(self) -> None:
        if (
            self.selected is None
            or self.selected_data is None
            or self.info is None
            or not self.info.connected
        ):
            return
        entry = self.selected
        if not messagebox.askyesno("确认刷入", "确认刷入选中的固件？"):
            return
        try:
            self.backend.flash(self.selected_data, entry.sha256, entry.version)
        except Exception as exc:  # noqa: BLE001 - surface backend errors to the user
            self._log(f"刷入失败：{exc}")
            messagebox.showerror("刷入失败", str(exc))
            return
        self._log("刷入完成。")
        messagebox.showinfo("完成", "刷入完成。")
        self.refresh_device()

    def _fuse(self) -> None:
        if self.info is None or not self.fuse_button.instate(["!disabled"]):
            return
        if not messagebox.askyesno(
            "确认熔断",
            "熔断不可逆，失败可能导致设备无法启动。\n\n确定已经理解风险并继续吗？",
        ):
            return
        try:
            message = self.backend.burn_fuse()
        except Exception as exc:  # noqa: BLE001 - surface backend errors to the user
            self._log(f"熔断失败：{exc}")
            messagebox.showerror("熔断失败", str(exc))
            return
        self._log(message)
        messagebox.showinfo("完成", message)
        self.refresh_device()

    # --------------------------------------------------------------- misc

    def _log(self, message: str) -> None:
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.configure(state="normal")
        self.log_text.insert("end", f"[{timestamp}] {message}\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")


def main() -> None:
    app = FlasherApp()
    app.mainloop()


if __name__ == "__main__":
    main()
