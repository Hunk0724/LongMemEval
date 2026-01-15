#!/usr/bin/env bash

# 運行 d3ab962e 的 RAG Turn CoN 和 RAG Session CoN 實驗

set -e

export HOME_DIR=/home/yhchiang/LongMemEval
cd $HOME_DIR

DATA_FILE="data/d3ab962e_single.json"

echo "=========================================="
echo "運行 d3ab962e 的實驗"
echo "=========================================="
echo ""

# 1. RAG Turn CoN
echo "=========================================="
echo "實驗 1: RAG Turn CoN"
echo "=========================================="
./run_experiment.sh \
    -d "$DATA_FILE" \
    -m rag \
    -r stella \
    -e userfact \
    -t con \
    -g turn \
    --model llama3.1:8b-128k \
    --eval-model gpt-4o-mini

echo ""
echo "=========================================="
echo "實驗 2: RAG Session CoN"
echo "=========================================="
./run_experiment.sh \
    -d "$DATA_FILE" \
    -m rag \
    -r stella \
    -e userfact \
    -t con \
    -g session \
    --model llama3.1:8b-128k \
    --eval-model gpt-4o-mini

echo ""
echo "=========================================="
echo "所有實驗完成！"
echo "=========================================="
