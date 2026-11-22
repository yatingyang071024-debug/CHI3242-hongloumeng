# CHI3242 《红楼梦》前 70 回主要人物对白显著性关键词分析

> 香港岭南大学 CHI3242 数字人文 期末项目（Moodle 截止：2026-12-07）。
> 本仓库交付可复现的代码、中间数据、结果表与图；**报告正文（2000–2500 字）由学生本人撰写**，仓库内不写成段报告 prose，也不生成 PDF。

## 一、研究问题

《红楼梦》前 70 回中，**林黛玉、贾宝玉、薛宝钗、王熙凤** 的对白里，哪些词是其显著比其他人物多用的“标志词”？这些标志词是否符合文学史印象——黛玉敏感多愁、宝钗圆融克制、凤姐泼辣干练、宝玉痴情？

- **目标人物（4 人）**：林黛玉、贾宝玉、薛宝钗、王熙凤。
- **对照人物（2 人）**：贾母、袭人。
- 方法定位：只做 **2×2 列联表显著性关键词分析**（卡方检验；低频词用 Fisher 精确检验）。**本项目不使用 LDA、词向量；TF-IDF 不作为方法。**

## 二、数据集与来源

- **原计划来源**：中文维基文库（zh.wikisource.org）。在本抓取环境中该站点不可达，故未采用；README 与代码中不编造维基文库 URL。
- **实际来源**：公开 GitHub 仓库 `LouYu2015/analysis_on_the_story_of_a_stone` 中的 `hlm.txt`（程高本 120 回本，UTF-8，弯引号成对）。
- **下载地址**：<https://raw.githubusercontent.com/LouYu2015/analysis_on_the_story_of_a_stone/master/hlm.txt>
- **本地备用副本**：`/home/user/work/louyu/hlm.txt`（与在线文件相同）。管线优先在线下载；下载失败时自动复制备用副本，在线下载逻辑保留在代码中。
- **回目范围**：按“正文 第 X 回 回目名”标题行自动切分，**仅保留第 1–70 回**，第 71 回起全部丢弃；脚本会报告 1–70 回是否全覆盖。
- 原始文本落盘到 `data/raw/hlm.txt`（已在 `.gitignore` 排除，不入库）。

## 三、环境安装

要求 Python 3.10 及以上（开发环境为 Python 3.12）。

```bash
pip install -r requirements.txt
```

依赖：jieba、pandas、numpy、scipy、matplotlib、statsmodels、fonttools。

## 四、一键复现

管线依次完成：**下载/备用副本 → 前 70 回切分 → 弯引号对白切分与说话人归属 → jieba 分词去停用词 → 2×2 列联表检验（卡方 / Fisher）→ 效应量 OR 与 BH-FDR 校正 → 结果表与图导出**。

```bash
# 方式一：shell 脚本
bash scripts/run_all.sh

# 方式二：Python 模块入口
python3 -m src.main

# 方式三：仓库根目录入口（等价于方式二）
python3 main.py
```

Notebook 版复现流程见 `notebooks/chi3242_hongloumeng.ipynb`；各步骤函数由 `src/` 模块提供。

## 五、文件结构

```
chi3242-hongloumeng/
├── README.md                         # 本文件
├── requirements.txt                  # Python 依赖
├── main.py                           # 根目录入口（调用 src.main）
├── scripts/
│   └── run_all.sh                    # 一键复现脚本
├── src/
│   ├── config.py                     # 路径、别名表、说话动词、统计参数
│   ├── fetch.py                      # 语料下载/备用副本、回目切分与覆盖检查
│   ├── dialogue.py                   # 弯引号对白切分、说话人归属
│   ├── tokenize.py                   # jieba 分词、停用词过滤
│   ├── stats.py                      # 2×2 列联表卡方/Fisher 检验、OR、BH-FDR
│   ├── figures.py                    # 条形图绘制与中文字体/字形校验
│   └── main.py                       # 编排入口，串联全流程并写 QC 报告
├── notebooks/
│   └── chi3242_hongloumeng.ipynb     # Colab 可跑骨架 notebook（另一部分维护）
├── data/
│   ├── raw/                          # 原始 hlm.txt（脚本生成，不入库）
│   ├── processed/                     # 预留中间产物目录
│   ├── stopwords.txt                  # 停用词表（一词一行，# 为注释）
│   ├── dialogues.csv                 # 切分后的对白（见下方字段说明）
│   └── dialogues_sample.csv          # 随机抽 200 行，供人工抽查（固定随机种子）
├── results/
│   ├── keywords_<人物>.csv           # 各人物显著标志词表
│   ├── keywords_all.csv              # 六人物显著词合并表
│   ├── character_summary.csv         # 各人物台词段数、总词数、显著词数、Top5
│   ├── corpus_stats.csv               # 每回台词词数 + 每人物词数（长表）
│   ├── qc_report.txt                  # 自检报告（覆盖、配对、归属、字体、产物路径）
│   └── figures/
│       ├── keywords_top15_<人物>.png  # 单人 Top15 显著标志词水平条形图
│       └── keywords_top15_four_main.png  # 四主角合并对比图（2×2，每人 Top10）
└── report_material/
    ├── report_outline.md             # 报告写作提纲（非成文）
    └── ai_usage_statement.md         # AI 使用声明模板（待签）
```

### 对白表字段（`data/dialogues.csv`）

| 字段 | 含义 |
|---|---|
| `chapter` | 回目序号（1–70） |
| `speaker_raw` | 命中的原始称呼；UNKNOWN 时与规范名同为 `UNKNOWN` |
| `speaker_alias` | 归属后的规范人名；归属不到记 `UNKNOWN`（不进入统计） |
| `text` | 引号内台词原文 |
| `token_count` | 去停用词后保留的词数 |

## 六、方法说明

### 6.1 对白切分与归属

- 以弯引号 `“…”` 切出台词段；前置归属只在引号前**句级**（以 。！？； 为界，句内逗号不断句）内匹配“人名/别名 + 说话动词”，跨句不归属；后置兜底仅在引号闭合后同句紧邻出现“人名/别名 + 直接说话动词”时归属，反应/心理动词（纳罕、想、寻思、听毕…）后的人名不计入。
- 主语为“有人 / 众人 / 那人 / 一个人”等无名指称时不归属。
- 别名映射（整体匹配，单字“姑娘”不作别名）：林黛玉=[林黛玉, 林姑娘, 黛玉, 颦儿]；贾宝玉=[贾宝玉, 宝二爷, 宝玉]；薛宝钗=[薛宝钗, 薛姑娘, 宝钗, 宝丫头]；王熙凤=[王熙凤, 凤丫头, 凤辣子, 熙凤, 凤姐]；贾母=[贾母, 老太太, 老祖宗]；袭人=[花袭人, 袭人, 花姑娘]。
- 归属不到说话人的引号段标记 `UNKNOWN`，不进入统计，在 QC 报告中计数说明；`results/qc_report.txt` 含名段抽查记录。

### 6.2 分词与停用词

- jieba 精确模式分词；仅保留长度 ≥ 2 的中文词，剔除标点、数字、停用词（停用词表见 `data/stopwords.txt`），并按正则剔除数词 + 量词组合（如 四支、四两、十二、一首、一根、一月、这日）与纯数词。

### 6.3 列联表检验

对每位目标人物 c、每个词 w 构造 2×2 四格表：

|  | 含词 w | 不含词 w |
|---|---|---|
| 人物 c 台词 | a（w 在 c 台词中的词频） | b（c 台词总词数 − a） |
| 其余人物台词 | c（w 在其余人物台词中的词频） | d（其余人物台词总词数 − c） |

- 优先 `scipy.stats.chi2_contingency([[a,b],[c,d]], correction=True)`，即 **Yates 连续性校正**的皮尔逊卡方检验。
- 任一期望频数 < 5 时，改用 `fisher_exact(alternative='two-sided')`（双尾 Fisher 精确检验）；结果表 `test` 列标注 `chi2` / `fisher`。
- 比值比 `OR = (a·d)/(b·c)`；分母为 0 且分子大于 0 时记为无穷大。
- **保留条件**：目标人物相对多用（a/b > c/d，即 a·d > b·c）且 p < 0.05；结果表与图按卡方行在前、Fisher 行在后排序，卡方行内按卡方值降序。
- 多重检验校正：在**每位人物内部**对全部受检词做 Benjamini–Hochberg FDR，输出 q 值（`q` 列）。
- 背景语料为其余已归属目标人物的台词聚合；未归属段落（含次要人物、非对白引号）整段排除。

### 6.4 图表

- 单人 Top15 显著标志词水平条形图；条末标注 p 值与卡方值（Fisher 行标注 `Fisher`）。全表 CSV 保留全部显著词；**入图候选**门槛为全人物合计频次 a+c ≥ 10 且目标人物频次 a ≥ 5，Fisher 且 a < 3 的稀疏词不进图。
- 四主角（林黛玉 / 贾宝玉 / 薛宝钗 / 王熙凤）2×2 合并对比图。
- 中文字体使用 Noto Sans CJK SC；出图前代码校验字体文件命中，并做字形覆盖检查（避免方块字）。

## 七、局限性提示

- **对白切分误差**：说话人归属依赖称谓、动词与引号规则；被说话人打断或跨段的引号存在边界误差；缺引号或缺冒号的台词可能漏切。
- **非对白引号**：诗词、书名、称号等非对白引号多落入 UNKNOWN；次要人物不在别名表内，其台词随 UNKNOWN 排除出背景语料。
- **多重检验**：词表规模大，重复检验下依赖 FDR 校正控制假阳性，个别边缘显著结果不宜过度解读。
- **底本与回目范围**：采用程高本前 70 回，与脂评本文字存在出入；结论不覆盖后 50 回，也不代表成书整体。
- 人物出场次数与对白量不均，样本量差异会影响检验功效。

## 八、AI 使用与提交

- 报告正文由作者本人撰写；AI 辅助范围与声明句式见 `report_material/ai_usage_statement.md`。
- 数据集来源、所用开源工具（jieba、scipy、statsmodels、matplotlib 等）在报告中致谢。
- 作者本人在本地初始化 Git 并推送到自己的 GitHub 账号；仓库内不配置或写入任何凭证。
- 报告正文 2000–2500 字；排版 12pt、双倍行距；最终 PDF 由学生本人排版后提交 Moodle。
