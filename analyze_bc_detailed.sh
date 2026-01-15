#!/bin/bash

# 深入分析 B/C 類別中各問題類型的表現

set -e

# 激活 conda 環境
source ~/miniconda3/etc/profile.d/conda.sh
conda activate longmemeval

# 路徑配置
GENERATION_DIR="generation_logs/fullhistory_stella_userfact/llama3.1-8b-128k"
BC_TESTSET="data/longmemeval_oracle_bc_only.json"
OUTPUT_DIR="analysis_oracle"

echo "=========================================="
echo "B/C 類別問題類型深入分析"
echo "=========================================="
echo ""

# 檢查測試集是否存在
if [ ! -f "$BC_TESTSET" ]; then
    echo "錯誤: 找不到 B+C 測試集: $BC_TESTSET"
    exit 1
fi

# 檢查目錄是否存在
if [ ! -d "$GENERATION_DIR" ]; then
    echo "錯誤: 生成目錄不存在: $GENERATION_DIR"
    exit 1
fi

# 找到原始 CoT 結果（完整 500 題，最新的）
echo "1. 尋找原始 CoT 結果（500 題）..."
COT_RESULT=$(ls -t ${GENERATION_DIR}/cot/*eval* 2>/dev/null | grep "longmemeval_oracle.json" | grep "eval-results" | head -1)

if [ -z "$COT_RESULT" ]; then
    echo "錯誤: 找不到原始 CoT 結果"
    echo "請先執行 CoT 實驗"
    exit 1
fi

echo "✅ CoT 結果: $(basename $COT_RESULT)"

# 找到原始 CoN 結果（完整 500 題，最新的）
echo -e "\n2. 尋找原始 CoN 結果（500 題）..."
CON_ORIGIN_RESULT=$(ls -t ${GENERATION_DIR}/con/*eval* 2>/dev/null | grep "longmemeval_oracle.json" | grep "eval-results" | head -1)

if [ -z "$CON_ORIGIN_RESULT" ]; then
    echo "錯誤: 找不到原始 CoN 結果"
    echo "請先執行 CoN 實驗"
    exit 1
fi

echo "✅ CoN_origin 結果: $(basename $CON_ORIGIN_RESULT)"

# 找到新 CoN 實驗結果（166 題）
echo -e "\n3. 尋找新 CoN 實驗結果（166 題）..."
NEW_CON_RESULTS=$(ls -t ${GENERATION_DIR}/con/*eval* 2>/dev/null | grep "oracle_bc" | grep "eval-results")

if [ -z "$NEW_CON_RESULTS" ]; then
    echo "錯誤: 找不到新 CoN 實驗結果"
    echo ""
    echo "請先執行 CoN 實驗："
    echo "  ./run_experiment.sh -d oracle_bc -m fullhistory --model llama3.1:8b-128k -t con \\"
    echo "    --con-prompt prompts/con/3500_4k.txt --skip-retrieval"
    exit 1
fi

echo "✅ 找到 $(echo "$NEW_CON_RESULTS" | wc -l) 個新 CoN 結果:"
echo "$NEW_CON_RESULTS" | while read file; do
    echo "  - $(basename $file)"
done

# 執行深入分析
echo -e "\n4. 執行深入分析..."
python3 analysis_oracle/analyze_bc_by_question_type.py \
  --bc-testset "$BC_TESTSET" \
  --cot-result "$COT_RESULT" \
  --con-origin-result "$CON_ORIGIN_RESULT" \
  --new-con-results $NEW_CON_RESULTS \
  --output-dir "$OUTPUT_DIR"

echo -e "\n=========================================="
echo "✅ 分析完成！"
echo "=========================================="
echo ""
echo "輸出檔案位於: $OUTPUT_DIR/"
echo "  - bc_by_question_type_*.png (各版本單獨圖表)"
echo "  - bc_multi_version_comparison_B_class.png (B 類多版本對比)"
echo "  - bc_multi_version_comparison_C_class.png (C 類多版本對比)"
echo ""
echo "💡 這些圖表和分析可以幫助您："
echo "   1. 了解 B/C 類由哪些問題類型組成"
echo "   2. 比較不同 CoN 版本在各問題類型上的表現"
echo "   3. 找出哪些問題類型最容易受到壓縮影響"
echo "   4. 識別哪些問題類型最能從壓縮中獲益"
echo ""

