# -*- coding: utf-8 -*-
"""语料下载（含本地备用副本）与回目切分。

说明：原计划取材中文维基文库（zh.wikisource.org），但本抓取环境不可达该站点；
最终改用 GitHub 公开仓库中的高鹗/程高本系统 120 回 UTF-8 文本。
"""

from __future__ import annotations

import re
import shutil
import urllib.request
from dataclasses import dataclass, field

from . import config

_CN_DIGIT = {
    "零": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5,
    "六": 6, "七": 7, "八": 8, "九": 9, "十": 10,
}
_TITLE_RE = re.compile(r"^正文\s+第\s*([一二三四五六七八九十两零]+)\s*回\s*(.*)$")


def cn2int(s: str) -> int:
    """把中文数字（一..一百二十）转为阿拉伯数字。"""
    if "十" in s:
        left, _, right = s.partition("十")
        tens = _CN_DIGIT[left] if left else 1
        ones = _CN_DIGIT[right] if right else 0
        return tens * 10 + ones
    return _CN_DIGIT[s]


@dataclass
class CorpusResult:
    text: str                                  # 落盘后的完整原文（UTF-8）
    source: str                               # 实际来源说明
    chapters: dict[int, str] = field(default_factory=dict)   # 回号 -> 回目正文
    titles: dict[int, str] = field(default_factory=dict)     # 回号 -> 回目名
    all_title_nos: list[int] = field(default_factory=list)
    missing_chapters: list[int] = field(default_factory=list)
    download_ok: bool = False


def download_corpus() -> tuple[str, str]:
    """先尝试在线下载；失败则复制本地备用副本。返回 (文本, 来源说明)。"""
    try:
        req = urllib.request.Request(
            config.CORPUS_URL, headers={"User-Agent": "Mozilla/5.0"}
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read()
        text = raw.decode("utf-8")
        if len(text) > 100000:
            return text, f"在线下载：{config.CORPUS_URL}"
    except Exception as exc:  # 网络不可达 / 解码失败等，走备用副本
        print(f"[fetch] 在线下载失败（{exc}），改用本地备用副本。")

    config.CORPUS_PATH.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(config.CORPUS_LOCAL_FALLBACK, config.CORPUS_PATH)
    text = config.CORPUS_LOCAL_FALLBACK.read_text(encoding="utf-8")
    return text, f"本地备用副本：{config.CORPUS_LOCAL_FALLBACK}"


def split_chapters(text: str) -> CorpusResult:
    """按“正文 第 X 回 回目名”标题行切分，仅保留 1–70 回。"""
    result = CorpusResult(text=text, source="")
    lines = text.splitlines()

    title_positions: list[tuple[int, int, str]] = []
    for i, line in enumerate(lines):
        m = _TITLE_RE.match(line.strip())
        if m:
            no = cn2int(m.group(1))
            title_positions.append((i, no, m.group(2).strip()))

    result.all_title_nos = [no for _, no, _ in title_positions]

    for k, (line_i, no, title) in enumerate(title_positions):
        end_i = title_positions[k + 1][0] if k + 1 < len(title_positions) else len(lines)
        if config.FIRST_CHAPTER <= no <= config.LAST_CHAPTER:
            body = "\n".join(lines[line_i + 1:end_i])
            result.chapters[no] = body
            result.titles[no] = title

    present = set(result.chapters.keys())
    result.missing_chapters = [
        n for n in range(config.FIRST_CHAPTER, config.LAST_CHAPTER + 1) if n not in present
    ]
    return result


def load_corpus() -> CorpusResult:
    """下载/复制 + 切分，并把完整原文落盘到 data/hlm.txt。"""
    text, source = download_corpus()
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    config.CORPUS_PATH.parent.mkdir(parents=True, exist_ok=True)
    config.CORPUS_PATH.write_text(text, encoding="utf-8")

    result = split_chapters(text)
    result.source = source
    result.download_ok = source.startswith("在线下载")
    return result
