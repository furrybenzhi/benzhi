# -*- coding: utf-8 -*-
"""医疗面板：身体部位图 + 命令生成 + 状态设定 + 命令历史"""
import os
import re
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk
from core.command_builder import CommandBuilder
from core.config_manager import load_config, save_config, save_defaults, restore_user_defaults
from ui import DarkDropdown


class MedicalPanel(tk.Frame):
    def __init__(self, master, colors: dict, command_builder: CommandBuilder,
                 game_data_dir: str, on_copy_callback=None, **kw):
        super().__init__(master, bg=colors["bg_dark"], **kw)
        self.C = colors
        self.cb = command_builder
        self.game_data_dir = game_data_dir
        self.on_copy = on_copy_callback

        self.selected_part = None
        self._tooltip_window = None
        self.command_history = []
        self.hist_listbox = None

        # 设置模式
        self._settings_mode = False
        self._edit_popup = None
        self.heal_frame = None
        self.harm_frame = None
        self.settings_btn = None
        self._settings_indicator = None

        # 状态设定区的 frame 引用（用于重建）
        self._state_outer_frame = None
        # 快捷命令区的 frame 引用（用于重建）
        self._quick_frame = None
        self._quick_add_btn = None

        self.gen_title_var = tk.StringVar(value="选择身体部位")
        self.med_target_var = tk.StringVar(value="@m")

        self._build_layout()

    def _build_layout(self):
        C = self.C
        left_frame = tk.Frame(self, bg=C["bg_dark"])
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=False)

        tk.Label(left_frame, text="身体部位图", font=(C["font_family"], 10, "bold"),
                 bg=C["bg_dark"], fg=C["accent_gold"]).pack(pady=(5, 0))
        tk.Label(left_frame, text="点击部位生成命令  |  实验体玩偶", font=(C["font_family"], 8),
                 bg=C["bg_dark"], fg=C["text_dim"]).pack()

        self.body_canvas = tk.Canvas(left_frame, width=360, height=620,
                                     bg=C["bg_dark"], highlightthickness=1,
                                     highlightbackground=C["border"])
        self.body_canvas.pack(pady=5, padx=8)
        self._plush_photo = None
        self._body_parts_config = load_config("body_parts.json")
        self._draw_body()

        tk.Frame(self, bg=C["border"], width=2).pack(side=tk.LEFT, fill=tk.Y, padx=2)

        mid_frame = tk.Frame(self, bg=C["bg_dark"])
        mid_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=False)
        self._build_command_generator(mid_frame)

        tk.Frame(self, bg=C["border"], width=2).pack(side=tk.LEFT, fill=tk.Y, padx=2)

        right_frame = tk.Frame(self, bg=C["bg_dark"])
        right_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(5, 5))
        self._build_right_panel(right_frame)

        self._build_bottom_bar()

    # ========== 左栏：身体部位图 ==========
    def _draw_body(self):
        self.body_canvas.delete("body_part")
        self.body_canvas.delete("body_label")
        self.body_canvas.delete("highlight")
        self.body_canvas.delete("decoration")

        parts = self._body_parts_config.get("parts", {})

        plush_path = os.path.join(self.game_data_dir, "item_textures", "experimentplush.png")
        self._plush_photo = None
        if os.path.exists(plush_path):
            try:
                plush_img = Image.open(plush_path)
                scale = 12
                new_w, new_h = plush_img.width * scale, plush_img.height * scale
                plush_img = plush_img.resize((new_w, new_h), Image.NEAREST)
                self._plush_photo = ImageTk.PhotoImage(plush_img)
                self.body_canvas.create_image(180, 320, image=self._plush_photo,
                                              anchor=tk.CENTER, tags=("decoration",))
            except Exception:
                self._plush_photo = None

        for pid, info in parts.items():
            points = info.get("hitbox", [])
            if not points:
                continue
            flat = [coord for pt in points for coord in pt]
            outline_color = "#ffffff" if pid == self.selected_part else "#888888"
            self.body_canvas.create_polygon(flat, fill="", outline=outline_color,
                                            width=4, tags=("body_part", pid))
            xs = [p[0] for p in points]
            ys = [p[1] for p in points]
            cx = sum(xs) / len(xs)
            cy = sum(ys) / len(ys)
            tag_color = "#ffffff" if pid == self.selected_part else "#cccccc"
            self.body_canvas.create_text(cx, cy, text=info.get("cn", pid),
                                         fill=tag_color, font=("Microsoft YaHei UI", 8, "bold"),
                                         tags=("body_label", "body_part", pid))

        if self.selected_part:
            pts = parts.get(self.selected_part, {}).get("hitbox", [])
            if pts:
                flat = [coord for pt in pts for coord in pt]
                self.body_canvas.create_polygon(flat, fill="", outline="#ffffff",
                                                width=3, tags=("highlight",))

        self.body_canvas.tag_bind("body_part", "<Button-1>", self._on_body_click)
        self.body_canvas.tag_bind("body_part", "<Enter>", self._on_body_enter)
        self.body_canvas.tag_bind("body_part", "<Leave>", self._on_body_leave)

    def _on_body_click(self, event):
        item_ids = self.body_canvas.find_overlapping(event.x - 6, event.y - 6, event.x + 6, event.y + 6)
        part_id = self._find_part_from_items(item_ids)
        if part_id is None:
            item_ids = self.body_canvas.find_overlapping(event.x - 16, event.y - 16, event.x + 16, event.y + 16)
            part_id = self._find_part_from_items(item_ids)
        if part_id:
            self.selected_part = part_id
            parts = self._body_parts_config.get("parts", {})
            cn = parts.get(part_id, {}).get("cn", part_id)
            self.gen_title_var.set(cn)
            self._draw_body()

    def _find_part_from_items(self, item_ids):
        parts = self._body_parts_config.get("parts", {})
        for item_id in item_ids:
            for t in self.body_canvas.gettags(item_id):
                if t in parts:
                    return t
        return None

    def _on_body_enter(self, event):
        item_ids = self.body_canvas.find_overlapping(event.x - 6, event.y - 6, event.x + 6, event.y + 6)
        part_id = self._find_part_from_items(item_ids)
        if part_id is None:
            item_ids = self.body_canvas.find_overlapping(event.x - 16, event.y - 16, event.x + 16, event.y + 16)
            part_id = self._find_part_from_items(item_ids)
        if part_id and part_id != self.selected_part:
            self._show_tooltip(event, part_id)
        else:
            self._hide_tooltip()

    def _on_body_leave(self, event):
        self._hide_tooltip()

    def _show_tooltip(self, event, part_id):
        self._hide_tooltip()
        parts = self._body_parts_config.get("parts", {})
        cn = parts.get(part_id, {}).get("cn", part_id)
        self._tooltip_window = tk.Toplevel(self.master)
        self._tooltip_window.wm_overrideredirect(True)
        self._tooltip_window.attributes("-topmost", True)
        x = event.x_root + 14
        y = event.y_root + 10
        self._tooltip_window.geometry(f"+{x}+{y}")
        frame = tk.Frame(self._tooltip_window, bg=self.C["bg_panel"],
                         highlightbackground=self.C["accent_gold"], highlightthickness=1)
        frame.pack()
        tk.Label(frame, text=cn, font=(self.C["font_family"], 10, "bold"),
                 bg=self.C["bg_panel"], fg=self.C["accent_gold"], padx=10, pady=4).pack()

    def _hide_tooltip(self):
        if self._tooltip_window:
            try:
                self._tooltip_window.destroy()
            except Exception:
                pass
            self._tooltip_window = None

    # ========== 中栏：命令生成 ==========
    def _build_command_generator(self, parent):
        C = self.C
        title_frame = tk.Frame(parent, bg=C["bg_dark"])
        title_frame.pack(fill=tk.X, pady=(5, 8))
        tk.Label(title_frame, textvariable=self.gen_title_var, font=(C["font_family"], 11, "bold"),
                 bg=C["bg_dark"], fg=C["accent_gold"]).pack(side=tk.LEFT)

        # 修复类
        self.heal_frame = tk.LabelFrame(parent, text="修复类", bg=C["bg_dark"], fg=C["accent_gold"],
                                        font=(C["font_family"], 9, "bold"), padx=8, pady=6)
        self.heal_frame.pack(fill=tk.X, padx=8, pady=(0, 6))
        self._populate_medical_buttons(self.heal_frame, self.cb.get_medical_repair_entries(),
                                       lambda e: self._gen_cmd(e["id"]), C["font_family"], 10)

        # 破坏类
        self.harm_frame = tk.LabelFrame(parent, text="破坏类", bg=C["bg_dark"], fg=C["accent_red"],
                                        font=(C["font_family"], 9, "bold"), padx=8, pady=6)
        self.harm_frame.pack(fill=tk.X, padx=8, pady=(0, 6))
        self._populate_medical_buttons(self.harm_frame, self.cb.get_medical_harm_entries(),
                                       lambda e: self._gen_cmd(e["id"]), C["font_family"], 9)

        # 目标选择
        tgt_frame = tk.Frame(parent, bg=C["bg_dark"])
        tgt_frame.pack(fill=tk.X, padx=8, pady=(6, 4))
        tk.Label(tgt_frame, text="目标:", font=(C["font_family"], 9), bg=C["bg_dark"],
                 fg=C["text_secondary"]).pack(side=tk.LEFT)
        dd_target = DarkDropdown(tgt_frame, textvariable=self.med_target_var, width=10,
                                 values=self.cb.get_target_selectors(),
                                 font=(C["font_family"], 10),
                                 bg_entry=C["bg_input"], fg_entry=C["accent_gold"],
                                 bg_listbox=C["bg_surface"], fg_listbox=C["accent_gold"],
                                 select_bg=C["selected_bg"], select_fg=C["accent_gold"])
        dd_target.pack(side=tk.LEFT, padx=6)

        # 设置模式
        settings_row = tk.Frame(parent, bg=C["bg_dark"])
        settings_row.pack(fill=tk.X, padx=8, pady=(8, 0))
        self.settings_btn = tk.Button(settings_row, text="\u2699 设置模式",
                                      command=self._toggle_settings_mode,
                                      font=(C["font_family"], 9), bg=C["btn_normal"], fg=C["btn_text"],
                                      relief=tk.FLAT, padx=10, pady=3, cursor="hand2", bd=0,
                                      activebackground=C["btn_hover"], activeforeground=C["btn_text"])
        self.settings_btn.pack(side=tk.LEFT)
        self._settings_indicator = tk.Label(settings_row, text="",
                                            font=(C["font_family"], 8), bg=C["bg_dark"], fg=C["text_dim"])
        self._settings_indicator.pack(side=tk.LEFT, padx=10)

        # 保存/恢复默认设置按钮（始终显示，垂直排列）
        defaults_frame = tk.Frame(parent, bg=C["bg_dark"])
        defaults_frame.pack(fill=tk.X, padx=8, pady=(8, 0))

        self.restore_defaults_btn = tk.Button(defaults_frame, text="恢复默认配置",
                                              command=self._restore_defaults_settings,
                                              font=(C["font_family"], 9, "bold"),
                                              bg=C["accent_red"], fg="white",
                                              relief=tk.FLAT, padx=10, pady=5, cursor="hand2", bd=0,
                                              activebackground="#a03229", activeforeground="white")
        self.restore_defaults_btn.pack(fill=tk.X, pady=(0, 4))

        self.save_defaults_btn = tk.Button(defaults_frame, text="\uD83D\uDCBE 保存为默认设置",
                                           command=self._save_defaults_settings,
                                           font=(C["font_family"], 9),
                                           bg=C["accent_gold"], fg="#0d0d0d",
                                           relief=tk.FLAT, padx=10, pady=5, cursor="hand2", bd=0,
                                           activebackground="#d4a017", activeforeground="#0d0d0d")
        self.save_defaults_btn.pack(fill=tk.X, pady=(0, 4))

        self._defaults_status = tk.Label(defaults_frame, text="",
                                         font=(C["font_family"], 8), bg=C["bg_dark"], fg=C["accent_gold"])
        self._defaults_status.pack(fill=tk.X)

    def _gen_cmd(self, cmd_id):
        part_id = self.selected_part
        target = self.med_target_var.get()
        cmd = self.cb.build_medical(cmd_id, part_id or None, target)
        self._do_copy(cmd)

    # ========== 右栏 ==========
    def _build_right_panel(self, parent):
        C = self.C
        state_config = load_config("state_fields.json")

        # 快捷命令
        self._quick_frame = tk.LabelFrame(parent, text="快捷命令", bg=C["bg_dark"], fg=C["accent_gold"],
                                          font=(C["font_family"], 9, "bold"), padx=6, pady=6)
        self._quick_frame.pack(fill=tk.X, padx=8, pady=(5, 4))
        self._populate_quick_buttons()

        # 状态设定容器 - 保存引用以便重建
        self._state_outer_frame = tk.Frame(parent, bg=C["bg_dark"])
        self._state_outer_frame.pack(fill=tk.X, padx=8, pady=4)
        self._build_state_buttons(self._state_outer_frame, state_config)

        # 命令历史
        hist_frame = tk.LabelFrame(parent, text="命令历史", bg=C["bg_dark"], fg=C["accent_gold"],
                                   font=(C["font_family"], 9, "bold"), padx=6, pady=6)
        hist_frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=(4, 0))
        self.hist_listbox = tk.Listbox(hist_frame, font=(C["font_mono"], 9), height=8,
                                       bg=C["bg_input"], fg="#00ff88",
                                       selectbackground=C["selected_bg"],
                                       selectforeground=C["accent_gold"],
                                       highlightthickness=0, borderwidth=0)
        self.hist_listbox.pack(fill=tk.BOTH, expand=True)
        self.hist_listbox.bind("<Double-1>", self._reuse_history)

    def _build_state_buttons(self, parent, state_config):
        """在 parent 中构建状态设定按钮"""
        for w in parent.winfo_children():
            w.destroy()

        C = self.C
        fields = state_config.get("fields", {})

        mood_cfg = fields.get("mood", {})
        mood_frame = tk.LabelFrame(parent, text="状态设定", bg=C["bg_dark"], fg=C["accent_gold"],
                                    font=(C["font_family"], 9, "bold"), padx=6, pady=6)
        mood_frame.pack(fill=tk.X, pady=(0, 2))

        tk.Label(mood_frame, text=f"{mood_cfg.get('label', '情绪')}:",
                 font=(C["font_family"], 9), bg=C["bg_dark"], fg=C["text_dim"]).pack(anchor="w", padx=2)
        mood_row = tk.Frame(mood_frame, bg=C["bg_dark"])
        mood_row.pack(fill=tk.X, pady=(1, 3))
        self._populate_state_presets(mood_row, mood_cfg.get("presets", []), "mood", font_size=9)

        for field_key in ["hunger", "thirst", "pain"]:
            field_cfg = fields.get(field_key, {})
            row = tk.Frame(mood_frame, bg=C["bg_dark"])
            row.pack(fill=tk.X, pady=2)
            tk.Label(row, text=f"{field_cfg.get('label', field_key)}:",
                     font=(C["font_family"], 9), bg=C["bg_dark"],
                     fg=C["text_dim"], width=5, anchor="w").pack(side=tk.LEFT)
            self._populate_state_presets(row, field_cfg.get("presets", []), field_key, font_size=9, inline=True)

        temp_cfg = fields.get("temperature", {})
        temp_frame = tk.Frame(mood_frame, bg=C["bg_dark"])
        temp_frame.pack(fill=tk.X, pady=(3, 0))
        tk.Label(temp_frame, text=f"{temp_cfg.get('label', '体温')}:",
                 font=(C["font_family"], 9), bg=C["bg_dark"],
                 fg=C["text_dim"], width=5, anchor="w").pack(side=tk.LEFT)
        self._populate_state_presets(temp_frame, temp_cfg.get("presets", []), "temperature", font_size=9, inline=True)

    @staticmethod
    def _clean_label(raw_label):
        """去除标签末尾的 +XX / -XX 数字后缀，返回纯中文名称。
        如 '高兴+100' -> '高兴', '热+25' -> '热', '25' -> '25'（纯数字保留）"""
        cleaned = re.sub(r'[+-]?\d+$', '', raw_label.strip())
        return cleaned if cleaned else raw_label.strip()

    def _populate_state_presets(self, row_frame, presets, field_key, font_size=9, inline=False):
        """在给定 row_frame 中填充状态预设按钮（大尺寸，无数字）"""
        C = self.C
        for preset in presets:
            if isinstance(preset, dict):
                raw_label = preset.get("label", "")
                cmd = preset.get("cmd", "")
                if not cmd and "field" in preset and "value" in preset:
                    cmd = self.cb.build_setbodyfield(preset["field"], preset["value"])
            else:
                raw_label = str(preset)
                cmd = self.cb.build_setbodyfield(field_key, preset)

            # 计算显示标签：去除数字后缀
            display_label = self._clean_label(raw_label)

            if self._settings_mode:
                btn_frame = tk.Frame(row_frame, bg=C["bg_dark"])
                if inline:
                    btn_frame.pack(side=tk.LEFT, padx=1)
                else:
                    btn_frame.pack(side=tk.LEFT, padx=1)

                btn = tk.Button(btn_frame, text=display_label,
                                command=lambda c=cmd: self._do_copy(c),
                                font=(C["font_family"], font_size), bg=C["btn_normal"],
                                fg=C["btn_text"], relief=tk.FLAT, padx=6, pady=4,
                                cursor="hand2", bd=0, activebackground=C["btn_hover"])
                btn.pack(side=tk.LEFT)

                edit_btn = tk.Button(btn_frame, text="\u270e",
                                     command=lambda p=preset, fk=field_key, fl=raw_label, fc=cmd:
                                     self._open_state_edit_popup(p, fk, fl, fc),
                                     font=(C["font_family"], 8), bg=C["bg_surface"],
                                     fg=C["accent_gold"], relief=tk.FLAT,
                                     padx=4, pady=4, cursor="hand2", bd=0,
                                     activebackground=C["btn_hover"])
                edit_btn.pack(side=tk.LEFT, padx=(2, 0))
            else:
                btn = tk.Button(row_frame, text=display_label,
                                command=lambda c=cmd: self._do_copy(c),
                                font=(C["font_family"], font_size), bg=C["btn_normal"],
                                fg=C["btn_text"], relief=tk.FLAT, padx=6, pady=4,
                                cursor="hand2", bd=0, activebackground=C["btn_hover"])
                if inline:
                    btn.pack(side=tk.LEFT, padx=1)
                else:
                    btn.pack(side=tk.LEFT, padx=1)

    def _build_bottom_bar(self):
        C = self.C
        bar = tk.Frame(self, bg=C["bg_panel"], height=28)
        bar.pack(side=tk.BOTTOM, fill=tk.X)
        bar.pack_propagate(False)
        tk.Label(bar, text="~ 键打开控制台  Ctrl+V 粘贴命令   |   双击历史可重新复制",
                 font=(C["font_family"], 8), bg=C["bg_panel"], fg=C["text_dim"]).pack(side=tk.LEFT, padx=12)
        self.med_status_var = tk.StringVar(value="就绪")
        tk.Label(bar, textvariable=self.med_status_var, font=(C["font_family"], 8),
                 bg=C["bg_panel"], fg=C["text_dim"]).pack(side=tk.RIGHT, padx=12)

    def _do_copy(self, cmd):
        self.command_history.append(cmd)
        if self.hist_listbox:
            self.hist_listbox.insert(0, cmd)
            if self.hist_listbox.size() > 50:
                self.hist_listbox.delete(50)
        if self.on_copy:
            self.on_copy(cmd)
        else:
            try:
                self.master.clipboard_clear()
                self.master.clipboard_append(cmd)
            except Exception:
                pass
        self.med_status_var.set("已复制")

    def _reuse_history(self, event):
        if self.hist_listbox:
            sel = self.hist_listbox.curselection()
            if sel:
                cmd = self.hist_listbox.get(sel[0])
                if self.on_copy:
                    self.on_copy(cmd)
                else:
                    try:
                        self.master.clipboard_clear()
                        self.master.clipboard_append(cmd)
                    except Exception:
                        pass
                self.med_status_var.set("已复制")

    def reload_configs(self):
        self._body_parts_config = load_config("body_parts.json")
        self._draw_body()

    # ========== 医疗按钮填充 ==========
    def _populate_medical_buttons(self, frame, entries, cmd_callback, font_family, font_size):
        for w in frame.winfo_children():
            w.destroy()
        for entry in entries:
            color = entry.get("color", self.C["btn_normal"])
            if self._settings_mode:
                row = tk.Frame(frame, bg=self.C["bg_dark"])
                row.pack(fill=tk.X, padx=2, pady=1)
                btn = tk.Button(row, text=entry["label"],
                                command=lambda e=entry: cmd_callback(e),
                                font=(font_family, font_size), bg=color, fg="white",
                                relief=tk.FLAT, padx=6, pady=4, cursor="hand2", bd=0)
                btn.pack(side=tk.LEFT, fill=tk.X, expand=True)
                edit_btn = tk.Button(row, text="\u270e",
                                     command=lambda e=entry: self._open_edit_popup(e),
                                     font=(font_family, 9), bg=self.C["btn_normal"],
                                     fg=self.C["accent_gold"], relief=tk.FLAT,
                                     padx=6, pady=4, cursor="hand2", bd=0,
                                     activebackground=self.C["btn_hover"])
                edit_btn.pack(side=tk.LEFT, padx=(4, 0))
            else:
                btn = tk.Button(frame, text=entry["label"],
                                command=lambda e=entry: cmd_callback(e),
                                font=(font_family, font_size), bg=color, fg="white",
                                relief=tk.FLAT, padx=6, pady=4, cursor="hand2", bd=0)
                btn.pack(fill=tk.X, padx=2, pady=1)

    # ========== 快捷命令按钮 ==========
    def _populate_quick_buttons(self):
        """填充快捷命令区按钮"""
        if not self._quick_frame:
            return
        for w in self._quick_frame.winfo_children():
            w.destroy()
        C = self.C

        for entry in self.cb.get_quick_entries():
            color = entry.get("color", C["blue_btn"])
            if self._settings_mode:
                row = tk.Frame(self._quick_frame, bg=C["bg_dark"])
                row.pack(fill=tk.X, padx=2, pady=1)
                btn = tk.Button(row, text=entry["label"],
                                command=lambda e=entry: self._do_copy(self.cb.build_quick(e["id"])),
                                font=(C["font_family"], 9), bg=color, fg="white",
                                relief=tk.FLAT, padx=6, pady=4, cursor="hand2", bd=0)
                btn.pack(side=tk.LEFT, fill=tk.X, expand=True)
                edit_btn = tk.Button(row, text="\u270e",
                                     command=lambda e=entry: self._open_quick_edit_popup(e),
                                     font=(C["font_family"], 9), bg=C["btn_normal"],
                                     fg=C["accent_gold"], relief=tk.FLAT,
                                     padx=6, pady=4, cursor="hand2", bd=0,
                                     activebackground=C["btn_hover"])
                edit_btn.pack(side=tk.LEFT, padx=(4, 0))
            else:
                btn = tk.Button(self._quick_frame, text=entry["label"],
                                command=lambda e=entry: self._do_copy(self.cb.build_quick(e["id"])),
                                font=(C["font_family"], 9), bg=color, fg="white",
                                relief=tk.FLAT, padx=6, pady=4, cursor="hand2", bd=0)
                btn.pack(fill=tk.X, padx=2, pady=1)

        # 设置模式下显示添加按钮
        if self._settings_mode:
            add_btn = tk.Button(self._quick_frame, text="+ 添加快捷命令",
                                command=self._open_quick_add_popup,
                                font=(C["font_family"], 9, "bold"), bg="#1a3a1a",
                                fg="#88cc88", relief=tk.FLAT,
                                padx=8, pady=5, cursor="hand2", bd=0,
                                activebackground="#2a4a2a")
            add_btn.pack(fill=tk.X, padx=2, pady=(4, 1))

    def _rebuild_quick_buttons(self):
        """重建快捷命令区"""
        self.cb._cfg = load_config("commands.json")
        self._populate_quick_buttons()

    def _open_quick_edit_popup(self, entry):
        """打开快捷命令编辑弹窗"""
        self._close_edit_popup()
        popup = tk.Toplevel(self.master)
        popup.title("编辑快捷命令")
        popup.configure(bg="#1a1a1a")
        popup.resizable(False, False)
        popup.transient(self.master)
        popup.grab_set()
        popup.protocol("WM_DELETE_WINDOW", lambda: self._exit_settings_from_popup(popup))

        inner = tk.Frame(popup, bg="#1a1a1a", padx=16, pady=16)
        inner.pack()
        C = self.C

        tk.Label(inner, text="编辑快捷命令", font=(C["font_family"], 12, "bold"),
                 bg="#1a1a1a", fg="#c8960c").pack(pady=(0, 12))

        tk.Label(inner, text="按钮名称", font=(C["font_family"], 9),
                 bg="#1a1a1a", fg="#a89880").pack(anchor="w")
        name_var = tk.StringVar(value=entry.get("label", ""))
        name_entry = tk.Entry(inner, textvariable=name_var, font=(C["font_family"], 10),
                              bg="#2a2a2a", fg="#e8dcc8", insertbackground="#c8960c",
                              relief=tk.FLAT, bd=0, highlightthickness=1,
                              highlightbackground="#444444", highlightcolor="#c8960c")
        name_entry.pack(fill=tk.X, ipady=4, pady=(2, 10))

        tk.Label(inner, text="命令代码", font=(C["font_family"], 9),
                 bg="#1a1a1a", fg="#a89880").pack(anchor="w")
        code_var = tk.StringVar(value=entry.get("format", ""))
        code_entry = tk.Entry(inner, textvariable=code_var, font=(C["font_mono"], 10),
                              bg="#2a2a2a", fg="#e8dcc8", insertbackground="#c8960c",
                              relief=tk.FLAT, bd=0, highlightthickness=1,
                              highlightbackground="#444444", highlightcolor="#c8960c")
        code_entry.pack(fill=tk.X, ipady=4, pady=(2, 12))

        btn_row = tk.Frame(inner, bg="#1a1a1a")
        btn_row.pack(fill=tk.X)
        tk.Button(btn_row, text="取消",
                  command=lambda: self._exit_settings_from_popup(popup),
                  font=(C["font_family"], 10), bg="#3a3030",
                  fg="#a08080", relief=tk.FLAT, padx=16, pady=5,
                  cursor="hand2", bd=0, activebackground="#4a3838").pack(side=tk.LEFT, padx=(0, 8))
        tk.Button(btn_row, text="保存",
                  command=lambda: self._save_quick_edit(
                      entry, popup, name_var.get().strip(), code_var.get().strip()),
                  font=(C["font_family"], 10, "bold"), bg="#2a3820",
                  fg="#c8960c", relief=tk.FLAT, padx=16, pady=5,
                  cursor="hand2", bd=0, activebackground="#3a5030").pack(side=tk.LEFT)

        popup.update_idletasks()
        popup.geometry("")
        self._edit_popup = popup
        name_entry.focus_set()

    def _save_quick_edit(self, entry, popup, new_label, new_format):
        if not new_label:
            self.med_status_var.set("名称不能为空")
            return
        if not new_format:
            self.med_status_var.set("命令代码不能为空")
            return
        try:
            config = load_config("commands.json")
            for e in config.get("quick_commands", []):
                if e.get("id") == entry["id"]:
                    e["label"] = new_label
                    e["format"] = new_format
                    break
            save_config("commands.json", config)
            self._rebuild_quick_buttons()
            self.med_status_var.set(f"已保存: {new_label}")
        except Exception as ex:
            self.med_status_var.set(f"保存失败: {ex}")
        self._close_edit_popup()

    def _open_quick_add_popup(self):
        """打开添加快捷命令弹窗"""
        self._close_edit_popup()
        popup = tk.Toplevel(self.master)
        popup.title("添加快捷命令")
        popup.configure(bg="#1a1a1a")
        popup.resizable(False, False)
        popup.transient(self.master)
        popup.grab_set()
        popup.protocol("WM_DELETE_WINDOW", lambda: popup.destroy())

        inner = tk.Frame(popup, bg="#1a1a1a", padx=16, pady=16)
        inner.pack()
        C = self.C

        tk.Label(inner, text="添加快捷命令", font=(C["font_family"], 12, "bold"),
                 bg="#1a1a1a", fg="#c8960c").pack(pady=(0, 12))

        tk.Label(inner, text="按钮名称", font=(C["font_family"], 9),
                 bg="#1a1a1a", fg="#a89880").pack(anchor="w")
        name_var = tk.StringVar()
        name_entry = tk.Entry(inner, textvariable=name_var, font=(C["font_family"], 10),
                              bg="#2a2a2a", fg="#e8dcc8", insertbackground="#c8960c",
                              relief=tk.FLAT, bd=0, highlightthickness=1,
                              highlightbackground="#444444", highlightcolor="#c8960c")
        name_entry.pack(fill=tk.X, ipady=4, pady=(2, 10))

        tk.Label(inner, text="命令代码", font=(C["font_family"], 9),
                 bg="#1a1a1a", fg="#a89880").pack(anchor="w")
        code_var = tk.StringVar()
        code_entry = tk.Entry(inner, textvariable=code_var, font=(C["font_mono"], 10),
                              bg="#2a2a2a", fg="#e8dcc8", insertbackground="#c8960c",
                              relief=tk.FLAT, bd=0, highlightthickness=1,
                              highlightbackground="#444444", highlightcolor="#c8960c")
        code_entry.pack(fill=tk.X, ipady=4, pady=(2, 12))

        btn_row = tk.Frame(inner, bg="#1a1a1a")
        btn_row.pack(fill=tk.X)
        tk.Button(btn_row, text="取消",
                  command=popup.destroy,
                  font=(C["font_family"], 10), bg="#3a3030",
                  fg="#a08080", relief=tk.FLAT, padx=16, pady=5,
                  cursor="hand2", bd=0, activebackground="#4a3838").pack(side=tk.LEFT, padx=(0, 8))
        tk.Button(btn_row, text="添加",
                  command=lambda: self._save_quick_add(
                      popup, name_var.get().strip(), code_var.get().strip()),
                  font=(C["font_family"], 10, "bold"), bg="#2a3820",
                  fg="#c8960c", relief=tk.FLAT, padx=16, pady=5,
                  cursor="hand2", bd=0, activebackground="#3a5030").pack(side=tk.LEFT)

        popup.update_idletasks()
        popup.geometry("")
        self._edit_popup = popup
        name_entry.focus_set()

    def _save_quick_add(self, popup, new_label, new_format):
        if not new_label:
            self.med_status_var.set("名称不能为空")
            return
        if not new_format:
            self.med_status_var.set("命令代码不能为空")
            return
        try:
            import hashlib, time
            new_id = "qc_" + hashlib.md5((new_label + str(time.time())).encode()).hexdigest()[:8]
            config = load_config("commands.json")
            qc_list = config.setdefault("quick_commands", [])
            qc_list.append({
                "id": new_id,
                "label": new_label,
                "format": new_format,
                "color": self.C["blue_btn"]
            })
            save_config("commands.json", config)
            self._rebuild_quick_buttons()
            self.med_status_var.set(f"已添加: {new_label}")
        except Exception as ex:
            self.med_status_var.set(f"添加失败: {ex}")
        self._close_edit_popup()

    # ========== 设置模式 ==========
    def _toggle_settings_mode(self):
        self._settings_mode = not self._settings_mode
        if self._settings_mode:
            self.settings_btn.config(text="\u2713 退出设置", bg=self.C["accent_gold"],
                                     fg="#0d0d0d")
            self._settings_indicator.config(text="设置模式 - 点击 \u270e 编辑按钮", fg=self.C["accent_gold"])
        else:
            self.settings_btn.config(text="\u2699 设置模式", bg=self.C["btn_normal"],
                                     fg=self.C["btn_text"])
            self._settings_indicator.config(text="", fg=self.C["text_dim"])
            self._close_edit_popup()
        self._rebuild_medical_buttons()
        self._rebuild_state_buttons()
        self._rebuild_quick_buttons()

    def _save_defaults_settings(self):
        """保存当前设置作为默认设置"""
        try:
            msg = save_defaults()
            self._defaults_status.config(text=msg)
            self.after(3000, lambda: self._defaults_status.config(text=""))
        except Exception as e:
            self._defaults_status.config(text=f"保存失败: {e}")
            self.after(5000, lambda: self._defaults_status.config(text=""))

    def _restore_defaults_settings(self):
        """从 defaults/ 恢复用户保存的默认设置"""
        if not messagebox.askyesno("确认恢复",
                                    "即将用已保存的默认配置覆盖当前所有设置（按钮、命令、分类等），确定继续？",
                                    icon="warning", parent=self.winfo_toplevel()):
            return
        try:
            msg, restored = restore_user_defaults()
            self._defaults_status.config(text=msg)
            if restored:
                # 重新加载所有配置
                self.cb.reload_configs()
                # 重建面板
                self._rebuild_medical_buttons()
                self._rebuild_state_buttons()
                self._rebuild_quick_buttons()
                # 通知主窗口重建所有面板
                self.event_generate("<<ConfigReloaded>>", when="tail")
            self.after(3000, lambda: self._defaults_status.config(text=""))
        except Exception as e:
            self._defaults_status.config(text=f"恢复失败: {e}")
            self.after(5000, lambda: self._defaults_status.config(text=""))

    def _rebuild_medical_buttons(self):
        if self.heal_frame:
            self._populate_medical_buttons(self.heal_frame, self.cb.get_medical_repair_entries(),
                                           lambda e: self._gen_cmd(e["id"]),
                                           self.C["font_family"], 10)
        if self.harm_frame:
            self._populate_medical_buttons(self.harm_frame, self.cb.get_medical_harm_entries(),
                                           lambda e: self._gen_cmd(e["id"]),
                                           self.C["font_family"], 9)

    def _rebuild_state_buttons(self):
        """根据设置模式重建状态设定按钮"""
        if hasattr(self, "_state_outer_frame") and self._state_outer_frame:
            state_config = load_config("state_fields.json")
            self._build_state_buttons(self._state_outer_frame, state_config)

    # ========== 医疗按钮编辑弹窗 ==========
    def _open_edit_popup(self, entry):
        self._close_edit_popup()
        popup = tk.Toplevel(self.master)
        popup.title("编辑按钮")
        popup.configure(bg="#1a1a1a")
        popup.resizable(False, False)
        popup.transient(self.master)
        popup.grab_set()
        popup.protocol("WM_DELETE_WINDOW", lambda: self._exit_settings_from_popup(popup))

        inner = tk.Frame(popup, bg="#1a1a1a", padx=16, pady=16)
        inner.pack()

        tk.Label(inner, text="编辑医疗按钮", font=(self.C["font_family"], 12, "bold"),
                 bg="#1a1a1a", fg="#c8960c").pack(pady=(0, 12))

        tk.Label(inner, text="按钮名称", font=(self.C["font_family"], 9),
                 bg="#1a1a1a", fg="#a89880").pack(anchor="w")
        name_var = tk.StringVar(value=entry.get("label", ""))
        name_entry = tk.Entry(inner, textvariable=name_var, font=(self.C["font_family"], 10),
                              bg="#2a2a2a", fg="#e8dcc8", insertbackground="#c8960c",
                              relief=tk.FLAT, bd=0, highlightthickness=1,
                              highlightbackground="#444444", highlightcolor="#c8960c")
        name_entry.pack(fill=tk.X, ipady=4, pady=(2, 10))

        tk.Label(inner, text="按钮代码（format）", font=(self.C["font_family"], 9),
                 bg="#1a1a1a", fg="#a89880").pack(anchor="w")
        code_var = tk.StringVar(value=entry.get("format", ""))
        code_entry = tk.Entry(inner, textvariable=code_var, font=(self.C["font_mono"], 10),
                              bg="#2a2a2a", fg="#e8dcc8", insertbackground="#c8960c",
                              relief=tk.FLAT, bd=0, highlightthickness=1,
                              highlightbackground="#444444", highlightcolor="#c8960c")
        code_entry.pack(fill=tk.X, ipady=4, pady=(2, 12))

        btn_row = tk.Frame(inner, bg="#1a1a1a")
        btn_row.pack(fill=tk.X)
        tk.Button(btn_row, text="取消",
                  command=lambda: self._exit_settings_from_popup(popup),
                  font=(self.C["font_family"], 10), bg="#3a3030",
                  fg="#a08080", relief=tk.FLAT, padx=16, pady=5,
                  cursor="hand2", bd=0, activebackground="#4a3838").pack(side=tk.LEFT, padx=(0, 8))
        tk.Button(btn_row, text="保存",
                  command=lambda: self._save_entry_edit(
                      entry, popup, name_var.get().strip(), code_var.get().strip()),
                  font=(self.C["font_family"], 10, "bold"), bg="#2a3820",
                  fg="#c8960c", relief=tk.FLAT, padx=16, pady=5,
                  cursor="hand2", bd=0, activebackground="#3a5030").pack(side=tk.LEFT)

        popup.update_idletasks()
        popup.geometry("")
        self._edit_popup = popup

    def _close_edit_popup(self):
        if self._edit_popup:
            try:
                self._edit_popup.destroy()
            except Exception:
                pass
            self._edit_popup = None

    def _exit_settings_from_popup(self, popup):
        if self._settings_mode:
            self._settings_mode = False
            self.settings_btn.config(text="\u2699 设置模式", bg=self.C["btn_normal"],
                                     fg=self.C["btn_text"])
            self._settings_indicator.config(text="", fg=self.C["text_dim"])
            self._rebuild_medical_buttons()
            self._rebuild_state_buttons()
        self._close_edit_popup()

    def _save_entry_edit(self, entry, popup, new_label, new_format):
        if not new_label:
            self.med_status_var.set("名称不能为空")
            return
        if not new_format:
            self.med_status_var.set("代码不能为空")
            return

        entry["label"] = new_label
        entry["format"] = new_format

        try:
            config = load_config("commands.json")
            for category in ["medical_repair", "medical_harm"]:
                for e in config.get(category, []):
                    if e.get("id") == entry["id"]:
                        e["label"] = new_label
                        e["format"] = new_format
                        break
            save_config("commands.json", config)
            self.cb._cfg = config
            self._rebuild_medical_buttons()
            self.med_status_var.set(f"已保存: {new_label}")
        except Exception as ex:
            self.med_status_var.set(f"保存失败: {ex}")

        self._close_edit_popup()

    # ========== 状态按钮编辑弹窗 ==========
    def _open_state_edit_popup(self, preset, field_key, current_label, current_cmd):
        self._close_edit_popup()
        popup = tk.Toplevel(self.master)
        popup.title("编辑状态按钮")
        popup.configure(bg="#1a1a1a")
        popup.resizable(False, False)
        popup.transient(self.master)
        popup.grab_set()
        popup.protocol("WM_DELETE_WINDOW", lambda: self._exit_settings_from_popup(popup))

        inner = tk.Frame(popup, bg="#1a1a1a", padx=16, pady=16)
        inner.pack()

        tk.Label(inner, text="编辑状态按钮", font=(self.C["font_family"], 12, "bold"),
                 bg="#1a1a1a", fg="#c8960c").pack(pady=(0, 12))

        tk.Label(inner, text="按钮名称", font=(self.C["font_family"], 9),
                 bg="#1a1a1a", fg="#a89880").pack(anchor="w")
        name_var = tk.StringVar(value=current_label)
        name_entry = tk.Entry(inner, textvariable=name_var, font=(self.C["font_family"], 10),
                              bg="#2a2a2a", fg="#e8dcc8", insertbackground="#c8960c",
                              relief=tk.FLAT, bd=0, highlightthickness=1,
                              highlightbackground="#444444", highlightcolor="#c8960c")
        name_entry.pack(fill=tk.X, ipady=4, pady=(2, 10))

        tk.Label(inner, text="按钮代码", font=(self.C["font_family"], 9),
                 bg="#1a1a1a", fg="#a89880").pack(anchor="w")
        code_var = tk.StringVar(value=current_cmd)
        code_entry = tk.Entry(inner, textvariable=code_var, font=(self.C["font_mono"], 10),
                              bg="#2a2a2a", fg="#e8dcc8", insertbackground="#c8960c",
                              relief=tk.FLAT, bd=0, highlightthickness=1,
                              highlightbackground="#444444", highlightcolor="#c8960c")
        code_entry.pack(fill=tk.X, ipady=4, pady=(2, 12))

        btn_row = tk.Frame(inner, bg="#1a1a1a")
        btn_row.pack(fill=tk.X)
        tk.Button(btn_row, text="取消",
                  command=lambda: self._exit_settings_from_popup(popup),
                  font=(self.C["font_family"], 10), bg="#3a3030",
                  fg="#a08080", relief=tk.FLAT, padx=16, pady=5,
                  cursor="hand2", bd=0, activebackground="#4a3838").pack(side=tk.LEFT, padx=(0, 8))
        tk.Button(btn_row, text="保存",
                  command=lambda: self._save_state_edit(
                      preset, field_key, popup,
                      name_var.get().strip(), code_var.get().strip()),
                  font=(self.C["font_family"], 10, "bold"), bg="#2a3820",
                  fg="#c8960c", relief=tk.FLAT, padx=16, pady=5,
                  cursor="hand2", bd=0, activebackground="#3a5030").pack(side=tk.LEFT)

        popup.update_idletasks()
        popup.geometry("")
        self._edit_popup = popup

    def _save_state_edit(self, preset, field_key, popup, new_label, new_cmd):
        if not new_label:
            self.med_status_var.set("名称不能为空")
            return
        if not new_cmd:
            self.med_status_var.set("代码不能为空")
            return

        try:
            # 重新加载配置文件（获取最新磁盘数据，避免直接修改旧内存引用导致保存失败）
            config = load_config("state_fields.json")
            fields = config.get("fields", {})
            target_field = fields.get(field_key, {})
            target_presets = target_field.get("presets", [])

            if isinstance(preset, dict):
                # 通过旧 label 在最新配置中找到对应预设并更新
                old_label = preset.get("label", "")
                for i, p in enumerate(target_presets):
                    if isinstance(p, dict) and p.get("label") == old_label:
                        target_presets[i] = {"label": new_label, "cmd": new_cmd}
                        break
            else:
                # 兼容旧格式（纯数字/字符串）
                for i, p in enumerate(target_presets):
                    if p is preset or (isinstance(p, (int, float)) and str(p) == str(preset)):
                        target_presets[i] = {"label": new_label, "cmd": new_cmd}
                        break

            save_config("state_fields.json", config)
            self._rebuild_state_buttons()
            self.med_status_var.set(f"已保存: {new_label}")
        except Exception as ex:
            self.med_status_var.set(f"保存失败: {ex}")

        self._close_edit_popup()
