# -*- coding: utf-8 -*-
"""物品数据库：加载、分类、搜索、编辑"""
import json
import os
import sys
from typing import Dict, List, Tuple, Optional


class ItemDB:
    """管理物品数据（ID→中文名、描述、纹理、分类）"""

    def __init__(self, game_data_dir: str, categories_config: dict, texture_map_path: Optional[str] = None):
        self._game_data_dir = game_data_dir
        self._categories_config = categories_config
        self._texture_map_path = texture_map_path

        # 内置只读资源中的 lang 文件路径（MEIPASS 或开发环境）
        self._lang_resource_path = os.path.join(
            self._game_data_dir, "CasualtiesUnknown_Data", "Lang", "zh-CN.json"
        )
        # 用户可写 lang 文件路径（frozen 时 exe 旁边，否则同资源路径）
        if getattr(sys, 'frozen', False):
            user_base = os.path.dirname(sys.executable)
            self._lang_writable_path = os.path.join(
                user_base, "resources", "CasualtiesUnknown_Data", "Lang", "zh-CN.json"
            )
        else:
            self._lang_writable_path = self._lang_resource_path

        # 实际使用的 lang 路径：优先可写副本
        self._lang_path = self._lang_writable_path

        self.items: Dict[str, str] = {}     # item_id → cn_name
        self.descs: Dict[str, str] = {}     # item_id → description
        self.texture_map: Dict[str, str] = {}
        self.user_textures: Dict[str, str] = {}  # item_id → 用户自定义图片绝对路径
        self.shortcuts: Dict[str, str] = {}      # item_id → 快捷代码
        self.categories: Dict[str, List[Tuple[str, str]]] = {}
        self._raw_data: dict = {}           # 原始 JSON 数据

        self._load_items()
        self._load_texture_map()
        self._classify()

    # --- 加载 ---
    def _read_json_file(self, path: str) -> dict:
        """安全读取 JSON 文件，兼容 PyInstaller MEIPASS 只读环境。二进制读+重试。"""
        if not os.path.isfile(path):
            return {}
        for attempt in range(3):
            try:
                with open(path, "rb") as f:
                    return json.loads(f.read().decode("utf-8"))
            except (PermissionError, OSError):
                if attempt < 2:
                    import time as _time
                    _time.sleep(0.05)
                continue
            except json.JSONDecodeError:
                return {}
        return {}

    def _load_items(self):
        # frozen 环境下：若可写副本不存在，从内置资源复制一份
        if getattr(sys, 'frozen', False) and not os.path.exists(self._lang_writable_path):
            if os.path.exists(self._lang_resource_path):
                try:
                    os.makedirs(os.path.dirname(self._lang_writable_path), exist_ok=True)
                    import shutil
                    # 二进制复制，避免编码问题
                    with open(self._lang_resource_path, "rb") as src:
                        with open(self._lang_writable_path, "wb") as dst:
                            dst.write(src.read())
                except Exception:
                    # 复制失败，退回只读资源路径
                    self._lang_path = self._lang_resource_path

        self._raw_data = self._read_json_file(self._lang_path)
        if not self._raw_data:
            # 如果可写文件为空，尝试从只读资源加载
            if self._lang_path != self._lang_resource_path and os.path.exists(self._lang_resource_path):
                self._raw_data = self._read_json_file(self._lang_resource_path)
                if self._raw_data:
                    self._lang_path = self._lang_resource_path
        if not self._raw_data:
            return
        for k, v in self._raw_data.get("main", {}).items():
            if k.endswith("dsc"):
                self.descs[k[:-3]] = v
            elif k.endswith("tex"):
                self.user_textures[k[:-3]] = v
            elif k.endswith("cmd"):
                self.shortcuts[k[:-3]] = v
            else:
                self.items[k] = v

    def _load_texture_map(self):
        if self._texture_map_path:
            self.texture_map = self._read_json_file(self._texture_map_path)

    def get_texture_path(self, item_id: str) -> Optional[str]:
        tex = self.texture_map.get(item_id, "")
        if not tex:
            return None
        p = os.path.join(self._game_data_dir, "item_textures", tex)
        return p if os.path.exists(p) else None

    def get_user_texture(self, item_id: str) -> Optional[str]:
        """获取用户自定义图片的绝对路径"""
        return self.user_textures.get(item_id, None)

    def get_shortcut(self, item_id: str) -> str:
        """获取物品的快捷代码"""
        return self.shortcuts.get(item_id, "")

    # --- 分类 ---
    def _classify(self):
        rules = self._categories_config.get("rules", [])
        default_cat = self._categories_config.get("default_category", "其他杂项")

        self.categories.clear()
        for iid, cn in self.items.items():
            cat = default_cat
            for rule in rules:
                cat_name = rule.get("category", "")
                for kw in rule.get("keywords", []):
                    if kw.endswith("$"):
                        if cn.endswith(kw[:-1]):
                            cat = cat_name
                            break
                    elif kw in cn:
                        cat = cat_name
                        break
                if cat != default_cat:
                    break
            self.categories.setdefault(cat, []).append((iid, cn))

        for lst in self.categories.values():
            lst.sort(key=lambda x: x[1])

    def get_sorted_categories(self) -> List[str]:
        return sorted(self.categories.keys())

    def get_category_items(self, cat_name: str) -> List[Tuple[str, str]]:
        return self.categories.get(cat_name, [])

    # --- 搜索 ---
    def search(self, query: str) -> List[Tuple[str, str]]:
        q = query.strip().lower()
        if not q:
            return sorted(self.items.items(), key=lambda x: x[1])
        results = [
            (iid, cn) for iid, cn in self.items.items()
            if q in cn.lower() or q in iid.lower() or q in self.descs.get(iid, "").lower()
        ]
        results.sort(key=lambda x: x[1])
        return results

    @property
    def count(self) -> int:
        return len(self.items)

    # --- 编辑 ---
    def edit_item(self, old_id: str, new_id: str, cn_name: str, desc: str, tex_path: str = "", shortcut: str = "") -> str:
        """编辑物品。old_id 为原物品ID，new_id 为新的物品ID，tex_path 为用户自定义图片路径。
        shortcut 为快捷代码。
        返回错误信息（空字符串表示成功）。"""
        if not new_id or not new_id.strip():
            return "物品ID不能为空"
        if not cn_name or not cn_name.strip():
            return "中文名称不能为空"
        new_id = new_id.strip()
        cn_name = cn_name.strip()
        desc = desc.strip()
        tex_path = tex_path.strip()
        shortcut = shortcut.strip()

        # 如果 ID 变了且新 ID 已存在
        if new_id != old_id and new_id in self.items:
            return f"物品ID '{new_id}' 已存在"

        main = self._raw_data.get("main", {})

        # 删除旧条目（包括 tex、cmd 键）
        for suffix in ("", "dsc", "tex", "cmd"):
            key = old_id + suffix
            if key in main:
                del main[key]

        # 写入新条目
        main[new_id] = cn_name
        main[new_id + "dsc"] = desc
        if tex_path:
            main[new_id + "tex"] = tex_path
        if shortcut:
            main[new_id + "cmd"] = shortcut
        self._raw_data["main"] = main

        # 重新加载内存数据
        self._reload_from_raw()
        self._classify()
        return ""

    def add_item(self, item_id: str, cn_name: str, desc: str, tex_path: str = "", shortcut: str = "") -> str:
        """添加新物品。返回错误信息（空字符串表示成功）。"""
        if not item_id or not item_id.strip():
            return "物品ID不能为空"
        if not cn_name or not cn_name.strip():
            return "中文名称不能为空"
        item_id = item_id.strip()
        cn_name = cn_name.strip()
        desc = desc.strip()
        tex_path = tex_path.strip()
        shortcut = shortcut.strip()

        if item_id in self.items:
            return f"物品ID '{item_id}' 已存在"

        main = self._raw_data.get("main", {})
        main[item_id] = cn_name
        main[item_id + "dsc"] = desc
        if tex_path:
            main[item_id + "tex"] = tex_path
        if shortcut:
            main[item_id + "cmd"] = shortcut
        self._raw_data["main"] = main

        self._reload_from_raw()
        self._classify()
        return ""

    def remove_item(self, item_id: str) -> str:
        """删除物品。返回错误信息（空字符串表示成功）。"""
        if item_id not in self.items:
            return f"物品ID '{item_id}' 不存在"

        main = self._raw_data.get("main", {})
        for suffix in ("", "dsc", "tex", "cmd"):
            key = item_id + suffix
            if key in main:
                del main[key]
        self._raw_data["main"] = main

        self._reload_from_raw()
        self._classify()
        return ""

    def save_items(self) -> str:
        """将物品数据写回 zh-CN.json。使用原子写入避免数据丢失。返回错误信息（空字符串表示成功）。"""
        try:
            import tempfile
            dir_path = os.path.dirname(self._lang_path)
            os.makedirs(dir_path, exist_ok=True)
            # 先写临时文件，再原子替换
            fd, tmp_path = tempfile.mkstemp(suffix=".json", dir=dir_path)
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    json.dump(self._raw_data, f, ensure_ascii=False, indent=4)
                os.replace(tmp_path, self._lang_path)
            except Exception:
                if os.path.exists(tmp_path):
                    os.unlink(tmp_path)
                raise
            return ""
        except Exception as e:
            return str(e)

    def _reload_from_raw(self):
        """从 _raw_data 重新加载内存中的 items / descs / user_textures / shortcuts"""
        self.items.clear()
        self.descs.clear()
        self.user_textures.clear()
        self.shortcuts.clear()
        for k, v in self._raw_data.get("main", {}).items():
            if k.endswith("dsc"):
                self.descs[k[:-3]] = v
            elif k.endswith("tex"):
                self.user_textures[k[:-3]] = v
            elif k.endswith("cmd"):
                self.shortcuts[k[:-3]] = v
            else:
                self.items[k] = v
