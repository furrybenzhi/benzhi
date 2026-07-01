# -*- coding: utf-8 -*-
"""命令构建器：所有命令字符串拼接逻辑"""
from typing import Optional
from core.config_manager import load_config


class CommandBuilder:
    """从命令格式模板 + 参数生成最终命令字符串"""

    def __init__(self, commands_config: dict):
        self._cfg = commands_config
        self._target = "@m"

    def reload_configs(self):
        """重新加载 commands.json 配置"""
        new_cfg = load_config("commands.json")
        if new_cfg:
            self._cfg = new_cfg

    def set_target(self, target: str) -> None:
        self._target = target

    @property
    def target(self) -> str:
        return self._target

    def build_medical(self, cmd_id: str, part_id: Optional[str] = None, target: Optional[str] = None) -> str:
        """构建医疗面板命令（修复类/破坏类）。
        cmd_id: 命令ID，对应 commands.json 中的 medical_repair/medical_harm 条目
        part_id: 身体部位ID，None 时尝试不拼接部位
        target: 目标选择器，默认使用 self._target
        """
        tgt = target or self._target
        entry = self._find_entry(cmd_id)
        if entry is None:
            return f"{cmd_id} {tgt}"
        if part_id:
            fmt = entry.get("format", "{cmd} {part} {target}")
            return fmt.replace("{part}", part_id).replace("{target}", tgt)
        else:
            fmt = entry.get("no_part_format", entry.get("format", "{cmd} {target}"))
            fmt = fmt.replace("{target}", tgt)
            if "{part}" in fmt:
                fmt = fmt.replace("{part} ", "").replace("{part}", "")
            return fmt

    def build_quick(self, cmd_id: str) -> str:
        """构建快捷命令（无需参数拼接，格式直接包含完整命令）"""
        entry = self._find_quick_entry(cmd_id)
        if entry:
            return entry.get("format", f"#unknown:{cmd_id}")
        return f"#unknown:{cmd_id}"

    def build_spawn(self, item_id: str, pos: str = "player", cond: str = "1.0", amt: str = "1") -> str:
        """构建 spawn 命令"""
        fmt = self._cfg.get("spawn", {}).get("format", "spawn {item_id} {pos} {cond} {amt}")
        return fmt.replace("{item_id}", item_id).replace("{pos}", pos).replace("{cond}", cond).replace("{amt}", amt)

    def build_exitlayer(self, layer: str) -> str:
        """构建 exitlayer 命令"""
        fmt = self._cfg.get("exitlayer", {}).get("format", "exitlayer {layer}")
        return fmt.replace("{layer}", layer)

    def build_setbodyfield(self, field: str, value) -> str:
        """构建设置身体状态命令"""
        fmt = self._cfg.get("setbodyfield", {}).get("format", "setbodyfield {field} {value}")
        return fmt.replace("{field}", field).replace("{value}", str(value))

    def build_setlimbfield(self, part_id: str, field: str, value) -> str:
        """构建设置单个肢体字段命令。可用于截肢修复：setlimbfield <肢体> dismembered false"""
        fmt = self._cfg.get("setlimbfield", {}).get("format", "setlimbfield {part} {field} {value}")
        return fmt.replace("{part}", part_id).replace("{field}", field).replace("{value}", str(value))

    def build_settime(self, time_str: str) -> str:
        fmt = self._cfg.get("settime", {}).get("format", "settime {time}")
        return fmt.replace("{time}", time_str)

    def build_setweather(self, weather: str) -> str:
        fmt = self._cfg.get("setweather", {}).get("format", "setweather {weather}")
        return fmt.replace("{weather}", weather)

    def get_target_selectors(self) -> list:
        return self._cfg.get("target_selectors", ["@m", "@a", "@c", "@r", "@p"])

    def get_spawn_pos_values(self) -> list:
        return self._cfg.get("spawn", {}).get("pos_values", ["player", "cursor"])

    def get_spawn_cond_values(self) -> list:
        return self._cfg.get("spawn", {}).get("cond_values", ["1.0", "0.75", "0.5"])

    def get_spawn_amt_values(self) -> list:
        return self._cfg.get("spawn", {}).get("amt_values", ["1", "5", "10"])

    def get_medical_repair_entries(self) -> list:
        return self._cfg.get("medical_repair", [])

    def get_medical_harm_entries(self) -> list:
        return self._cfg.get("medical_harm", [])

    def get_quick_entries(self) -> list:
        return self._cfg.get("quick_commands", [])

    def _find_entry(self, cmd_id: str) -> Optional[dict]:
        for lst in [self._cfg.get("medical_repair", []), self._cfg.get("medical_harm", [])]:
            for e in lst:
                if e.get("id") == cmd_id:
                    return e
        return None

    def _find_quick_entry(self, cmd_id: str) -> Optional[dict]:
        for e in self._cfg.get("quick_commands", []):
            if e.get("id") == cmd_id:
                return e
        return None
