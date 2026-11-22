#!/usr/bin/env bash
# 一键跑完整个管线：语料下载/备用副本 → 对白切分 → 分词 → 卡方/Fisher 检验 → 结果表与图。
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m src.main
