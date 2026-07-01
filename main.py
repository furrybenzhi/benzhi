#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Casualties Unknown - 中文物品搜索
实验体玩偶版 - 模块化框架 v8

入口文件：加载配置、初始化模块、启动主窗口
"""
import os
import sys
import tkinter as tk

# 将项目根目录加入 path，确保模块导入正常
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ui.main_window import MainWindow
from ui import ColoredNumberButton


def resource_path(relative_path):
    """获取资源文件的绝对路径（兼容 PyInstaller 打包）"""
    if getattr(sys, 'frozen', False):
        return os.path.join(sys._MEIPASS, "resources", relative_path)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "resources", relative_path)


def main():
    # 全局替换 tk.Button 为 ColoredNumberButton（数字黄色显示）
    tk.Button = ColoredNumberButton

    root = tk.Tk()
    game_data_dir = resource_path("")
    app = MainWindow(root, game_data_dir)
    root.mainloop()


if __name__ == "__main__":
    main()
