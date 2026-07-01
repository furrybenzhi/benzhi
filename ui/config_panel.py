# -*- coding: utf-8 -*-
"""配置管理面板：口令码导入导出、恢复默认、配置文件状态查看"""
import tkinter as tk
from tkinter import ttk
from core.config_manager import get_config_status, export_passcode, apply_passcode, restore_defaults


class ConfigPanel(tk.Frame):
    def __init__(self, master, colors: dict, on_config_changed=None, **kw):
        super().__init__(master, bg=colors["bg_dark"], **kw)
        self.C = colors
        self.on_config_changed = on_config_changed
        self._build_layout()

    def _build_layout(self):
        C = self.C
        PAD = 12

        # 标题
        header = tk.Frame(self, bg=C["bg_dark"])
        header.pack(fill=tk.X, padx=PAD, pady=(PAD, 4))
        tk.Label(header, text="配置管理", font=(C["font_family"], 14, "bold"),
                 bg=C["bg_dark"], fg=C["accent_gold"]).pack(side=tk.LEFT)

        # 配置文件状态表格
        status_frame = tk.LabelFrame(self, text="配置文件状态", bg=C["bg_dark"],
                                     fg=C["accent_gold"], font=(C["font_family"], 10, "bold"),
                                     padx=PAD, pady=PAD)
        status_frame.pack(fill=tk.X, padx=PAD, pady=(0, PAD))

        self.status_tree = ttk.Treeview(status_frame, columns=("name", "md5", "size"),
                                        show="headings", height=5)
        self.status_tree.heading("name", text="文件名", anchor=tk.W)
        self.status_tree.heading("md5", text="校验 (MD5前8位)", anchor=tk.W)
        self.status_tree.heading("size", text="大小", anchor=tk.W)
        self.status_tree.column("name", width=180, minwidth=120)
        self.status_tree.column("md5", width=140, minwidth=100)
        self.status_tree.column("size", width=80, minwidth=60)
        self.status_tree.pack(fill=tk.X)

        self._refresh_status()

        tk.Button(status_frame, text="刷新状态", command=self._refresh_status,
                  font=(C["font_family"], 9), bg=C["btn_normal"], fg=C["btn_text"],
                  relief=tk.FLAT, padx=12, pady=4, cursor="hand2", bd=0).pack(pady=(8, 0))

        # 口令码导入
        import_frame = tk.LabelFrame(self, text="导入配置 (口令码)", bg=C["bg_dark"],
                                     fg=C["accent_gold"], font=(C["font_family"], 10, "bold"),
                                     padx=PAD, pady=PAD)
        import_frame.pack(fill=tk.X, padx=PAD, pady=(0, PAD))

        tk.Label(import_frame, text="粘贴口令码到下方输入框，点击「应用」更新所有配置：",
                 font=(C["font_family"], 9), bg=C["bg_dark"], fg=C["text_secondary"]).pack(anchor="w", pady=(0, 6))

        self.passcode_var = tk.StringVar()
        pc_entry = tk.Entry(import_frame, textvariable=self.passcode_var,
                            font=(C["font_mono"], 10), bg=C["bg_input"], fg=C["accent_gold"],
                            insertbackground=C["accent_gold"], relief="solid")
        pc_entry.pack(fill=tk.X, pady=(0, 8))

        btn_row = tk.Frame(import_frame, bg=C["bg_dark"])
        btn_row.pack(fill=tk.X)
        tk.Button(btn_row, text="应用", command=self._apply_passcode,
                  font=(C["font_family"], 10, "bold"), bg=C["green_btn"], fg="white",
                  relief=tk.FLAT, padx=20, pady=6, cursor="hand2", bd=0).pack(side=tk.LEFT, padx=(0, 8))
        tk.Button(btn_row, text="清空", command=lambda: self.passcode_var.set(""),
                  font=(C["font_family"], 10), bg=C["btn_normal"], fg=C["btn_text"],
                  relief=tk.FLAT, padx=12, pady=6, cursor="hand2", bd=0).pack(side=tk.LEFT)

        self.import_status_var = tk.StringVar(value="")
        tk.Label(import_frame, textvariable=self.import_status_var, font=(C["font_family"], 9),
                 bg=C["bg_dark"], fg=C["accent_gold"]).pack(anchor="w", pady=(6, 0))

        # 导出和恢复
        action_frame = tk.LabelFrame(self, text="配置操作", bg=C["bg_dark"],
                                     fg=C["accent_gold"], font=(C["font_family"], 10, "bold"),
                                     padx=PAD, pady=PAD)
        action_frame.pack(fill=tk.X, padx=PAD)

        tk.Button(action_frame, text="导出当前配置为口令码", command=self._export_passcode,
                  font=(C["font_family"], 10), bg=C["blue_btn"], fg="white",
                  relief=tk.FLAT, padx=16, pady=8, cursor="hand2", bd=0).pack(fill=tk.X, pady=2)

        self.export_status_var = tk.StringVar(value="")
        tk.Label(action_frame, textvariable=self.export_status_var, font=(C["font_family"], 9),
                 bg=C["bg_dark"], fg=C["text_secondary"], wraplength=500).pack(anchor="w", pady=(2, 8))

        tk.Button(action_frame, text="恢复默认配置", command=self._restore_defaults,
                  font=(C["font_family"], 10), bg=C["orange_btn"], fg="white",
                  relief=tk.FLAT, padx=16, pady=8, cursor="hand2", bd=0).pack(fill=tk.X, pady=2)

        self.restore_status_var = tk.StringVar(value="")
        tk.Label(action_frame, textvariable=self.restore_status_var, font=(C["font_family"], 9),
                 bg=C["bg_dark"], fg=C["accent_gold"]).pack(anchor="w", pady=(2, 0))

    def _refresh_status(self):
        for item in self.status_tree.get_children():
            self.status_tree.delete(item)
        status = get_config_status()
        for name, info in status.items():
            if info.get("exists"):
                size_kb = f"{info['size'] / 1024:.1f} KB"
                self.status_tree.insert("", tk.END, values=(name, info.get("md5", "-"), size_kb))
            else:
                self.status_tree.insert("", tk.END, values=(name, "未创建", "-"))

    def _apply_passcode(self):
        pc = self.passcode_var.get().strip()
        if not pc:
            self.import_status_var.set("请输入口令码")
            return
        try:
            updated = apply_passcode(pc)
            self.import_status_var.set(f"成功更新 {len(updated)} 个配置文件: {', '.join(updated)}")
            self._refresh_status()
            if self.on_config_changed:
                self.on_config_changed()
        except Exception as e:
            self.import_status_var.set(f"导入失败: {e}")

    def _export_passcode(self):
        try:
            pc = export_passcode()
            try:
                self.master.clipboard_clear()
                self.master.clipboard_append(pc)
                self.export_status_var.set(f"口令码已复制到剪贴板 ({len(pc)} 字符)\n{pc[:80]}...")
            except Exception:
                self.export_status_var.set(f"复制失败，口令码:\n{pc}")
        except Exception as e:
            self.export_status_var.set(f"导出失败: {e}")

    def _restore_defaults(self):
        try:
            reset = restore_defaults()
            self.restore_status_var.set(f"已重置 {len(reset)} 个配置文件: {', '.join(reset)}")
            self._refresh_status()
            if self.on_config_changed:
                self.on_config_changed()
        except Exception as e:
            self.restore_status_var.set(f"恢复失败: {e}")
