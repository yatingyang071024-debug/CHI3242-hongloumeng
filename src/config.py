# -*- coding: utf-8 -*-
"""CHI3242《红楼梦》前70回人物标志词分析 —— 全局配置。"""

from pathlib import Path

# ---------------------------------------------------------------- 路径
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
RESULTS_DIR = BASE_DIR / "results"
FIG_DIR = RESULTS_DIR / "figures"
NOTEBOOK_DIR = BASE_DIR / "notebooks"

CORPUS_URL = (
    "https://raw.githubusercontent.com/LouYu2015/analysis_on_the_story_of_a_stone/"
    "master/hlm.txt"
)
CORPUS_LOCAL_FALLBACK = Path("/home/user/work/louyu/hlm.txt")
CORPUS_PATH = DATA_DIR / "raw" / "hlm.txt"
STOPWORDS_PATH = DATA_DIR / "stopwords.txt"

DIALOGUES_CSV = DATA_DIR / "dialogues.csv"
DIALOGUES_SAMPLE_CSV = DATA_DIR / "dialogues_sample.csv"

KEYWORDS_ALL_CSV = RESULTS_DIR / "keywords_all.csv"
SUMMARY_CSV = RESULTS_DIR / "character_summary.csv"
CORPUS_STATS_CSV = RESULTS_DIR / "corpus_stats.csv"
QC_REPORT = RESULTS_DIR / "qc_report.txt"

# ---------------------------------------------------------------- 语料范围
FIRST_CHAPTER = 1
LAST_CHAPTER = 70  # 只取第 1–70 回，第 71 回起丢弃

# ---------------------------------------------------------------- 人物别名映射
# 规范名 -> 书中出现的别名/称呼（长名在前；整体匹配，单字“姑娘”不作为别名）
ALIAS_MAP = {
    "林黛玉": ["林黛玉", "林姑娘", "黛玉", "颦儿"],
    "贾宝玉": ["贾宝玉", "宝二爷", "宝玉"],
    "薛宝钗": ["薛宝钗", "薛姑娘", "宝钗", "宝丫头"],
    "王熙凤": ["王熙凤", "凤丫头", "凤辣子", "熙凤", "凤姐"],
    "贾母":   ["贾母", "老太太", "老祖宗"],
    "袭人":   ["花袭人", "袭人", "花姑娘"],
}

# 反向映射：别名 -> 规范名
ALIAS2CANON = {alias: canon for canon, aliases in ALIAS_MAP.items() for alias in aliases}
# 全部别名，按长度降序，匹配时优先长别名
ALL_ALIASES = sorted(ALIAS2CANON.keys(), key=len, reverse=True)

# 四主角（合并对比图用）
FOUR_MAIN = ["林黛玉", "贾宝玉", "薛宝钗", "王熙凤"]

# ---------------------------------------------------------------- 说话人动词
# 前置/后置归属时，人名后可接的说话动词短语（长在前）
SPEECH_VERBS = [
    "告诉道", "吩咐道", "嘟囔道", "沉吟道", "嘱咐道", "冷笑道", "低声道",
    "笑道", "叹道", "问道", "答道", "回道", "喝道", "啐道", "骂道",
    "禀道", "哭道", "劝道", "嚷道", "忙道", "说道", "回说", "笑答曰",
    "答曰", "说道", "道", "说",
]
VERB_RE = __import__("re").compile(
    r"(?:" + "|".join(__import__("re").escape(v) for v in SPEECH_VERBS) + r")"
)

# ---------------------------------------------------------------- 统计参数
P_THRESHOLD = 0.05
EXPECTED_MIN = 5.0          # 任一期望频数 < 5 时改用 Fisher 精确检验
SAMPLE_SIZE = 200           # 人工抽查样本行数
RANDOM_SEED = 42
TOPN_PERSON = 15            # 单人条形图 TopN
TOPN_COMBINED = 10          # 四主角合并图 TopN

# 中文字体
CJK_FONT = "Noto Sans CJK SC"
