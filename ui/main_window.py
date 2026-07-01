# -*- coding: utf-8 -*-
"""主窗口：切换栏、面板切换动画、响应式布局、深色主题、全局缩放"""
import os
import tkinter as tk
from tkinter import ttk
from core.config_manager import load_config, save_config
from core.command_builder import CommandBuilder
from core.item_db import ItemDB
from ui.medical_panel import MedicalPanel
from ui.search_panel import SearchPanel
from ui.config_panel import ConfigPanel


class ScaleBar(tk.Frame):
    """窗口右下角缩放控制条：[-] 100% [+]"""

    DEFAULT_SCALE = 1.0
    MIN_SCALE = 0.8
    MAX_SCALE = 1.5
    STEP = 0.1

    def __init__(self, master, colors: dict, on_scale_change=None, **kw):
        super().__init__(master, bg=colors["bg_panel"], **kw)
        self.C = colors
        self._on_scale_change = on_scale_change
        self._scale = self.DEFAULT_SCALE  # 由外部设置

        self._build()

    def _build(self):
        C = self.C
        F = C["font_family"]

        self.minus_btn = tk.Button(self, text="-", command=self._scale_down,
                                   font=(F, 9, "bold"), bg=C["btn_normal"],
                                   fg=C["btn_text"], relief=tk.FLAT,
                                   padx=8, pady=1, cursor="hand2", bd=0,
                                   activebackground=C["btn_hover"])
        self.minus_btn.pack(side=tk.LEFT)

        self.scale_var = tk.StringVar(value="100%")
        self.scale_label = tk.Label(self, textvariable=self.scale_var,
                                    font=(F, 9), bg=C["bg_panel"],
                                    fg=C["text_secondary"], width=5, anchor="center")
        self.scale_label.pack(side=tk.LEFT, padx=2)

        self.plus_btn = tk.Button(self, text="+", command=self._scale_up,
                                  font=(F, 9, "bold"), bg=C["btn_normal"],
                                  fg=C["btn_text"], relief=tk.FLAT,
                                  padx=8, pady=1, cursor="hand2", bd=0,
                                  activebackground=C["btn_hover"])
        self.plus_btn.pack(side=tk.LEFT)

    def set_scale(self, value: float):
        self._scale = value
        pct = int(round(value * 100))
        self.scale_var.set(f"{pct}%")

    def get_scale(self) -> float:
        return self._scale

    def _scale_down(self):
        new_val = max(self.MIN_SCALE, round(self._scale - self.STEP, 2))
        if new_val != self._scale and self._on_scale_change:
            self._on_scale_change(new_val)

    def _scale_up(self):
        new_val = min(self.MAX_SCALE, round(self._scale + self.STEP, 2))
        if new_val != self._scale and self._on_scale_change:
            self._on_scale_change(new_val)


class MainWindow:
    """Casualties Unknown 中文物品搜索 - 主应用窗口"""

    DEFAULT_WIDTH = 1280
    DEFAULT_HEIGHT = 850
    MIN_WIDTH = 1024
    MIN_HEIGHT = 640

    def __init__(self, root: tk.Tk, game_data_dir: str):
        self.root = root
        self.root.title("EXP毛绒玩具编辑器@苯知")
        self.root.geometry(f"{self.DEFAULT_WIDTH}x{self.DEFAULT_HEIGHT}")
        self.root.minsize(self.MIN_WIDTH, self.MIN_HEIGHT)
        self.C = load_config("ui_colors.json")
        self.root.configure(bg=self.C["bg_dark"])
        self.game_data_dir = game_data_dir

        self.current_panel = None
        self.current_panel_name = None
        self._fade_job = None
        self._scale_job = None
        self.command_history = []

        # 缩放：从配置中读取
        stored_scale = self.C.get("_scale_factor", 1.0)
        try:
            stored_scale = float(stored_scale)
            stored_scale = max(ScaleBar.MIN_SCALE, min(ScaleBar.MAX_SCALE, stored_scale))
        except (TypeError, ValueError):
            stored_scale = 1.0
        self._current_scale = stored_scale

        self._load_icon()
        self._init_core()
        self._build_style()
        self._build_toggle_bar()
        self._build_panels()
        self._build_scale_bar()

        # 应用初始缩放（无动画）
        self._apply_scale_immediate(self._current_scale)

        self.root.bind("<Control-f>", lambda e: self.root.focus_get().focus_set())
        self.root.bind("<Configure>", self._on_resize)
        self.root.bind("<<ConfigReloaded>>", lambda e: self._on_config_reloaded())
        self._show_panel("search", animate=False)

    def _load_icon(self):
        """加载窗口图标，设置任务栏图标与桌面图标一致"""
        # 设置 Windows 任务栏 Application ID（防止图标缓存错乱）
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("EXP.Plush.ItemSearch")
        except Exception:
            pass

        ico_loaded = False
        # 1) 优先 .ico（窗口图标 + 任务栏图标）
        for ico_name in ["exp_plush.ico", "app_icon.ico"]:
            ico_path = os.path.join(self.game_data_dir, "_v4_data", ico_name)
            if os.path.exists(ico_path):
                try:
                    self.root.iconbitmap(default=ico_path)
                    # 同时用 iconphoto 确保所有尺寸覆盖
                    img = tk.PhotoImage(file=ico_path)
                    self.root.iconphoto(True, img)
                    self._icon_image = img
                    ico_loaded = True
                    break
                except Exception:
                    pass
        # 2) 降级：.png 图标
        if not ico_loaded:
            for png in ["exp_plush.png", "app_icon.png"]:
                png_path = os.path.join(self.game_data_dir, "_v4_data", png)
                if os.path.exists(png_path):
                    try:
                        img = tk.PhotoImage(file=png_path)
                        self.root.iconphoto(True, img)
                        self._icon_image = img
                        ico_loaded = True
                        break
                    except Exception:
                        pass

    def _init_core(self):
        commands_config = load_config("commands.json")
        categories_config = load_config("categories.json")
        texture_map_path = os.path.join(self.game_data_dir, "texture_map.json")

        self.command_builder = CommandBuilder(commands_config)
        self.item_db = ItemDB(self.game_data_dir, categories_config, texture_map_path)

    def _build_style(self):
        C = self.C
        F = C["font_family"]
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(".", background=C["bg_dark"], foreground=C["text_primary"],
                        fieldbackground=C["bg_input"], borderwidth=0)
        style.configure("TFrame", background=C["bg_dark"])
        style.configure("TLabel", background=C["bg_dark"], foreground=C["text_primary"], font=(F, 10))
        style.configure("TButton", font=(F, 10), background=C["btn_normal"],
                        foreground=C["btn_text"], borderwidth=1, relief="solid",
                        bordercolor=C["border"], padding=(12, 4))
        style.map("TButton", background=[("active", C["btn_hover"]), ("disabled", "#1a1a1a")],
                  foreground=[("disabled", "#555")])
        style.configure("TEntry", fieldbackground=C["bg_input"], foreground=C["text_primary"],
                        insertcolor=C["accent_gold"], font=(F, 10))
        style.configure("TCombobox", fieldbackground=C["bg_input"], foreground=C["text_primary"],
                        background=C["bg_surface"], arrowcolor=C["accent_gold"])
        self.root.option_add("*TCombobox*Listbox.background", C["bg_surface"])
        self.root.option_add("*TCombobox*Listbox.foreground", C["text_primary"])
        self.root.option_add("*TCombobox*Listbox.selectBackground", C["selected_bg"])
        self.root.option_add("*TCombobox*Listbox.selectForeground", C["accent_gold"])
        self.root.option_add("*TCombobox*Listbox.font", (F, 10))
        style.configure("Treeview", background=C["bg_surface"], foreground=C["text_primary"],
                        fieldbackground=C["bg_surface"], font=(F, 10), rowheight=30, borderwidth=0)
        style.configure("Treeview.Heading", background=C["bg_panel"], foreground=C["accent_gold"],
                        font=(F, 10, "bold"), borderwidth=0, relief="flat")
        style.map("Treeview", background=[("selected", C["selected_bg"])],
                  foreground=[("selected", C["accent_gold"])])

    # ========== 切换栏 ==========
    def _build_toggle_bar(self):
        C = self.C
        F = C["font_family"]
        bar = tk.Frame(self.root, bg=C["bg_panel"], height=40)
        bar.pack(fill=tk.X)
        bar.pack_propagate(False)

        tk.Label(bar, text="EXP毛绒玩具编辑器@苯知",
                 font=(F, 12, "bold"), bg=C["bg_panel"], fg=C["accent_red"]).pack(side=tk.LEFT, padx=16, pady=6)

        self.toggle_btns = {}

        for idx, (key, label) in enumerate([
            ("config", "配置管理"),
            ("search", "物品搜索"),
            ("medical", "医疗面板"),
        ]):
            btn = tk.Button(bar, text=label,
                            command=lambda k=key: self._show_panel(k),
                            font=(F, 11, "bold"),
                            bg=C["btn_normal"], fg=C["btn_text"],
                            relief=tk.FLAT, padx=20, pady=4, cursor="hand2", bd=0)
            btn.pack(side=tk.RIGHT, padx=(2, 16 if idx == 0 else 2), pady=4)
            self.toggle_btns[key] = btn

        tk.Label(bar, text=f"共 {self.item_db.count} 件物品", font=(F, 9),
                 bg=C["bg_panel"], fg=C["text_dim"]).pack(side=tk.RIGHT, padx=16)

    # ========== 面板构建 ==========
    def _build_panels(self):
        C = self.C
        self.panel_container = tk.Frame(self.root, bg=C["bg_dark"])
        self.panel_container.pack(fill=tk.BOTH, expand=True, padx=4, pady=2)

        self.panels = {}

        self.panels["medical"] = MedicalPanel(
            self.panel_container, C, self.command_builder,
            self.game_data_dir, on_copy_callback=self._on_copy_command)
        self.panels["medical"].place(relwidth=1, relheight=1)

        self.panels["search"] = SearchPanel(
            self.panel_container, C, self.command_builder,
            self.item_db, on_copy_callback=self._on_copy_command)
        self.panels["search"].place(relwidth=1, relheight=1)

        self.panels["config"] = ConfigPanel(
            self.panel_container, C, on_config_changed=self._on_config_reloaded)
        self.panels["config"].place(relwidth=1, relheight=1)

        self.current_panel_name = "medical"
        self._update_toggle_buttons("medical")

    # ========== 缩放控制 ==========
    def _build_scale_bar(self):
        C = self.C
        scale_frame = tk.Frame(self.root, bg=C["bg_panel"], height=30)
        scale_frame.pack(side=tk.BOTTOM, fill=tk.X)
        scale_frame.pack_propagate(False)

        # 状态栏左半
        self.status_var = tk.StringVar(value="就绪")
        tk.Label(scale_frame, textvariable=self.status_var,
                 font=(C["font_family"], 8), bg=C["bg_panel"],
                 fg=C["text_dim"]).pack(side=tk.LEFT, padx=12)

        self.scale_bar = ScaleBar(scale_frame, C, on_scale_change=self._on_scale_change)
        self.scale_bar.pack(side=tk.RIGHT, padx=8, pady=2)

    def _on_scale_change(self, target: float):
        """缩放切换（带动画过渡，完成后重建面板确保等比）"""
        if self._scale_job:
            self.root.after_cancel(self._scale_job)

        steps = 8
        interval = 25
        start = self._current_scale
        delta = target - start

        def step(i):
            if i > steps:
                self._current_scale = target
                # 先设置 tk 全局缩放，再重建所有面板
                try:
                    self.root.tk.call("tk", "scaling", target)
                except Exception:
                    pass
                self._rebuild_all_panels()
                self.scale_bar.set_scale(target)
                self.C["_scale_factor"] = target
                try:
                    save_config("ui_colors.json", self.C)
                except Exception:
                    pass
                self._scale_job = None
                return
            factor = start + delta * (i / steps)
            self._apply_scale_immediate(factor)
            self.scale_bar.set_scale(factor)
            self._scale_job = self.root.after(interval, lambda: step(i + 1))

        self._scale_job = self.root.after(0, lambda: step(1))

    def _apply_scale_immediate(self, factor: float):
        """设置 tk 全局缩放因子"""
        try:
            self.root.tk.call("tk", "scaling", factor)
        except Exception:
            pass

    def _rebuild_all_panels(self):
        """重建所有面板以应用新的缩放因子"""
        # 记录当前面板
        current = self.current_panel_name or "search"

        # 销毁旧面板
        for key in list(self.panels.keys()):
            old = self.panels.pop(key)
            try:
                old.destroy()
            except Exception:
                pass

        # 更新 ui_colors 可能已被缩放持久化修改，重新加载
        self.C = load_config("ui_colors.json")

        # 重建
        self._build_panels()
        self._show_panel(current, animate=False)

    # ========== 事件回调 ==========
    def _on_copy_command(self, cmd):
        self.command_history.append(cmd)
        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(cmd)
        except Exception:
            pass

    def _on_config_reloaded(self):
        commands_config = load_config("commands.json")
        categories_config = load_config("categories.json")
        self.C = load_config("ui_colors.json")

        self.command_builder = CommandBuilder(commands_config)
        texture_map_path = os.path.join(self.game_data_dir, "texture_map.json")
        self.item_db = ItemDB(self.game_data_dir, categories_config, texture_map_path)

        for key in list(self.panels.keys()):
            old = self.panels.pop(key)
            try:
                old.destroy()
            except Exception:
                pass

        self._build_panels()
        self._show_panel("search", animate=False)

    # ========== 面板切换动画 ==========
    def _show_panel(self, panel_name: str, animate: bool = True):
        if panel_name == self.current_panel_name:
            return

        if panel_name == "search":
            self.panels["search"].on_show()

        if animate:
            self._fade_switch(self.current_panel_name, panel_name)
        else:
            self._switch_immediate(panel_name)

        self.current_panel_name = panel_name
        self._update_toggle_buttons(panel_name)

    def _switch_immediate(self, target):
        for key, panel in self.panels.items():
            if key == target:
                panel.lift()
            else:
                panel.lower()

    def _fade_switch(self, from_key, to_key):
        if self._fade_job:
            self.root.after_cancel(self._fade_job)

        try:
            self.root.attributes("-alpha", 1.0)
        except Exception:
            pass

        steps = 8
        interval = 25

        def step_out(i):
            if i <= steps:
                alpha = 1.0 - (i / steps) * 0.3
                try:
                    self.root.attributes("-alpha", alpha)
                except Exception:
                    pass
                self._fade_job = self.root.after(interval, lambda: step_out(i + 1))
            else:
                self._switch_immediate(to_key)
                self._fade_job = self.root.after(interval, lambda: step_in(1))

        def step_in(i):
            if i <= steps:
                alpha = 0.7 + (i / steps) * 0.3
                try:
                    self.root.attributes("-alpha", alpha)
                except Exception:
                    pass
                self._fade_job = self.root.after(interval, lambda: step_in(i + 1))
            else:
                try:
                    self.root.attributes("-alpha", 1.0)
                except Exception:
                    pass
                self._fade_job = None

        step_out(1)

    def _update_toggle_buttons(self, active_key):
        C = self.C
        for key, btn in self.toggle_btns.items():
            if key == active_key:
                btn.configure(bg=C["accent_dimred"], fg="white")
            else:
                btn.configure(bg=C["btn_normal"], fg=C["btn_text"])

    def _on_resize(self, event):
        if event.widget != self.root:
            return
        w = self.root.winfo_width()
        if w < 1100:
            scale = max(8, int(10 * w / 1100))
        else:
            scale = 10
