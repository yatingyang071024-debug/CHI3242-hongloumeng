# -*- coding: utf-8 -*-
"""端到端管线入口：语料 → 对白 → 分词 → 列联表检验 → 结果表与图。

用法（项目根目录下）：
    python3 -m src.main
或：
    bash scripts/run_all.sh
"""

from __future__ import annotations

import logging

import pandas as pd

from . import config, fetch, dialogue, tokenize, stats, figures

# 名段抽查：(回目, 台词关键词, 预期说话人说明, 预期规范名；None 表示正文无名/别名外)
SPOT_CHECKS = [
    (3, "我来迟了", "王熙凤（正文以“有人笑声”引入，未点名）", None),
    (3, "天下真有这样标致", "王熙凤（正文作“这熙凤”，前缀句内归属）", "王熙凤"),
    (33, "糊涂东西", "王熙凤（原文“凤姐便骂道”）", "王熙凤"),
    (70, "大家就要桃花诗一百韵", "林黛玉（原文“黛玉便说”）", "林黛玉"),
    (70, "使不得。从来桃花诗最多", "薛宝钗（原文“宝钗道”）", "薛宝钗"),
    (3, "林姑娘到了", "下人回禀、称呼林黛玉；说话人非目标人物，称呼词不得被当作说话人", None),
    (19, "宝二爷来了", "下人嚷道、称呼贾宝玉；说话人非目标人物，称呼词不得被当作说话人", None),
]


def _ensure_dirs() -> None:
    for d in (config.DATA_DIR, config.RESULTS_DIR, config.FIG_DIR, config.NOTEBOOK_DIR):
        d.mkdir(parents=True, exist_ok=True)


def main() -> dict:
    logging.getLogger("jieba").setLevel(logging.ERROR)
    _ensure_dirs()

    # 1) 语料下载/备用副本 + 回目切分（1–70 回）
    corpus = fetch.load_corpus()
    print(f"[1/6] 语料来源：{corpus.source}")
    print(f"      全书回目行 {len(corpus.all_title_nos)} 个；"
          f"切得 1–70 回 {len(corpus.chapters)} 回；"
          f"缺失：{corpus.missing_chapters or '无'}")

    # 2) 对白切分与归属
    rows, qc = dialogue.extract_dialogues(corpus.chapters)
    print(f"[2/6] 引号段 {qc['paired_segments']}；归属 {qc['attributed']}；"
          f"UNKNOWN {qc['unknown']}")

    # 3) 分词 + 停用词
    stopwords = tokenize.load_stopwords()
    tokens_by_row: list[list[str]] = []
    for row in rows:
        toks = tokenize.tokenize(row["text"], stopwords)
        tokens_by_row.append(toks)
        row["token_count"] = len(toks)

    dialogues_df = pd.DataFrame(rows)[
        ["chapter", "speaker_raw", "speaker_alias", "text", "token_count"]
    ]
    dialogues_df.to_csv(config.DIALOGUES_CSV, index=False, encoding="utf-8-sig")

    sample = dialogues_df.sample(
        n=min(config.SAMPLE_SIZE, len(dialogues_df)),
        random_state=config.RANDOM_SEED,
    )
    sample.to_csv(config.DIALOGUES_SAMPLE_CSV, index=False, encoding="utf-8-sig")

    # 4) 列联表检验
    print("[3/6] 卡方 / Fisher 检验 + BH-FDR …")
    res = stats.run_tests(rows, tokens_by_row)
    significant = res["significant"]
    per_character = res["per_character"]

    # 5) 结果表落盘
    out_cols = ["character", "word", "a", "b", "c", "d", "test",
                "chi2", "p", "OR", "q"]
    all_sig = []
    for canon in config.ALIAS_MAP:
        sig = significant[canon].drop(columns=["over"], errors="ignore")
        sig.to_csv(
            config.RESULTS_DIR / f"keywords_{canon}.csv",
            index=False, encoding="utf-8-sig",
        )
        if len(sig):
            all_sig.append(sig[out_cols])
    if all_sig:
        pd.concat(all_sig, ignore_index=True).to_csv(
            config.KEYWORDS_ALL_CSV, index=False, encoding="utf-8-sig")
    else:
        pd.DataFrame(columns=out_cols).to_csv(
            config.KEYWORDS_ALL_CSV, index=False, encoding="utf-8-sig")

    # 人物汇总
    summary_rows = []
    for canon in config.ALIAS_MAP:
        sig = significant[canon]
        top5 = "、".join(sig["word"].head(5).tolist())
        summary_rows.append({
            "character": canon,
            "turns": res["turns"].get(canon, 0),
            "total_tokens": res["total"].get(canon, 0),
            "n_significant": len(sig),
            "top5_words": top5,
        })
    summary_df = pd.DataFrame(summary_rows)
    summary_df.to_csv(config.SUMMARY_CSV, index=False, encoding="utf-8-sig")

    # 语料统计（长表：回目级 + 人物级）
    chapter_rows = []
    for no in sorted(corpus.chapters):
        sub = dialogues_df[dialogues_df["chapter"] == no]
        chapter_rows.append({
            "scope": "chapter", "name": f"第{no}回",
            "turns": len(sub), "tokens": int(sub["token_count"].sum()),
        })
    char_rows = []
    for canon in config.ALIAS_MAP:
        char_rows.append({
            "scope": "character", "name": canon,
            "turns": res["turns"].get(canon, 0),
            "tokens": res["total"].get(canon, 0),
        })
    pd.DataFrame(chapter_rows + char_rows).to_csv(
        config.CORPUS_STATS_CSV, index=False, encoding="utf-8-sig")

    # 6) 图 + 字体校验
    print("[4/6] 绘制标志词条形图 …")
    font_check = figures.setup_font()
    figure_paths = []
    for canon in config.ALIAS_MAP:
        figure_paths.append(
            figures.plot_person(canon, significant[canon], font_check))
    figure_paths.append(
        figures.plot_four_main(significant, font_check))

    # QC 报告
    print("[5/6] 写 QC 报告 …")
    qc_report = _build_qc_report(
        corpus, qc, dialogues_df, res, summary_df, font_check, figure_paths)
    config.QC_REPORT.write_text(qc_report, encoding="utf-8")

    print("[6/6] 完成。")
    return {"corpus": corpus, "qc": qc, "dialogues_df": dialogues_df,
            "res": res, "font_check": font_check, "figures": figure_paths}


def _build_qc_report(corpus, qc, dialogues_df, res, summary_df,
                     font_check, figure_paths) -> str:
    lines: list[str] = []
    add = lines.append

    add("CHI3242《红楼梦》前70回人物标志词分析 —— 自检报告")
    add("=" * 56)

    # 语料来源
    add("\n[1] 语料来源")
    add(f"  实际来源：{corpus.source}")
    add("  备注：原计划取材中文维基文库（zh.wikisource.org），本抓取环境不可达，")
    add("  改用上述 GitHub 公开仓库的 120 回 UTF-8 文本；未引用维基文库 URL。")
    add(f"  在线下载成功：{corpus.download_ok}")

    # 回目覆盖
    add("\n[2] 回目覆盖（1–70 回）")
    add(f"  全书识别回目行：{len(corpus.all_title_nos)}")
    add(f"  成功切分：{len(corpus.chapters)} 回")
    add(f"  缺失回目：{corpus.missing_chapters or '无（1–70 全覆盖）'}")
    add(f"  全覆盖：{'是' if not corpus.missing_chapters else '否'}")

    # 引号配对
    add("\n[3] 引号配对")
    add(f"  左引号 “ ：{qc['open_quote']}；右引号 ” ：{qc['close_quote']}")
    add(f"  配对差值：{qc['unmatched_open']}")
    add(f"  提取引号段：{qc['paired_segments']}；空段：{qc['empty_segment']}")

    # 归属分布
    add("\n[4] 对白归属分布")
    add(f"  归属到目标人物：{qc['attributed']} 段")
    add(f"  UNKNOWN（不进入统计）：{qc['unknown']} 段")
    for canon in config.ALIAS_MAP:
        add(f"    {canon}：{res['turns'].get(canon, 0)} 段，"
            f"{res['total'].get(canon, 0)} 词")

    # 显著词
    add("\n[5] 各人物显著标志词（p<0.05 且相对多用）")
    for _, r in summary_df.iterrows():
        add(f"  {r['character']}：显著词 {r['n_significant']} 个；"
            f"Top5：{r['top5_words'] or '—'}")

    # 名段抽查记录
    add("\n[6] 名段抽查记录")
    for chapter, keyword, expect_note, expect_canon in SPOT_CHECKS:
        hit = dialogues_df[
            (dialogues_df["chapter"] == chapter)
            & (dialogues_df["text"].str.contains(keyword, regex=False))
        ]
        if len(hit) == 0:
            add(f"  第{chapter}回「{keyword}」：未在对白表中检索到（可能漏切）")
            continue
        row = hit.iloc[0]
        actual = row["speaker_alias"]
        snippet = row["text"][:30]
        if expect_canon is None:
            verdict = "未误归（说话人非目标人物/称呼词未被当作说话人，落 UNKNOWN）" \
                if actual == "UNKNOWN" else "存疑：被归到 " + actual
        elif actual == expect_canon:
            verdict = "归属正确"
        else:
            verdict = f"存疑：预期 {expect_canon}，实际 {actual}"
        add(f"  第{chapter}回「{snippet}…」")
        add(f"    预期：{expect_note}；管线归属：{actual}；结论：{verdict}")

    # 字体校验
    add("\n[7] 中文字体校验")
    add(f"  解析字体文件：{font_check['font_path']}")
    add(f"  字体命中：{'是' if font_check['matched'] else '否'}")
    add(f"  缺字清单：{font_check['missing_glyphs'] or '无'}")

    # 产物路径
    add("\n[8] 产物绝对路径")
    for p in [config.DIALOGUES_CSV, config.DIALOGUES_SAMPLE_CSV,
              config.KEYWORDS_ALL_CSV, config.SUMMARY_CSV,
              config.CORPUS_STATS_CSV, config.QC_REPORT]:
        add(f"  {p}")
    for canon in config.ALIAS_MAP:
        add(f"  {config.RESULTS_DIR / f'keywords_{canon}.csv'}")
    for p in figure_paths:
        add(f"  {p}")

    add("\n[9] 已知局限（详见 README.md）")
    add("  - 被说话人打断/跨段的引号存在边界误差；缺引号或缺冒号的台词会漏切；")
    add("  - 诗词、书名、称号等非对白引号多落入 UNKNOWN；")
    add("  - 次要人物未能归入别名表，其台词随 UNKNOWN 一并排除出背景语料。")
    return "\n".join(lines)


if __name__ == "__main__":
    main()
