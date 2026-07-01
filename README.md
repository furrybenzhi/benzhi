---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 5e30b652e4b131c9536dcee7c37706e0_6be9272d73d611f1b2f55254006c9bbf
    ReservedCode1: vcCbFRgOEVAt5/pAJZZIvziBhPyN4TJGesbjVKzRR1bOyzzAo6Wmacl8miaBI+n1P6wdNqs4JJX0WNDuUYqtqB5wsJ7VzeeQ/7r4LKz1A4Yku/YGdxjoqw9SVo/vUvuD3HknLTsQWiWrhwo3r8A2a0WQ13a8876DNDqCp9aOPWhI9XF8c+0E+E8IOHE=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 5e30b652e4b131c9536dcee7c37706e0_6be9272d73d611f1b2f55254006c9bbf
    ReservedCode2: vcCbFRgOEVAt5/pAJZZIvziBhPyN4TJGesbjVKzRR1bOyzzAo6Wmacl8miaBI+n1P6wdNqs4JJX0WNDuUYqtqB5wsJ7VzeeQ/7r4LKz1A4Yku/YGdxjoqw9SVo/vUvuD3HknLTsQWiWrhwo3r8A2a0WQ13a8876DNDqCp9aOPWhI9XF8c+0E+E8IOHE=
---

# Casualties Unknown - 中文物品搜索（实验体玩偶版）

## 功能概述 / Overview

中文物品搜索工具，为 Casualties Unknown 游戏中 EXPERIMENT-PLUSH（实验体玩偶）提供完整的控制命令生成与物品管理功能。

A Chinese-language item search and command generation tool for the EXPERIMENT-PLUSH entity in Casualties Unknown.

### 核心功能 / Core Features

- **医疗面板**：身体部位图交互、修复/破坏命令生成、状态设定（情绪/饥饿/口渴/疼痛/体温）、settime/setweather 全局指令
- **物品搜索**：中文关键词搜索、分类浏览、物品预览、spawn 命令生成（支持批量 x5/x10）、exitlayer 切换层
- **配置管理**：JSON 配置外置、口令码导入/导出、一键恢复默认
- **深色主题**：统一深色配色方案

## 使用方法 / Usage

```bash
python main.py
```

打包为 exe 后直接运行 `EXP玩偶_中文物品搜索.exe`。

## 配置更新指南 / Configuration Guide

所有配置位于 `config/` 目录下，为 JSON 格式：

| 文件 | 说明 |
|------|------|
| `commands.json` | 命令格式模板（heal/kill/spawn/settime/setweather 等） |
| `body_parts.json` | 身体部位 ID/中文名/轮廓坐标 |
| `categories.json` | 物品分类规则（关键词列表） |
| `ui_colors.json` | 深色主题色板 |
| `state_fields.json` | 身体状态字段映射（含预设值） |

## 口令码系统 / Passcode System

### 导出配置
在「配置管理」面板点击「导出当前配置为口令码」，所有 JSON 配置文件会被 gzip 压缩 + Base64 URL-safe 编码，自动复制到剪贴板。

### 导入配置
将口令码粘贴到输入框，点击「应用」即可覆盖更新所有配置。

### 口令码格式
```
CUCFGv1:<Base64 URL-safe encoded gzip data>
```

## 目录结构 / Project Structure

```
EXP玩偶_中文物品搜索_v8/
├── main.py                  # 启动入口
├── build.bat                # PyInstaller 打包脚本
├── README.md                # 本文件
├── config/
│   ├── commands.json        # 命令格式配置
│   ├── body_parts.json      # 身体部位配置
│   ├── categories.json      # 物品分类配置
│   ├── ui_colors.json       # 色板配置
│   └── state_fields.json    # 状态字段配置
├── core/
│   ├── __init__.py
│   ├── config_manager.py    # 配置管理/口令码编解码
│   ├── command_builder.py   # 命令字符串拼接
│   └── item_db.py           # 物品数据管理
├── ui/
│   ├── __init__.py          # ColoredNumberButton
│   ├── main_window.py       # 主窗口/切换栏/动画
│   ├── medical_panel.py     # 医疗面板
│   ├── search_panel.py      # 物品搜索面板
│   └── config_panel.py      # 配置管理面板
└── resources/
    ├── CasualtiesUnknown_Data/
    ├── item_textures/
    ├── _v4_data/
    └── texture_map.json
```

## 构建 / Build

```bash
build.bat
```

输出到 `dist/EXP玩偶_中文物品搜索/`，使用 PyInstaller onedir 模式。

### 依赖

- Python 3.8+
- tkinter
- Pillow (PIL)
- PyInstaller（仅打包需要）

## License

Casualties Unknown 原作品版权归原作者所有。本工具为第三方辅助工具。
*（内容由AI生成，仅供参考）*
