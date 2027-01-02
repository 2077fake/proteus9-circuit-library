#!/usr/bin/env python3
"""电路清单契约：清单指纹（manifestFingerprint）与「器件清单 ↔ SDF 网表」一致性。

``build_catalog.py`` 为每个站点条目写入 ``manifestFingerprint``，
``pipeline.py gate`` 重新计算并比对：

- 指纹变化 → 说明 ``circuit.json`` 改过但站点目录没有重建（过期条目）；
- 器件清单里的 IC 型号（74LS138 / NE555 / ATmega 等）必须出现在 SDF
  ``*PARTLIST`` 里，避免清单写了实际电路并不存在的芯片。
"""

from __future__ import annotations

import hashlib
import json
import re

#: 参与指纹计算的 circuit.json 字段（顺序无关，排序后序列化）
FINGERPRINT_FIELDS = (
    "id",
    "title",
    "subtitle",
    "category",
    "difficulty",
    "summary",
    "highlights",
    "components",
    "tags",
    "usageNote",
    "logicAnalysis",
    "formulas",
    "triggerFeedback",
    "images",
    "coverIndex",
    "updated",
)

#: 器件清单里会被当作「真实芯片型号」逐一对账的前缀（大小写不敏感）
_IC_TOKEN_RE = re.compile(
    r"^("
    r"74[A-Z0-9]+|CD4\d+|NE5\d+|LM\d+|LF\d+|TL0?\d+|AT89\w*|STC\w*|"
    r"2N\d+|1N\d+|TIP\d+|IRL?Z?\d+|L29\d+|ULN\d+|4N\d+|PC8\d+|"
    r"MAX\d+|ADC\d+|DAC\d+|PIC\w*|STM32\w*|DS\d+|24C\d+|X9C\d+|"
    r"MCU\w*|ICL\w+|OP\d+|AD\d+|MCP\d+|BT\d+"
    r")",
    re.IGNORECASE,
)

_PARTLIST_RE = re.compile(
    r"^\*PARTLIST,\d+[^\n]*\n(.*?)(?=^\*[A-Z]+LIST|^\*END|\Z)",
    re.MULTILINE | re.DOTALL,
)


def manifest_fingerprint(meta: dict) -> str:
    """返回 ``circuit.json`` 关键字段的稳定指纹（16 位十六进制）。"""
    payload = {key: meta.get(key) for key in FINGERPRINT_FIELDS}
    blob = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


def sdf_part_names(sdf_text: str) -> set[str]:
    """从 ISIS SDF 网表的 ``*PARTLIST`` 段提取器件名（大写的 型号/封装 字段）。"""
    match = _PARTLIST_RE.search(sdf_text)
    if not match:
        return set()
    names: set[str] = set()
    for line in match.group(1).splitlines():
        line = line.strip()
        if not line:
            continue
        for raw in line.split(",")[:3]:
            token = raw.split("#", 1)[0].strip().strip('"').upper()
            if token:
                names.add(token)
    return names


def component_ic_tokens(meta: dict) -> list[tuple[str, str]]:
    """从 ``components`` 里提取需要与网表对账的芯片型号，返回 ``[(原始条目, 型号词)]``。"""
    tokens: list[tuple[str, str]] = []
    for comp in meta.get("components") or []:
        if not isinstance(comp, str):
            continue
        match = _IC_TOKEN_RE.match(comp.strip())
        if not match:
            continue
        token = match.group(1).upper()
        if token.startswith("VCC"):
            continue
        tokens.append((comp, token))
    return tokens


def component_mismatches(meta: dict, sdf_text: str) -> list[tuple[str, str]]:
    """返回清单里列出、但 SDF ``*PARTLIST`` 中不存在的芯片 ``[(原始条目, 型号词), ...]``。"""
    names = sdf_part_names(sdf_text)
    joined = " ".join(sorted(names))
    return [
        (comp, token)
        for comp, token in component_ic_tokens(meta)
        if token not in joined
    ]
