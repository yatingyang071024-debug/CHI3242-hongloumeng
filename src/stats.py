# -*- coding: utf-8 -*-
"""2×2 列联表卡方 / Fisher 检验 + BH-FDR。

方法主线（仅本一种统计方法，不使用 LDA、词向量或 TF-IDF）：
对每位目标人物 c、每个词 w 建四格：
    a = w 在 c 台词中的词频；b = c 台词总词数 − a
    c = w 在其余人物台词中的词频；d = 其余人物台词总词数 − c
- 优先 scipy.stats.chi2_contingency(..., correction=True)（Yates 连续性校正）；
- 任一期望频数 < 5 时改用 fisher_exact(alternative='two-sided')；
- 比值比 OR = (a·d)/(b·c)；
- 保留条件：目标人物相对多用（a/b > c/d，即 a·d > b·c）且 p < 0.05；
- 人物内做 Benjamini–Hochberg FDR，输出 q 值。
"""

from __future__ import annotations

from collections import Counter, defaultdict

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency, fisher_exact
from statsmodels.stats.multitest import multipletests

from . import config


def aggregate(rows: list[dict], tokens_by_row: list[list[str]]):
    """按规范人名聚合词频。UNKNOWN 整段排除，不进入统计。"""
    counter: dict[str, Counter] = defaultdict(Counter)
    total: Counter[str] = Counter()
    turns: Counter[str] = Counter()

    for row, toks in zip(rows, tokens_by_row):
        sp = row["speaker_alias"]
        if sp == "UNKNOWN":
            continue
        counter[sp].update(toks)
        total[sp] += len(toks)
        turns[sp] += 1

    return counter, total, turns


def _test_one(a: int, b: int, c: int, d: int) -> dict:
    table = [[a, b], [c, d]]
    test = "chi2"
    chi2 = np.nan
    p = np.nan
    use_fisher = False

    try:
        chi2_, p_, _dof, expected = chi2_contingency(table, correction=True)
        if expected.min() < config.EXPECTED_MIN:
            use_fisher = True
    except ValueError:
        use_fisher = True

    if use_fisher:
        _or_fish, p = fisher_exact(table, alternative="two-sided")
        test = "fisher"
    else:
        chi2, p = chi2_, p_

    if b * c > 0:
        odds = (a * d) / (b * c)
    elif a * d > 0:
        odds = np.inf
    else:
        odds = np.nan

    over = a * d > b * c  # a/b > c/d，目标人物相对多用
    return {"test": test, "chi2": chi2, "p": p, "OR": odds, "over": over}


def test_character(
    canon: str,
    counter_c: Counter,
    total_c: int,
    bg_counter: Counter,
    total_bg: int,
) -> pd.DataFrame:
    """对一位目标人物检验其台词中出现过的全部词。"""
    records: list[dict] = []
    for w, a in counter_c.items():
        b = total_c - a
        c = bg_counter[w]
        d = total_bg - c
        res = _test_one(a, b, c, d)
        records.append({
            "character": canon, "word": w,
            "a": a, "b": b, "c": c, "d": d, **res,
        })

    df = pd.DataFrame(records)
    if len(df):
        df["q"] = multipletests(df["p"].values, method="fdr_bh")[1]
    else:
        df["q"] = []
    return df


def run_tests(rows: list[dict], tokens_by_row: list[list[str]]) -> dict:
    """跑全部目标人物检验，返回结果表与汇总所需数据。"""
    counter, total, turns = aggregate(rows, tokens_by_row)

    # 背景语料 = 其余已归属目标人物的台词聚合
    all_bg: Counter = Counter()
    for sp, cnt in counter.items():
        all_bg.update(cnt)

    per_character: dict[str, pd.DataFrame] = {}
    significant: dict[str, pd.DataFrame] = {}

    for canon in config.ALIAS_MAP:
        cc = counter.get(canon, Counter())
        tc = total.get(canon, 0)
        bg_counter = all_bg - cc
        total_bg = sum(bg_counter.values())

        df = test_character(canon, cc, tc, bg_counter, total_bg)
        per_character[canon] = df

        sig = df[df["over"] & (df["p"] < config.P_THRESHOLD)].copy()
        # 排序：卡方行在前、Fisher 行在后；卡方行内按 chi2 降序，再按 p 升序
        sig["_test_order"] = (sig["test"] == "fisher").astype(int)
        sig["_chi2_sort"] = sig["chi2"].fillna(-1)
        sig = sig.sort_values(
            ["_test_order", "_chi2_sort", "p"], ascending=[True, False, True]
        )
        sig = sig.drop(columns=["_test_order", "_chi2_sort"])
        significant[canon] = sig.reset_index(drop=True)

    return {
        "counter": counter, "total": total, "turns": turns,
        "per_character": per_character, "significant": significant,
    }
