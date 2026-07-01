# -*- coding: utf-8 -*-
"""物品搜索面板：搜索 + 分类浏览 + spawn 命令 + exitlayer + 物品编辑"""
import os
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk
from core.command_builder import CommandBuilder
from core.item_db import ItemDB
from ui import DarkDropdown


class SearchPanel(tk.Frame):
    def __init__(self, master, colors: dict, command_builder: CommandBuilder,
                 item_db: ItemDB, on_copy_callback=None, **kw):
        super().__init__(master, bg=colors["bg_dark"], **kw)
        self.C = colors
        self.cb = command_builder
        self.db = item_db
        self.on_copy = on_copy_callback
        self._items_loaded = False
        self._current_item_id_for_spawn = None
        self._preview_photo = None
        self._user_texture_photo = None  # 用户自定义图片预览
        self._selected_texture_path = ""  # 当前编辑弹窗中选择的图片路径

        # 编辑模式
        self._edit_mode = False
        self._edit_popup = None
        self._edit_mode_btn = None
        self._add_item_btn = None
        self._edit_indicator = None

        self.search_var = tk.StringVar()
        self.pos_var2 = tk.StringVar(value="player")
        self.cond_var2 = tk.StringVar(value="1.0")
        self.amt_var2 = tk.StringVar(value="1")
        self.exitlayer_var2 = tk.StringVar(value="")
        self.cmd_var = tk.StringVar()
        self.result_label = None

        self._build_layout()

    def on_show(self):
        if not self._items_loaded:
            cat_names = self.db.get_sorted_categories()
            for cn in cat_names:
                items = self.db.get_category_items(cn)
                self.cat_listbox.insert(tk.END, f" {cn} ({len(items)})")
            if self.cat_listbox.size() > 0:
                self.cat_listbox.selection_set(0)
                self._on_category_select(None)
            self._items_loaded = True

    def _build_layout(self):
        C = self.C

        # 搜索栏
        search_frame = tk.Frame(self, bg=C["bg_dark"])
        search_frame.pack(fill=tk.X, padx=2, pady=(4, 4))
        tk.Label(search_frame, text="搜索", font=(C["font_family"], 10, "bold"),
                 bg=C["bg_dark"], fg=C["accent_gold"]).pack(side=tk.LEFT, padx=(4, 8))
        self.search_var.trace_add("write", lambda *a: self._do_search())
        se = ttk.Entry(search_frame, textvariable=self.search_var, font=(C["font_family"], 11), width=30)
        se.pack(side=tk.LEFT)
        tk.Label(search_frame, text="输入中文关键词实时过滤", font=(C["font_family"], 9),
                 bg=C["bg_dark"], fg=C["text_dim"]).pack(side=tk.LEFT, padx=10)
        ttk.Button(search_frame, text="清空", command=self._clear_search, width=6).pack(side=tk.RIGHT, padx=4)

        # 编辑模式按钮
        self._edit_mode_btn = tk.Button(search_frame, text="\u2699 编辑模式",
                                        command=self._toggle_edit_mode,
                                        font=(C["font_family"], 9), bg=C["btn_normal"],
                                        fg=C["btn_text"], relief=tk.FLAT,
                                        padx=8, pady=2, cursor="hand2", bd=0,
                                        activebackground=C["btn_hover"])
        self._edit_mode_btn.pack(side=tk.RIGHT, padx=4)
        self._edit_indicator = tk.Label(search_frame, text="",
                                        font=(C["font_family"], 8), bg=C["bg_dark"],
                                        fg=C["text_dim"])
        self._edit_indicator.pack(side=tk.RIGHT, padx=(0, 4))

        # 添加物品按钮（编辑模式下显示，放在工具栏区）
        self._add_item_btn = tk.Button(search_frame, text="+ 添加物品",
                                       command=self._open_add_item_popup,
                                       font=(C["font_family"], 9, "bold"), bg="#1a3a1a",
                                       fg="#88cc88", relief=tk.FLAT,
                                       padx=8, pady=2, cursor="hand2", bd=0,
                                       activebackground="#2a4a2a")

        self.result_label = tk.Label(search_frame, text="", font=(C["font_family"], 10),
                                     bg=C["bg_dark"], fg=C["accent_gold"])
        self.result_label.pack(side=tk.RIGHT, padx=8)

        upper = tk.Frame(self, bg=C["bg_dark"])
        upper.pack(fill=tk.BOTH, expand=True, pady=(0, 2))

        # 左侧：分类列表 + 物品列表
        up_left = tk.Frame(upper, bg=C["bg_dark"])
        up_left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        cat_frame = tk.Frame(up_left, bg=C["bg_panel"])
        cat_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 4))
        tk.Label(cat_frame, text=" 分 类 ", font=(C["font_family"], 9, "bold"),
                 bg=C["bg_panel"], fg=C["accent_gold"]).pack(pady=(4, 0))
        self.cat_listbox = tk.Listbox(cat_frame, font=(C["font_family"], 10), width=13,
                                      bg=C["bg_surface"], fg=C["text_primary"],
                                      selectbackground=C["selected_bg"],
                                      selectforeground=C["accent_gold"],
                                      highlightthickness=0, borderwidth=1, relief="solid",
                                      highlightbackground=C["border"], exportselection=False)
        self.cat_listbox.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)
        cat_scroll = tk.Scrollbar(cat_frame, orient=tk.VERTICAL, command=self.cat_listbox.yview,
                                  bg=C["bg_surface"], troughcolor=C["bg_panel"])
        self.cat_listbox.configure(yscrollcommand=cat_scroll.set)
        cat_scroll.pack(side=tk.RIGHT, fill=tk.Y, pady=4)
        self.cat_listbox.bind("<<ListboxSelect>>", self._on_category_select)

        # 物品列表 Treeview
        list_frame = tk.Frame(up_left, bg=C["bg_dark"])
        list_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        cols = ("cn_name", "item_id", "shortcut", "desc")
        self.tree = ttk.Treeview(list_frame, columns=cols, show="headings", selectmode="browse")
        self.tree.heading("cn_name", text="中文名称", anchor=tk.W)
        self.tree.heading("item_id", text="物品ID", anchor=tk.W)
        self.tree.heading("shortcut", text="快捷代码", anchor=tk.W)
        self.tree.heading("desc", text="描述", anchor=tk.W)
        self.tree.column("cn_name", width=130, minwidth=80)
        self.tree.column("item_id", width=160, minwidth=80)
        self.tree.column("shortcut", width=140, minwidth=80)
        self.tree.column("desc", width=240, minwidth=120)
        # 快捷代码列默认隐藏，编辑模式时可见
        self.tree.column("shortcut", width=0, minwidth=0, stretch=False)
        self.tree.pack(fill=tk.BOTH, expand=True)
        ts = tk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=ts.set)
        ts.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.bind("<<TreeviewSelect>>", self._on_item_select)
        self.tree.bind("<Double-1>", self._on_item_double_click)

        # 右侧：预览 + spawn
        up_right = tk.Frame(upper, bg=C["bg_panel"])
        up_right.pack(side=tk.RIGHT, fill=tk.BOTH, padx=(4, 0))
        self._build_spawn_panel(up_right)

    def _build_spawn_panel(self, parent):
        C = self.C
        pad = 8
        tk.Label(parent, text=" 物 品 预 览 ", font=(C["font_family"], 9, "bold"),
                 bg=C["bg_panel"], fg=C["accent_gold"]).pack(pady=(pad, 2))

        pf = tk.Frame(parent, bg=C["item_preview_bg"], width=260, height=150,
                      highlightbackground=C["border"], highlightthickness=1)
        pf.pack(pady=(0, pad), padx=pad)
        pf.pack_propagate(False)
        self.preview_label = tk.Label(pf, text="◈\n选择物品查看预览",
                                      font=(C["font_family"], 12), bg=C["item_preview_bg"],
                                      fg=C["text_dim"])
        self.preview_label.pack(expand=True)

        self.info_label = tk.Label(parent, text="", font=(C["font_family"], 10),
                                   bg=C["bg_panel"], fg=C["text_secondary"],
                                   wraplength=280, justify=tk.LEFT)
        self.info_label.pack(pady=(0, 2), padx=pad)

        tk.Frame(parent, bg=C["border"], height=1).pack(fill=tk.X, padx=pad, pady=4)
        tk.Label(parent, text=" 属 性 设 置 ", font=(C["font_family"], 9, "bold"),
                 bg=C["bg_panel"], fg=C["accent_gold"]).pack(pady=(0, 4))

        for label, var, vals in [
            ("位置", self.pos_var2, self.cb.get_spawn_pos_values()),
            ("完整度", self.cond_var2, self.cb.get_spawn_cond_values()),
            ("数量", self.amt_var2, self.cb.get_spawn_amt_values()),
        ]:
            row = tk.Frame(parent, bg=C["bg_panel"])
            row.pack(fill=tk.X, padx=pad, pady=2)
            tk.Label(row, text=label, font=(C["font_family"], 9), bg=C["bg_panel"],
                     fg=C["text_secondary"], width=5, anchor=tk.W).pack(side=tk.LEFT)
            dd = DarkDropdown(row, textvariable=var, values=vals, width=12,
                              font=(C["font_family"], 10),
                              bg_entry=C["bg_input"], fg_entry=C["accent_gold"],
                              bg_listbox=C["bg_surface"], fg_listbox=C["accent_gold"],
                              select_bg=C["selected_bg"], select_fg=C["accent_gold"])
            dd.pack(side=tk.LEFT, padx=(8, 0))
            var.trace_add("write", lambda *a: self._update_command())

        tk.Frame(parent, bg=C["border"], height=1).pack(fill=tk.X, padx=pad, pady=6)

        tk.Label(parent, text=" spawn 命令 ", font=(C["font_family"], 9, "bold"),
                 bg=C["bg_panel"], fg=C["accent_gold"]).pack()
        tk.Entry(parent, textvariable=self.cmd_var, font=(C["font_mono"], 10),
                 bg=C["bg_input"], fg="#FFFF00",
                 insertbackground=C["accent_gold"], relief="solid",
                 state="readonly", readonlybackground=C["bg_input"]).pack(fill=tk.X, padx=pad, pady=(2, 4))

        bf = tk.Frame(parent, bg=C["bg_panel"])
        bf.pack(fill=tk.X, padx=pad, pady=(0, 4))

        self.copy_btn = tk.Button(bf, text="复制命令", command=self._copy_command,
                                  font=(C["font_family"], 10, "bold"), bg=C["accent_dimred"],
                                  fg="white", relief=tk.FLAT, padx=8, pady=5, cursor="hand2", bd=0)
        self.copy_btn.pack(fill=tk.X, pady=1)
        self.copy_btn.configure(state=tk.DISABLED)

        self.copy_btn5 = tk.Button(bf, text="批量 x5 复制", command=lambda: self._copy_batch(5),
                                   font=(C["font_family"], 9), bg=C["btn_normal"], fg=C["btn_text"],
                                   relief=tk.FLAT, padx=6, pady=3, cursor="hand2", bd=0)
        self.copy_btn5.pack(fill=tk.X, pady=1)
        self.copy_btn5.configure(state=tk.DISABLED)

        self.copy_btn10 = tk.Button(bf, text="批量 x10 复制", command=lambda: self._copy_batch(10),
                                    font=(C["font_family"], 9), bg=C["btn_normal"], fg=C["btn_text"],
                                    relief=tk.FLAT, padx=6, pady=3, cursor="hand2", bd=0)
        self.copy_btn10.pack(fill=tk.X, pady=1)
        self.copy_btn10.configure(state=tk.DISABLED)

        # exitlayer
        tk.Frame(parent, bg=C["border"], height=1).pack(fill=tk.X, padx=pad, pady=4)
        er = tk.Frame(parent, bg=C["bg_panel"])
        er.pack(fill=tk.X, padx=pad, pady=2)
        tk.Label(er, text="切换层", font=(C["font_family"], 9), bg=C["bg_panel"],
                 fg=C["text_secondary"], width=5, anchor=tk.W).pack(side=tk.LEFT)
        tk.Entry(er, textvariable=self.exitlayer_var2, font=(C["font_family"], 10), width=8,
                 bg=C["bg_input"], fg=C["text_primary"],
                 insertbackground=C["accent_gold"], relief="solid").pack(side=tk.LEFT, padx=(8, 4))
        btn_exitlayer = tk.Button(er, text="切换层", command=self._generate_exitlayer,
                  font=(C["font_family"], 9), bg=C["btn_normal"], fg=C["btn_text"],
                  relief=tk.FLAT, padx=6, pady=2, cursor="hand2", bd=0)
        btn_exitlayer.pack(side=tk.LEFT)
        self.exitlayer_btn = btn_exitlayer

    # ========== 编辑模式 ==========
    def _toggle_edit_mode(self):
        self._edit_mode = not self._edit_mode
        if self._edit_mode:
            self._edit_mode_btn.config(text="\u2713 退出编辑", bg=self.C["accent_gold"],
                                       fg="#0d0d0d")
            self._edit_indicator.config(text="双击物品行编辑 | 工具栏可添加物品", fg=self.C["accent_gold"])
            self._add_item_btn.pack(side=tk.RIGHT, padx=4, before=self._edit_mode_btn)
            # 显示快捷代码列
            self.tree.column("shortcut", width=140, minwidth=80, stretch=True)
        else:
            self._edit_mode_btn.config(text="\u2699 编辑模式", bg=self.C["btn_normal"],
                                       fg=self.C["btn_text"])
            self._edit_indicator.config(text="", fg=self.C["text_dim"])
            self._add_item_btn.pack_forget()
            self._close_edit_popup()
            # 隐藏快捷代码列
            self.tree.column("shortcut", width=0, minwidth=0, stretch=False)

    def _close_edit_popup(self):
        if self._edit_popup:
            try:
                self._edit_popup.destroy()
            except Exception:
                pass
            self._edit_popup = None

    def _pick_texture(self, tex_var):
        """打开系统文件管理器选择图片，仅记录路径"""
        from tkinter import filedialog
        path = filedialog.askopenfilename(
            title="选择物品图片",
            filetypes=[("图片文件", "*.png *.jpg *.jpeg *.bmp *.gif *.webp"), ("所有文件", "*.*")]
        )
        if path:
            tex_var.set(path)

    def _open_item_edit_popup(self, item_id, cn_name, desc):
        """打开物品编辑弹窗（编辑已有物品）"""
        self._close_edit_popup()
        self._selected_texture_path = self.db.get_user_texture(item_id) or ""
        shortcut_val = self.db.get_shortcut(item_id)
        popup = tk.Toplevel(self.master)
        popup.title("编辑物品")
        popup.configure(bg="#1a1a1a")
        popup.resizable(False, False)
        popup.transient(self.master)
        popup.grab_set()

        inner = tk.Frame(popup, bg="#1a1a1a", padx=16, pady=16)
        inner.pack()

        tk.Label(inner, text="编辑物品", font=(self.C["font_family"], 12, "bold"),
                 bg="#1a1a1a", fg="#c8960c").pack(pady=(0, 12))

        # 物品ID（可修改）
        tk.Label(inner, text="物品ID (可修改)", font=(self.C["font_family"], 9),
                 bg="#1a1a1a", fg="#a89880").pack(anchor="w")
        id_var = tk.StringVar(value=item_id)
        id_entry = tk.Entry(inner, textvariable=id_var, font=(self.C["font_mono"], 10),
                            bg="#2a2a2a", fg="#e8dcc8", insertbackground="#c8960c",
                            relief=tk.FLAT, bd=0, highlightthickness=1,
                            highlightbackground="#444444", highlightcolor="#c8960c")
        id_entry.pack(fill=tk.X, ipady=4, pady=(2, 8))

        # 中文名称
        tk.Label(inner, text="中文名称", font=(self.C["font_family"], 9),
                 bg="#1a1a1a", fg="#a89880").pack(anchor="w")
        name_var = tk.StringVar(value=cn_name)
        name_entry = tk.Entry(inner, textvariable=name_var, font=(self.C["font_family"], 10),
                              bg="#2a2a2a", fg="#e8dcc8", insertbackground="#c8960c",
                              relief=tk.FLAT, bd=0, highlightthickness=1,
                              highlightbackground="#444444", highlightcolor="#c8960c")
        name_entry.pack(fill=tk.X, ipady=4, pady=(2, 8))

        # 快捷代码
        tk.Label(inner, text="快捷代码", font=(self.C["font_family"], 9),
                 bg="#1a1a1a", fg="#a89880").pack(anchor="w")
        shortcut_var = tk.StringVar(value=shortcut_val)
        shortcut_entry = tk.Entry(inner, textvariable=shortcut_var, font=(self.C["font_mono"], 10),
                                  bg="#2a2a2a", fg="#e8dcc8", insertbackground="#c8960c",
                                  relief=tk.FLAT, bd=0, highlightthickness=1,
                                  highlightbackground="#444444", highlightcolor="#c8960c")
        shortcut_entry.pack(fill=tk.X, ipady=4, pady=(2, 8))

        # 描述
        tk.Label(inner, text="描述", font=(self.C["font_family"], 9),
                 bg="#1a1a1a", fg="#a89880").pack(anchor="w")
        desc_text = tk.Text(inner, font=(self.C["font_family"], 10),
                            bg="#2a2a2a", fg="#e8dcc8", insertbackground="#c8960c",
                            relief=tk.FLAT, bd=0, highlightthickness=1,
                            highlightbackground="#444444", highlightcolor="#c8960c",
                            height=4, wrap=tk.WORD)
        desc_text.insert("1.0", desc)
        desc_text.pack(fill=tk.X, ipady=2, pady=(2, 6))

        # 图片选择（仅记录路径，不保存文件）
        tex_frame = tk.Frame(inner, bg="#1a1a1a")
        tex_frame.pack(fill=tk.X, pady=(0, 6))
        tex_var = tk.StringVar(value=self._selected_texture_path)
        tk.Button(tex_frame, text="选择图片",
                  command=lambda: self._pick_texture(tex_var),
                  font=(self.C["font_family"], 9), bg=self.C["btn_normal"],
                  fg=self.C["btn_text"], relief=tk.FLAT, padx=8, pady=3,
                  cursor="hand2", bd=0, activebackground=self.C["btn_hover"]).pack(side=tk.LEFT)
        tex_entry = tk.Entry(tex_frame, textvariable=tex_var, font=(self.C["font_family"], 8),
                             bg="#2a2a2a", fg="#888888", insertbackground="#c8960c",
                             relief=tk.FLAT, bd=0, highlightthickness=1,
                             highlightbackground="#444444", highlightcolor="#c8960c")
        tex_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(6, 0), ipady=3)
        tk.Label(inner, text="仅记录位置，不保存图片", font=(self.C["font_family"], 7),
                 bg="#1a1a1a", fg="#555555").pack(anchor="w", pady=(0, 6))

        # 状态标签
        status_var = tk.StringVar(value="")
        status_lbl = tk.Label(inner, textvariable=status_var, font=(self.C["font_family"], 8),
                              bg="#1a1a1a", fg="#c8960c")
        status_lbl.pack(anchor="w", pady=(0, 6))

        btn_row = tk.Frame(inner, bg="#1a1a1a")
        btn_row.pack(fill=tk.X)

        # 删除按钮
        tk.Button(btn_row, text="删除",
                  command=lambda: self._delete_item(item_id, popup, status_var),
                  font=(self.C["font_family"], 10), bg="#5a2020",
                  fg="#ff6666", relief=tk.FLAT, padx=12, pady=5,
                  cursor="hand2", bd=0, activebackground="#6a3030").pack(side=tk.LEFT)

        tk.Button(btn_row, text="取消",
                  command=popup.destroy,
                  font=(self.C["font_family"], 10), bg="#3a3030",
                  fg="#a08080", relief=tk.FLAT, padx=12, pady=5,
                  cursor="hand2", bd=0, activebackground="#4a3838").pack(side=tk.RIGHT, padx=(8, 0))
        tk.Button(btn_row, text="保存",
                  command=lambda: self._save_item_edit(
                      item_id, id_var.get().strip(), name_var.get().strip(),
                      desc_text.get("1.0", "end-1c").strip(), tex_var.get().strip(),
                      shortcut_var.get().strip(),
                      popup, status_var),
                  font=(self.C["font_family"], 10, "bold"), bg="#2a3820",
                  fg="#c8960c", relief=tk.FLAT, padx=12, pady=5,
                  cursor="hand2", bd=0, activebackground="#3a5030").pack(side=tk.RIGHT)

        popup.update_idletasks()
        popup.geometry("")
        self._edit_popup = popup
        name_entry.focus_set()

    def _save_item_edit(self, old_id, new_id, new_name, new_desc, tex_path, shortcut, popup, status_var):
        if not new_id:
            status_var.set("物品ID不能为空")
            return
        if not new_name:
            status_var.set("中文名称不能为空")
            return

        err = self.db.edit_item(old_id, new_id, new_name, new_desc, tex_path, shortcut)
        if err:
            status_var.set(f"保存失败: {err}")
            return
        err = self.db.save_items()
        if err:
            status_var.set(f"写入文件失败: {err}")
            return

        status_var.set("已保存")
        self._refresh_tree()
        popup.after(800, popup.destroy)

    def _delete_item(self, item_id, popup, status_var):
        err = self.db.remove_item(item_id)
        if err:
            status_var.set(f"删除失败: {err}")
            return
        err = self.db.save_items()
        if err:
            status_var.set(f"写入文件失败: {err}")
            return

        status_var.set("已删除")
        self._refresh_tree()
        popup.after(800, popup.destroy)

    def _open_add_item_popup(self):
        """打开添加物品弹窗"""
        self._close_edit_popup()
        self._selected_texture_path = ""
        popup = tk.Toplevel(self.master)
        popup.title("添加物品")
        popup.configure(bg="#1a1a1a")
        popup.resizable(False, False)
        popup.transient(self.master)
        popup.grab_set()

        inner = tk.Frame(popup, bg="#1a1a1a", padx=16, pady=16)
        inner.pack()

        tk.Label(inner, text="添加新物品", font=(self.C["font_family"], 12, "bold"),
                 bg="#1a1a1a", fg="#c8960c").pack(pady=(0, 12))

        # 物品ID
        tk.Label(inner, text="物品ID", font=(self.C["font_family"], 9),
                 bg="#1a1a1a", fg="#a89880").pack(anchor="w")
        id_var = tk.StringVar()
        id_entry = tk.Entry(inner, textvariable=id_var, font=(self.C["font_mono"], 10),
                            bg="#2a2a2a", fg="#e8dcc8", insertbackground="#c8960c",
                            relief=tk.FLAT, bd=0, highlightthickness=1,
                            highlightbackground="#444444", highlightcolor="#c8960c")
        id_entry.pack(fill=tk.X, ipady=4, pady=(2, 8))

        # 中文名称
        tk.Label(inner, text="中文名称", font=(self.C["font_family"], 9),
                 bg="#1a1a1a", fg="#a89880").pack(anchor="w")
        name_var = tk.StringVar()
        name_entry = tk.Entry(inner, textvariable=name_var, font=(self.C["font_family"], 10),
                              bg="#2a2a2a", fg="#e8dcc8", insertbackground="#c8960c",
                              relief=tk.FLAT, bd=0, highlightthickness=1,
                              highlightbackground="#444444", highlightcolor="#c8960c")
        name_entry.pack(fill=tk.X, ipady=4, pady=(2, 8))

        # 快捷代码
        tk.Label(inner, text="快捷代码", font=(self.C["font_family"], 9),
                 bg="#1a1a1a", fg="#a89880").pack(anchor="w")
        shortcut_var = tk.StringVar()
        shortcut_entry = tk.Entry(inner, textvariable=shortcut_var, font=(self.C["font_mono"], 10),
                                  bg="#2a2a2a", fg="#e8dcc8", insertbackground="#c8960c",
                                  relief=tk.FLAT, bd=0, highlightthickness=1,
                                  highlightbackground="#444444", highlightcolor="#c8960c")
        shortcut_entry.pack(fill=tk.X, ipady=4, pady=(2, 8))

        # 描述
        tk.Label(inner, text="描述", font=(self.C["font_family"], 9),
                 bg="#1a1a1a", fg="#a89880").pack(anchor="w")
        desc_text = tk.Text(inner, font=(self.C["font_family"], 10),
                            bg="#2a2a2a", fg="#e8dcc8", insertbackground="#c8960c",
                            relief=tk.FLAT, bd=0, highlightthickness=1,
                            highlightbackground="#444444", highlightcolor="#c8960c",
                            height=4, wrap=tk.WORD)
        desc_text.pack(fill=tk.X, ipady=2, pady=(2, 6))

        # 图片选择（仅记录路径，不保存文件）
        tex_frame = tk.Frame(inner, bg="#1a1a1a")
        tex_frame.pack(fill=tk.X, pady=(0, 6))
        tex_var = tk.StringVar()
        tk.Button(tex_frame, text="选择图片",
                  command=lambda: self._pick_texture(tex_var),
                  font=(self.C["font_family"], 9), bg=self.C["btn_normal"],
                  fg=self.C["btn_text"], relief=tk.FLAT, padx=8, pady=3,
                  cursor="hand2", bd=0, activebackground=self.C["btn_hover"]).pack(side=tk.LEFT)
        tex_entry = tk.Entry(tex_frame, textvariable=tex_var, font=(self.C["font_family"], 8),
                             bg="#2a2a2a", fg="#888888", insertbackground="#c8960c",
                             relief=tk.FLAT, bd=0, highlightthickness=1,
                             highlightbackground="#444444", highlightcolor="#c8960c")
        tex_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(6, 0), ipady=3)
        tk.Label(inner, text="仅记录位置，不保存图片", font=(self.C["font_family"], 7),
                 bg="#1a1a1a", fg="#555555").pack(anchor="w", pady=(0, 6))

        status_var = tk.StringVar(value="")
        status_lbl = tk.Label(inner, textvariable=status_var, font=(self.C["font_family"], 8),
                              bg="#1a1a1a", fg="#c8960c")
        status_lbl.pack(anchor="w", pady=(0, 6))

        btn_row = tk.Frame(inner, bg="#1a1a1a")
        btn_row.pack(fill=tk.X)
        tk.Button(btn_row, text="取消",
                  command=popup.destroy,
                  font=(self.C["font_family"], 10), bg="#3a3030",
                  fg="#a08080", relief=tk.FLAT, padx=12, pady=5,
                  cursor="hand2", bd=0, activebackground="#4a3838").pack(side=tk.RIGHT, padx=(8, 0))
        tk.Button(btn_row, text="添加",
                  command=lambda: self._save_item_add(
                      id_var.get().strip(), name_var.get().strip(),
                      desc_text.get("1.0", "end-1c").strip(), tex_var.get().strip(),
                      shortcut_var.get().strip(),
                      popup, status_var),
                  font=(self.C["font_family"], 10, "bold"), bg="#2a3820",
                  fg="#c8960c", relief=tk.FLAT, padx=12, pady=5,
                  cursor="hand2", bd=0, activebackground="#3a5030").pack(side=tk.RIGHT)

        popup.update_idletasks()
        popup.geometry("")
        self._edit_popup = popup
        id_entry.focus_set()

    def _save_item_add(self, item_id, cn_name, desc, tex_path, shortcut, popup, status_var):
        if not item_id:
            status_var.set("物品ID不能为空")
            return
        if not cn_name:
            status_var.set("中文名称不能为空")
            return

        err = self.db.add_item(item_id, cn_name, desc, tex_path, shortcut)
        if err:
            status_var.set(f"添加失败: {err}")
            return
        err = self.db.save_items()
        if err:
            status_var.set(f"写入文件失败: {err}")
            return

        status_var.set("已添加")
        self._refresh_tree()
        popup.after(800, popup.destroy)

    def _refresh_tree(self):
        """刷新分类列表和物品列表"""
        self._items_loaded = False
        self.cat_listbox.delete(0, tk.END)
        self.tree.delete(*self.tree.get_children())
        self.on_show()

    # ========== 交互逻辑 ==========
    def _on_category_select(self, event):
        sel = self.cat_listbox.curselection()
        if not sel:
            return
        cat_line = self.cat_listbox.get(sel[0])
        cat = cat_line.split(" (", 1)[0].strip()
        self._populate_tree(self.db.get_category_items(cat))

    def _populate_tree(self, item_list):
        self.tree.delete(*self.tree.get_children())
        for iid, cn in item_list:
            shortcut = self.db.get_shortcut(iid)
            self.tree.insert("", tk.END, values=(cn, iid, shortcut, self.db.descs.get(iid, "")))
        if self.result_label:
            self.result_label.configure(text=f"共 {len(item_list)} 件")

    def _do_search(self):
        q = self.search_var.get().strip()
        if not q:
            sel = self.cat_listbox.curselection()
            if sel:
                self._on_category_select(None)
            else:
                all_items = sorted(self.db.items.items(), key=lambda x: x[1])
                self._populate_tree(all_items)
            return
        results = self.db.search(q)
        self._populate_tree(results)

    def _clear_search(self):
        self.search_var.set("")

    def _on_item_select(self, event):
        if self._edit_mode:
            return
        s = self.tree.selection()
        if not s:
            return
        v = self.tree.item(s[0], "values")
        self._show_preview(v[1], v[0], v[3] if len(v) > 3 else "")

    def _on_item_double_click(self, event):
        s = self.tree.selection()
        if not s:
            return
        v = self.tree.item(s[0], "values")
        item_id = v[1]
        cn_name = v[0]
        desc = v[3] if len(v) > 3 else ""

        if self._edit_mode:
            self._open_item_edit_popup(item_id, cn_name, desc)
        else:
            self._current_item_id_for_spawn = item_id
            self._show_preview(item_id, cn_name, desc)
            self._update_command()

    def _show_preview(self, item_id, cn_name, desc):
        self._current_item_id_for_spawn = item_id
        self._preview_photo = None
        self._user_texture_photo = None
        preview_shown = False

        # 优先检查用户自定义图片（绝对路径）
        user_tex = self.db.get_user_texture(item_id)
        if user_tex:
            try:
                if os.path.exists(user_tex):
                    img = Image.open(user_tex)
                    img.thumbnail((256, 256), Image.LANCZOS)
                    if img.mode == "RGBA":
                        bg_img = Image.new("RGBA", img.size, (20, 20, 20, 255))
                        bg_img.paste(img, (0, 0), img)
                        img = bg_img
                    self._user_texture_photo = ImageTk.PhotoImage(img)
                    self.preview_label.configure(image=self._user_texture_photo, text="",
                                                 bg=self.C["item_preview_bg"])
                    preview_shown = True
                else:
                    # 文件不存在，显示灰色占位
                    self.preview_label.configure(image="", text="◈\n无图片",
                                                 font=(self.C["font_family"], 10),
                                                 bg=self.C["item_preview_bg"],
                                                 fg="#555555")
                    preview_shown = True
            except Exception:
                # 图片加载失败，静默显示占位
                self.preview_label.configure(image="", text="◈\n图片无效",
                                             font=(self.C["font_family"], 10),
                                             bg=self.C["item_preview_bg"],
                                             fg="#884444")
                preview_shown = True

        # 如果自定义图片无效/不存在，尝试纹理映射
        if not preview_shown:
            try:
                tp = self.db.get_texture_path(item_id)
                if tp and os.path.exists(tp):
                    img = Image.open(tp)
                    scale = min(150 / max(img.size), 5.0)
                    if scale < 1:
                        scale = 1
                    nw, nh = int(img.size[0] * scale), int(img.size[1] * scale)
                    img = img.resize((nw, nh), Image.NEAREST)
                    if img.mode == "RGBA":
                        bg_img = Image.new("RGBA", img.size, (20, 20, 20, 255))
                        bg_img.paste(img, (0, 0), img)
                        img = bg_img
                    self._preview_photo = ImageTk.PhotoImage(img)
                    self.preview_label.configure(image=self._preview_photo, text="",
                                                 bg=self.C["item_preview_bg"])
                    preview_shown = True
            except Exception:
                pass

        if not preview_shown:
            self._set_no_preview()

        self.info_label.configure(text=f"名称：{cn_name}\nID：{item_id}\n\n{desc}")
        self._update_command()

    def _set_no_preview(self):
        self.preview_label.configure(image="", text="◈\n无预览图",
                                     font=(self.C["font_family"], 12),
                                     bg=self.C["item_preview_bg"], fg=self.C["text_dim"])

    def _update_command(self):
        if not self._current_item_id_for_spawn:
            return
        pos = self.pos_var2.get().strip() or "player"
        cond = self.cond_var2.get().strip() or "1.0"
        amt = self.amt_var2.get().strip() or "1"
        self.cmd_var.set(self.cb.build_spawn(self._current_item_id_for_spawn, pos, cond, amt))
        self.copy_btn.configure(state=tk.NORMAL)
        self.copy_btn5.configure(state=tk.NORMAL)

    def _copy_command(self):
        c = self.cmd_var.get()
        if c:
            self._do_copy(c)
            self.copy_btn.configure(text="已复制")
            self.after(1500, lambda: self.copy_btn.configure(text="复制命令"))

    def _copy_batch(self, m):
        if not self._current_item_id_for_spawn:
            return
        pos = self.pos_var2.get().strip() or "player"
        cond = self.cond_var2.get().strip() or "1.0"
        amt = int(self.amt_var2.get().strip() or "1") * m
        c = self.cb.build_spawn(self._current_item_id_for_spawn, pos, cond, str(amt))
        self._do_copy(c)
        btn = self.copy_btn5 if m == 5 else self.copy_btn10
        btn.configure(text="已复制")
        self.after(1500, lambda b=btn, m=m: b.configure(text=f"批量 x{m} 复制"))

    def _generate_exitlayer(self):
        idx = self.exitlayer_var2.get().strip()
        if not idx:
            return
        cmd = self.cb.build_exitlayer(idx)
        self._do_copy(cmd)
        if self.exitlayer_btn:
            try:
                self.exitlayer_btn.configure(text="已复制")
                self.after(1500, lambda: self.exitlayer_btn.configure(text="切换层"))
            except Exception:
                pass

    def _do_copy(self, text):
        if self.on_copy:
            self.on_copy(text)
        else:
            try:
                self.master.clipboard_clear()
                self.master.clipboard_append(text)
            except Exception:
                pass
