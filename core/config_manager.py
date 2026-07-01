# -*- coding: utf-8 -*-
"""配置管理器：JSON 读写、口令码编码解码、导入导出

路径策略（兼容 PyInstaller 打包）：
- 只读内置资源：MEIPASS 下的 config/（打包时分发，exe 运行时不可写）
- 用户可写数据：exe 所在目录（或开发期项目根）下的 config/
- 读取：优先用户目录 → 回退内置资源
- 写入：始终写入用户目录，保证 exe 运行时不崩
"""
import json
import os
import sys
import base64
import gzip
import hashlib
from typing import Dict, Any, Optional


# ── 路径计算 ──────────────────────────────────────────────

def _get_project_root() -> str:
    """获取项目根目录（只读内置资源源）"""
    if getattr(sys, 'frozen', False):
        return sys._MEIPASS
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _get_user_data_dir() -> str:
    """获取用户可写数据目录
    exe 模式下写入 %APPDATA%/EXP玩偶，避免在桌面生成 config 文件夹
    """
    if getattr(sys, 'frozen', False):
        appdata = os.environ.get("APPDATA", os.path.expanduser("~"))
        return os.path.join(appdata, "EXP玩偶")
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# 只读内置资源目录（MEIPASS 或开发环境项目根）
RESOURCE_CONFIG_DIR = os.path.join(_get_project_root(), "config")
# 用户可写配置目录
USER_CONFIG_DIR = os.path.join(_get_user_data_dir(), "config")


def _readable_path(name: str) -> str:
    """优先返回用户目录下的配置路径；若不存在则回退到内置资源"""
    user_path = os.path.join(USER_CONFIG_DIR, name)
    if os.path.exists(user_path):
        return user_path
    return os.path.join(RESOURCE_CONFIG_DIR, name)


def _writable_path(name: str) -> str:
    """返回用户可写目录下的配置路径"""
    return os.path.join(USER_CONFIG_DIR, name)


BUILTIN_CONFIGS = ["commands.json", "body_parts.json", "categories.json", "ui_colors.json", "state_fields.json"]


# ── 核心读写 ──────────────────────────────────────────────

def load_config(name: str) -> dict:
    """加载指定 JSON 配置文件（优先用户目录，回退内置资源）"""
    path = _readable_path(name)
    return _read_json_file(path)


def _read_json_file(path: str) -> dict:
    """安全读取 JSON 文件，兼容 PyInstaller MEIPASS 只读目录"""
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


def save_config(name: str, data: dict) -> None:
    """保存配置文件到用户可写目录"""
    os.makedirs(USER_CONFIG_DIR, exist_ok=True)
    path = _writable_path(name)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_all_configs() -> Dict[str, dict]:
    """加载所有配置文件"""
    result = {}
    for name in BUILTIN_CONFIGS:
        result[name] = load_config(name)
    return result


def get_config_status() -> Dict[str, Dict[str, Any]]:
    """获取所有配置文件的状态摘要（优先检查用户目录）"""
    status = {}
    for name in BUILTIN_CONFIGS:
        path = _readable_path(name)
        if os.path.exists(path):
            mtime = os.path.getmtime(path)
            size = os.path.getsize(path)
            with open(path, "rb") as f:
                md5 = hashlib.md5(f.read()).hexdigest()[:8]
            status[name] = {"exists": True, "md5": md5, "size": size, "mtime": mtime}
        else:
            status[name] = {"exists": False}
    return status


# ── 口令码导入/导出 ────────────────────────────────────────

def export_passcode() -> str:
    """将所有配置导出为口令码（gzip + Base64 URL-safe）"""
    payload = {"configs": {}}
    for name in BUILTIN_CONFIGS:
        payload["configs"][name] = load_config(name)
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    compressed = gzip.compress(raw, compresslevel=9)
    encoded = base64.urlsafe_b64encode(compressed).decode("ascii").rstrip("=")
    return f"CUCFGv1:{encoded}"


def import_passcode(passcode: str) -> Dict[str, dict]:
    """从口令码解码并返回配置字典，不直接写入磁盘。
    返回 {config_name: config_data} 或抛出 ValueError。
    """
    if not passcode.startswith("CUCFGv1:"):
        raise ValueError("不支持的口令码格式")
    encoded = passcode[len("CUCFGv1:"):]
    # 补齐 base64 padding
    padding = 4 - len(encoded) % 4
    if padding != 4:
        encoded += "=" * padding
    try:
        compressed = base64.urlsafe_b64decode(encoded)
        raw = gzip.decompress(compressed)
        payload = json.loads(raw)
    except Exception as e:
        raise ValueError(f"口令码解码失败: {e}")
    configs = payload.get("configs", {})
    if not configs:
        raise ValueError("口令码中未包含有效配置")
    return configs


def apply_passcode(passcode: str) -> list:
    """导入并写入配置文件（写入用户可写目录）。返回已更新的配置文件名列表。"""
    configs = import_passcode(passcode)
    updated = []
    for name in BUILTIN_CONFIGS:
        if name in configs:
            save_config(name, configs[name])
            updated.append(name)
    return updated


# ── 用户默认设置备份/恢复 ──────────────────────────────────

def save_defaults() -> str:
    """将当前所有配置文件复制到用户可写目录的 config/defaults/ 作为用户默认设置备份。
    返回状态消息。
    """
    import shutil
    defaults_dir = os.path.join(USER_CONFIG_DIR, "defaults")
    os.makedirs(defaults_dir, exist_ok=True)
    saved = []
    for name in BUILTIN_CONFIGS:
        path = _readable_path(name)
        if os.path.exists(path):
            shutil.copy2(path, os.path.join(defaults_dir, name))
            saved.append(name)
    if saved:
        return f"默认设置已保存 ({len(saved)} 个文件)"
    return "没有可保存的配置文件"


def restore_user_defaults() -> str:
    """从用户可写目录的 config/defaults/ 恢复用户保存的默认设置，覆盖当前配置文件。
    如果没有 defaults 备份则不执行任何操作。
    返回状态消息和已恢复的文件名列表。
    """
    import shutil
    defaults_dir = os.path.join(USER_CONFIG_DIR, "defaults")
    if not os.path.isdir(defaults_dir):
        return (f"没有已保存的默认设置", [])
    # 检查是否有任何备份文件
    has_any = False
    for name in BUILTIN_CONFIGS:
        if os.path.exists(os.path.join(defaults_dir, name)):
            has_any = True
            break
    if not has_any:
        return (f"没有已保存的默认设置", [])
    restored = []
    for name in BUILTIN_CONFIGS:
        backup_path = os.path.join(defaults_dir, name)
        if os.path.exists(backup_path):
            shutil.copy2(backup_path, _writable_path(name))
            restored.append(name)
    if restored:
        return (f"已恢复 {len(restored)} 个默认配置文件", restored)
    return (f"没有已保存的默认设置", [])


def restore_defaults() -> list:
    """恢复所有出厂默认配置。从内置资源目录读取原始文件，写入用户可写目录。
    返回已重置的配置文件名列表。
    """
    import shutil
    reset = []
    for name in BUILTIN_CONFIGS:
        resource_path = os.path.join(RESOURCE_CONFIG_DIR, name)
        if os.path.exists(resource_path):
            os.makedirs(USER_CONFIG_DIR, exist_ok=True)
            shutil.copy2(resource_path, _writable_path(name))
            reset.append(name)
    return reset
