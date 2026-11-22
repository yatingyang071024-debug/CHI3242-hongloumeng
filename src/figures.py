# -*- coding: utf-8 -*-
"""标志词条形图（中文字体：Noto Sans CJK SC），含字体命中与字形覆盖校验。"""

from __future__ import annotations

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from fontTools.ttLib import TTCollection

from . import config


def _resolve_font_path() -> str:
    return font_manager.findfont(
        font_manager.FontProperties(family=config.CJK_FONT),
        fallback_to_default=False,
    )


def setup_font() -> dict:
    """配置中文字体，并返回校验信息（命中字体文件、缺字清单）。"""
    plt.rcParams["font.sans-serif"] = [config.CJK_FONT, "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False

    font_path = _resolve_font_path()
    matched = config.CJK_FONT in font_manager.fontManager.ttflist[0].name or \
              "NotoSansCJK" in Path(font_path).name

    # 字形覆盖校验：收集将要出现在图中的全部字符
    cmap = set()
    coll = TTCollection(font_path)
    for font in coll.fonts:
        for table in font["cmap"].tables:
            cmap.update(table.cmap.keys())

    probe_chars = set("林黛玉贾宝玉薛宝钗王熙凤贾母袭人标志词人物台词卡方检验值其余显著词频次比值比四主角对比 Top")
    missing = sorted(ch for ch in probe_chars if ord(ch) not in cmap)
    return {"font_path": font_path, "matched": matched, "missing_glyphs": missing}


# 图表候选门槛（结果 CSV 仍保留全部显著词，过滤只作用于入图候选）
MIN_TOTAL_FREQ = 10   # 全人物合计频次 a+c ≥ 10
MIN_FORE_FREQ = 5    # 目标人物台词频次 a ≥ 5
FISHER_MIN_A = 3      # Fisher 行且 a<3 的稀疏词不进图


def figure_candidates(sig_df):
    """从显著词表中筛选入图候选；卡方行优先，稀疏 Fisher 词排除。"""
    if len(sig_df) == 0:
        return sig_df
    cand = sig_df[
        (sig_df["a"] + sig_df["c"] >= MIN_TOTAL_FREQ)
        & (sig_df["a"] >= MIN_FORE_FREQ)
    ]
    cand = cand[~((cand["test"] == "fisher") & (cand["a"] < FISHER_MIN_A))]
    return cand.reset_index(drop=True)


def _bar_score(row) -> float:
    """条形长度：卡方值；Fisher 行无卡方值，用 −log10(p) 作为示意长度。"""
    if row["test"] == "chi2" and not math.isnan(row["chi2"]):
        return float(row["chi2"])
    return -math.log10(max(row["p"], 1e-300))


def _annot(row) -> str:
    if row["test"] == "chi2" and not math.isnan(row["chi2"]):
        return f"p={row['p']:.2g}  χ²={row['chi2']:.1f}"
    return f"p={row['p']:.2g}  Fisher"


def _draw_barh(ax, df, title: str, topn: int) -> None:
    sub = df.head(topn).iloc[::-1]  # 水平条形图自上而下展示 TopN
    labels = sub["word"].tolist()
    scores = [_bar_score(r) for _, r in sub.iterrows()]

    ax.barh(labels, scores, color="#4C78A8", edgecolor="white")
    ax.set_title(title, fontsize=12)
    ax.set_xlabel("卡方值（Fisher 检验行以 −log10(p) 示意）", fontsize=9)

    xmax = max(scores) if scores else 1
    for i, (_, r) in enumerate(sub.iterrows()):
        ax.text(_bar_score(r) + xmax * 0.01, i, _annot(r),
                va="center", fontsize=8)
    ax.set_xlim(0, xmax * 1.35)
    ax.tick_params(axis="y", labelsize=10)


def plot_person(canon: str, sig_df, font_check: dict) -> Path:
    """单人物 Top15 显著标志词水平条形图。"""
    config.FIG_DIR.mkdir(parents=True, exist_ok=True)
    out = config.FIG_DIR / f"keywords_top15_{canon}.png"

    fig, ax = plt.subplots(figsize=(9, 6))
    cand = figure_candidates(sig_df)
    if len(cand) == 0:
        ax.text(0.5, 0.5, "无显著标志词", ha="center", va="center")
    else:
        _draw_barh(ax, cand, f"{canon} 台词 Top{config.TOPN_PERSON} 显著标志词",
                   config.TOPN_PERSON)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def plot_four_main(significant: dict[str, object], font_check: dict) -> Path:
    """四主角合并对比图（2×2，每人 TopN）。"""
    config.FIG_DIR.mkdir(parents=True, exist_ok=True)
    out = config.FIG_DIR / "keywords_top15_four_main.png"

    fig, axes = plt.subplots(2, 2, figsize=(13, 9))
    for ax, canon in zip(axes.flat, config.FOUR_MAIN):
        sig = significant.get(canon, [])
        cand = figure_candidates(sig)
        if len(cand) == 0:
            ax.text(0.5, 0.5, f"{canon}：无显著标志词", ha="center", va="center")
            ax.axis("off")
        else:
            _draw_barh(ax, cand, f"{canon} Top{config.TOPN_COMBINED}",
                       config.TOPN_COMBINED)
    fig.suptitle("四主角台词显著标志词对比（林黛玉 / 贾宝玉 / 薛宝钗 / 王熙凤）",
                 fontsize=14)
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out
