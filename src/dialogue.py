# -*- coding: utf-8 -*-
"""弯引号对白切分与说话人归属。

归属规则（可复现，保守，不做过度工程）：
1. 以弯引号 “…” 为一段台词；
2. 前置归属：在引号前**最近一个句子**（以 。！？； 为界，句内逗号不断句）内
   找句内最近的“人名/别名 + 直接说话动词”，允许别名与动词间穿插便/就/也/忙/
   向等副词或短状语；跨句不归属，落 UNKNOWN；
3. 句内无名指称（有人/众人/那人等）出现在别名之前，则不归属；
4. 后置兜底：引号闭合后同句紧邻出现“人名/别名 + 直接说话动词”，归给该人；
   反应/心理动词（纳罕、想、寻思、听毕…）后的人名不作为后置归属；
5. 归属不到的段落记 UNKNOWN，不进入统计，但在 QC 中计数。

已知边界误差（见 README 局限说明）：被说话人打断、跨段的引号；
缺引号或缺冒号的台词；诗词/书名/称号等非对白引号，多落为 UNKNOWN。
"""

from __future__ import annotations

import re

from . import config

QUOTE_RE = re.compile(r"“([^”]*)”")
WINDOW = 60

# 句子边界：句号、问号、叹号、分号（逗号属句内停顿，不断句）
_SENT_SPLIT = re.compile(r"[。！？；]")
_BREAK = re.compile(r"[。！？…”“]")

# 无名指称主语：出现即不在前置窗口强行归属目标人物
GENERIC_SUBJECTS = [
    "有人", "众人", "那人", "一个人", "这个人", "那个人", "旁人", "旁边人",
    "那一个", "这一个", "众姊妹", "众媳妇", "众丫鬟", "两人", "三人", "多人",
]

# 后置兜底认可的直接说话动词（不含反应/心理类）
_DIRECT_VERBS = [
    "道", "说道", "笑道", "叹道", "问道", "答道", "回道", "嚷道", "忙道",
    "低声道", "吩咐道", "哭道", "劝道", "啐道", "骂道", "喝道", "禀道",
    "嘟囔道", "嘱咐道", "回说", "答曰", "笑答曰", "说",
]
_DIRECT_VERB_RE = re.compile(
    r"(?:" + "|".join(re.escape(v) for v in _DIRECT_VERBS) + r")"
)

# 反应/心理状态标记：后置命中这些词时，其后的“道”不视为当前台词的归属
_REACTION_RE = re.compile(
    r"纳罕|纳闷|寻思|思忖|忖度|暗想|暗忖|心想|心下|听毕|听了|听说|"
    r"思量|踌躇|沉吟|想|念"
)


def _generic_before(sentence: str, alias_pos: int) -> bool:
    """无名指称出现在别名之前（句内）则阻断归属。"""
    for g in GENERIC_SUBJECTS:
        gpos = sentence.find(g)
        if gpos != -1 and gpos < alias_pos:
            return True
    return False


def _match_in_sentence(sentence: str) -> tuple[str, str] | None:
    """在最近句子内查找“人名/别名 + 直接说话动词”。

    句内多个别名时取最早出现者（近似句子主语位置）；
    无名指称出现在别名之前则阻断。
    """
    candidates: list[tuple[int, str]] = []
    for alias in config.ALL_ALIASES:
        pos = sentence.rfind(alias)
        if pos < 0:
            continue
        tail = sentence[pos + len(alias):]
        if not _DIRECT_VERB_RE.search(tail):
            continue
        if _generic_before(sentence, pos):
            continue
        candidates.append((pos, alias))
    if not candidates:
        return None
    candidates.sort(key=lambda x: x[0])
    _, alias = candidates[0]
    return config.ALIAS2CANON[alias], alias


def attribute(prefix: str, suffix: str) -> tuple[str, str]:
    """返回 (规范人名, 命中别名)；归属失败返回 ('UNKNOWN', '')。"""
    # 1) 前置：取最近一个句子（句号/问号/叹号/分号为界）
    sentences = _SENT_SPLIT.split(prefix)
    last_sentence = sentences[-1] if sentences else ""
    hit = _match_in_sentence(last_sentence)
    if hit:
        return hit

    # 2) 后置兜底：闭合引号后同句紧邻“人名 + 直接说话动词”
    for alias in config.ALL_ALIASES:
        pos = suffix.find(alias)
        if pos < 0:
            continue
        head = suffix[:pos]
        if _BREAK.search(head) or "“" in head:
            continue
        after = suffix[pos + len(alias):pos + len(alias) + 10]
        m = _DIRECT_VERB_RE.search(after)
        if m and not _REACTION_RE.search(after[:m.start()]):
            return config.ALIAS2CANON[alias], alias

    return "UNKNOWN", ""


def extract_dialogues(chapters: dict[int, str]) -> tuple[list[dict], dict]:
    """从分章正文抽取台词段落，返回 (行列表, QC 计数)。"""
    rows: list[dict] = []
    qc = {"open_quote": 0, "close_quote": 0, "paired_segments": 0,
          "empty_segment": 0, "unknown": 0, "attributed": 0}

    for no in sorted(chapters):
        body = chapters[no]
        qc["open_quote"] += body.count("“")
        qc["close_quote"] += body.count("”")

        for m in QUOTE_RE.finditer(body):
            text = m.group(1).strip()
            if not text:
                qc["empty_segment"] += 1
                continue
            prefix = body[max(0, m.start() - WINDOW):m.start()]
            suffix = body[m.end():m.end() + WINDOW]
            canon, raw = attribute(prefix, suffix)

            rows.append({
                "chapter": no,
                "speaker_raw": raw if raw else canon,
                "speaker_alias": canon,
                "text": text,
            })
            qc["paired_segments"] += 1
            if canon == "UNKNOWN":
                qc["unknown"] += 1
            else:
                qc["attributed"] += 1

    qc["unmatched_open"] = qc["open_quote"] - qc["close_quote"]
    return rows, qc
