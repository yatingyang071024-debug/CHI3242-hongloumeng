# -*- coding: utf-8 -*-
"""jieba 分词 + 停用词过滤。"""

from __future__ import annotations

import re

import jieba

from . import config

_CJK_RE = re.compile(r"^[\u4e00-\u9fff]+$")
MIN_LEN = 2  # 仅保留长度 >= 2 的中文词（单字功能词已基本被停用词覆盖）

# 数词 + 量词组合：四支、四两、十二、一首、一根、一月…
_NUM_CLASS_RE = re.compile(
    r"^[零一二三四五六七八九十百千两]+[个只支两首句回件根天日月年次场遍声番段杯碗双两]$"
)
# 纯数词
_NUM_ONLY_RE = re.compile(r"^[零一二三四五六七八九十百千两]+$")


def load_stopwords() -> set[str]:
    words: set[str] = set()
    for line in config.STOPWORDS_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        # 一行内可能以空格分隔多个词
        for tok in line.split():
            words.add(tok)
    return words


def _is_content_word(w: str) -> bool:
    """剔除纯数词与数词+量词组合。"""
    if _NUM_ONLY_RE.match(w) or _NUM_CLASS_RE.match(w):
        return False
    return True


def tokenize(text: str, stopwords: set[str]) -> list[str]:
    """jieba 精确模式分词，保留中文、长度 >=2、非停用词的实词。"""
    return [
        w for w in jieba.lcut(text)
        if _CJK_RE.match(w) and len(w) >= MIN_LEN and w not in stopwords
        and _is_content_word(w)
    ]
