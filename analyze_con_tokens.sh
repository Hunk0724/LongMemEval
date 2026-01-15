#!/bin/bash

# 比較不同 CoN 版本的 token 使用情況

set -e

# 激活 conda 環境
source ~/miniconda3/etc/profile.d/conda.sh
conda activate longmemeval 2>/dev/null || true

echo "╔══════════════════════════════════════════════════════════════════════╗"
echo "║            CoN Token Usage Comparison                               ║"
echo "╚══════════════════════════════════════════════════════════════════════╝"
echo ""

# 定義檔案路徑
HOME_DIR="/home/yhchiang/LongMemEval"
GEN_DIR="${HOME_DIR}/generation_logs/fullhistory_stella_userfact/llama3.1-8b-128k"

# CoT 結果（從完整 oracle 資料集中提取 B+C）- 自動找最新的
COT_GEN=$(ls -t ${GEN_DIR}/cot/longmemeval_oracle.json_testlog*.jsonl 2>/dev/null | grep -v "eval-results" | head -1)
COT_EVAL="${COT_GEN}.eval-results-gpt-4o-mini"

# CoN origin 結果（從完整 oracle 資料集中提取 B+C）- 自動找最新的（不含 con 版本標識）
CON_ORIGIN_GEN=$(ls -t ${GEN_DIR}/con/longmemeval_oracle.json_testlog*.jsonl 2>/dev/null | grep -v "eval-results" | grep -v "_con" | head -1)
CON_ORIGIN_EVAL="${CON_ORIGIN_GEN}.eval-results-gpt-4o-mini"

# B+C 測試集
BC_TESTSET="${HOME_DIR}/data/longmemeval_oracle_bc_only.json"

# 檢查必要檔案
echo "🔍 檢查必要檔案..."
if [ ! -f "$COT_GEN" ]; then
    echo "❌ 找不到 CoT 生成結果: $COT_GEN"
    exit 1
fi
if [ ! -f "$COT_EVAL" ]; then
    echo "❌ 找不到 CoT 評估結果: $COT_EVAL"
    exit 1
fi
if [ ! -f "$CON_ORIGIN_GEN" ]; then
    echo "❌ 找不到 CoN origin 生成結果: $CON_ORIGIN_GEN"
    exit 1
fi
if [ ! -f "$CON_ORIGIN_EVAL" ]; then
    echo "❌ 找不到 CoN origin 評估結果: $CON_ORIGIN_EVAL"
    exit 1
fi

echo "✅ 所有基準檔案都存在"
echo ""

# 尋找所有新的 CoN 版本
echo "🔍 尋找新的 CoN 版本..."
CON_VERSIONS=""

# 在 oracle_bc 的 con 目錄中尋找
for gen_file in ${GEN_DIR}/con/longmemeval_oracle_bc_only.json_testlog*_con*_*.jsonl; do
    if [ -f "$gen_file" ] && [[ ! "$gen_file" =~ \.eval-results ]]; then
        # 提取版本名稱
        filename=$(basename "$gen_file")
        # 從檔名中提取 con 後面的部分
        if [[ $filename =~ _con([^_]+)_ ]]; then
            version_name="CoN_${BASH_REMATCH[1]}"
            echo "   找到: $version_name"
            CON_VERSIONS="$CON_VERSIONS $version_name:$gen_file"
        fi
    fi
done

if [ -z "$CON_VERSIONS" ]; then
    echo "⚠️  未找到新的 CoN 版本"
    echo "   只會比較 CoT 和 CoN_origin"
fi

echo ""
echo "🚀 開始分析..."
echo ""

cd ${HOME_DIR}

# 構建命令
CMD="python3 analysis_oracle/analyze_con_token_comparison.py \
    --bc-testset $BC_TESTSET \
    --cot-gen $COT_GEN \
    --cot-eval $COT_EVAL \
    --con-origin-gen $CON_ORIGIN_GEN \
    --con-origin-eval $CON_ORIGIN_EVAL \
    --output-dir analysis_oracle"

# 添加 CoN 版本
if [ -n "$CON_VERSIONS" ]; then
    CMD="$CMD --con-versions $CON_VERSIONS"
fi

# 執行
eval $CMD

echo ""
echo "╔══════════════════════════════════════════════════════════════════════╗"
echo "║            ✅ 分析完成！                                              ║"
echo "╚══════════════════════════════════════════════════════════════════════╝"
echo ""
echo "生成的圖表："
echo "  📊 analysis_oracle/con_token_comparison_bc.png"
echo "  📊 analysis_oracle/con_token_comparison_B_by_qtype.png"
echo "  📊 analysis_oracle/con_token_comparison_C_by_qtype.png"
echo ""

