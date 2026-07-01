# -*- coding: utf-8 -*-
"""UI 组件包：ColoredNumberButton、DarkDropdown 及共享工具"""
import tkinter as tk
import re


class DarkDropdown(tk.Frame):
    """自定义深色下拉组件 — 深色背景+金色文字"""

    def __init__(self, master, textvariable=None, values=None, width=12,
                 font=None, bg_entry=None, fg_entry=None,
                 bg_listbox=None, fg_listbox=None,
                 select_bg=None, select_fg=None, **kw):
        super().__init__(master, bg=master.cget("bg") if master else "#1e1e1e", **kw)

        self._var = textvariable or tk.StringVar()
        self._values = list(values) if values else []
        self._popup = None
        self._outside_bind_id = None

        self.entry = tk.Entry(self, textvariable=self._var,
                              font=font, width=width,
                              bg=bg_entry, fg=fg_entry,
                              readonlybackground=bg_entry,
                              relief="solid", bd=1, state="readonly",
                              highlightthickness=0, highlightbackground="#555555")
        self.entry.pack(fill=tk.X)
        self.entry.bind("<Button-1>", self._toggle_dropdown)

        self._bg_listbox = bg_listbox
        self._fg_listbox = fg_listbox
        self._select_bg = select_bg
        self._select_fg = select_fg
        self._font = font

        if self._values and not self._var.get():
            self._var.set(str(self._values[0]))

    def _toggle_dropdown(self, event=None):
        if self._popup and self._popup.winfo_exists():
            self._close_popup()
            return "break"
        self._show_dropdown()
        return "break"

    def _show_dropdown(self):
        self._popup = tk.Toplevel(self)
        self._popup.wm_overrideredirect(True)
        self._popup.configure(bg=self._bg_listbox)

        x = self.winfo_rootx()
        y = self.winfo_rooty() + self.winfo_height()
        w = self.winfo_width()

        lb = tk.Listbox(self._popup, font=self._font,
                        bg=self._bg_listbox, fg=self._fg_listbox,
                        selectbackground=self._select_bg,
                        selectforeground=self._select_fg,
                        highlightthickness=0, borderwidth=1,
                        relief="solid", activestyle="none")
        for v in self._values:
            lb.insert(tk.END, str(v))

        cur = self._var.get()
        for i, v in enumerate(self._values):
            if str(v) == cur:
                lb.selection_set(i)
                lb.see(i)
                break

        lb.pack(fill=tk.BOTH, expand=True)
        h = min(len(self._values) * 22 + 4, 200)
        self._popup.geometry(f"{w}x{h}+{x}+{y}")

        lb.bind("<ButtonRelease-1>", self._on_listbox_click)
        self._popup.bind("<Escape>", lambda e: self._close_popup())
        lb.focus_set()
        self.after(120, self._bind_outside_click)

    def _bind_outside_click(self):
        if self._popup and self._popup.winfo_exists():
            top = self.winfo_toplevel()
            self._outside_bind_id = top.bind("<Button-1>", self._on_outside_click, add="+")

    def _on_listbox_click(self, event):
        lb = event.widget
        idx = lb.nearest(event.y)
        if idx >= 0:
            lb.selection_clear(0, tk.END)
            lb.selection_set(idx)
            self._var.set(lb.get(idx))
        self._close_popup()

    def _on_outside_click(self, event):
        if self._popup and self._popup.winfo_exists():
            widget = event.widget
            try:
                wpath = str(widget)
                ppath = str(self._popup)
                if wpath != ppath and not wpath.startswith(ppath + "."):
                    self._close_popup()
            except Exception:
                self._close_popup()

    def _close_popup(self):
        if self._popup and self._popup.winfo_exists():
            if self._outside_bind_id:
                try:
                    self.winfo_toplevel().unbind("<Button-1>", self._outside_bind_id)
                except Exception:
                    pass
                self._outside_bind_id = None
            self._popup.destroy()
            self._popup = None


class ColoredNumberButton(tk.Frame):
    """多色文字按钮：数字黄色，文字白色。替代 tk.Button 用于含数字的按钮文本。"""

    def __init__(self, master=None, **kwargs):
        text = kwargs.pop('text', '')
        command = kwargs.pop('command', None)
        font = kwargs.pop('font', None)
        fg = kwargs.pop('fg', kwargs.pop('foreground', 'white'))
        bg = kwargs.pop('bg', kwargs.pop('background', '#2a2015'))
        cursor = kwargs.pop('cursor', 'hand2')
        relief = kwargs.pop('relief', tk.FLAT)
        bd = kwargs.pop('bd', kwargs.pop('borderwidth', 1))
        padx = kwargs.pop('padx', 0)
        pady = kwargs.pop('pady', 0)
        state = kwargs.pop('state', tk.NORMAL)
        self._state = state
        self._command = command
        self._fg_normal = fg
        self._font = font
        self._bg = bg

        super().__init__(master, bg=bg, cursor=cursor,
                         relief=relief, bd=bd, highlightthickness=0)

        actual_fg = fg if state != tk.DISABLED else '#555555'

        if not isinstance(text, str) or not re.search(r'\d', text):
            lbl = tk.Label(self, text=text, font=font, fg=actual_fg, bg=bg,
                           padx=padx, pady=pady, bd=0, highlightthickness=0)
            lbl.pack(side=tk.LEFT)
            lbl.bind('<Button-1>', lambda e: self._on_click())
            self.bind('<Button-1>', lambda e: self._on_click())
        else:
            parts = list(re.finditer(r'[+-]?\d+|[^+\-\d]+', text))
            for m in parts:
                part = m.group()
                part_fg = '#FFFF00' if re.match(r'[+-]?\d+$', part) else actual_fg
                lbl = tk.Label(self, text=part, font=font, fg=part_fg, bg=bg,
                               padx=0, pady=pady, bd=0, highlightthickness=0, relief=tk.FLAT)
                lbl.pack(side=tk.LEFT)
                lbl.bind('<Button-1>', lambda e: self._on_click())
            self.bind('<Button-1>', lambda e: self._on_click())

        for key, val in kwargs.items():
            try:
                self.configure(**{key: val})
            except tk.TclError:
                pass

    def _on_click(self):
        if self._state != tk.DISABLED and callable(self._command):
            self._command()

    def _update_text(self, text):
        """重建内部子 Label，保持数字黄色。"""
        for child in list(self.winfo_children()):
            child.destroy()
        if not isinstance(text, str) or not re.search(r'\d', text):
            lbl = tk.Label(self, text=text, font=self._font, fg=self._fg_normal, bg=self._bg,
                           padx=0, pady=0, bd=0, highlightthickness=0)
            lbl.pack(side=tk.LEFT)
            lbl.bind('<Button-1>', lambda e: self._on_click())
        else:
            parts = list(re.finditer(r'[+-]?\d+|[^+\-\d]+', text))
            for m in parts:
                part = m.group()
                part_fg = '#FFFF00' if re.match(r'[+-]?\d+$', part) else self._fg_normal
                lbl = tk.Label(self, text=part, font=self._font, fg=part_fg, bg=self._bg,
                               padx=0, pady=0, bd=0, highlightthickness=0, relief=tk.FLAT)
                lbl.pack(side=tk.LEFT)
                lbl.bind('<Button-1>', lambda e: self._on_click())
        self.bind('<Button-1>', lambda e: self._on_click())

    def cget(self, key):
        if key in ('state',):
            return self._state
        if key in ('text',):
            return ''.join(child.cget('text') for child in self.winfo_children() if isinstance(child, tk.Label))
        if key in ('command',):
            return self._command
        if key in ('font',):
            for child in self.winfo_children():
                if isinstance(child, tk.Label):
                    return child.cget('font')
        if key in ('fg', 'foreground',):
            for child in self.winfo_children():
                if isinstance(child, tk.Label):
                    return child.cget('fg')
        if key in ('bg', 'background',):
            return super().cget('bg')
        return super().cget(key)

    def configure(self, **kwargs):
        if 'state' in kwargs:
            self._state = kwargs.pop('state')
            new_fg = '#555555' if self._state == tk.DISABLED else self._fg_normal
            for child in self.winfo_children():
                if isinstance(child, tk.Label):
                    child.configure(fg=new_fg)
        if 'fg' in kwargs:
            fg_val = kwargs.pop('fg')
            self._fg_normal = fg_val
            if self._state != tk.DISABLED:
                for child in self.winfo_children():
                    if isinstance(child, tk.Label):
                        current = child.cget('text')
                        if re.match(r'[+-]?\d+$', current):
                            pass  # keep number yellow
                        else:
                            child.configure(fg=fg_val)
        if 'foreground' in kwargs:
            fg_val = kwargs.pop('foreground')
            self._fg_normal = fg_val
            if self._state != tk.DISABLED:
                for child in self.winfo_children():
                    if isinstance(child, tk.Label):
                        current = child.cget('text')
                        if re.match(r'[+-]?\d+$', current):
                            pass
                        else:
                            child.configure(fg=fg_val)
        text = kwargs.pop('text', None)
        if text is not None:
            self._update_text(str(text))
        for key in ('command', 'font', 'padx', 'pady', 'cursor', 'relief', 'bd', 'borderwidth'):
            kwargs.pop(key, None)
        super().configure(**kwargs)

    config = configure

    def pack(self, *args, **kwargs):
        super().pack(*args, **kwargs)

    def pack_forget(self):
        super().pack_forget()

    def pack_info(self):
        return super().pack_info()

    def bind(self, *args, **kwargs):
        super().bind(*args, **kwargs)

    def __setitem__(self, key, value):
        self.configure(**{key: value})

    def __getitem__(self, key):
        return self.cget(key)
