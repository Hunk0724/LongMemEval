#!/bin/bash
# LongMemEval Online Simulation 執行腳本
# 
# 用法:
#   ./run_online_simulation.sh naive_rag      # 執行 NaiveRAG baseline
#   ./run_online_simulation.sh lme_sota       # 執行 LME_SOTA baseline
#   ./run_online_simulation.sh test           # 快速測試（5個問題）

set -e

# 預設配置
DATA_PATH="${DATA_PATH:-data/longmemeval_oracle.json}"
OUTPUT_DIR="${OUTPUT_DIR:-./simulation_logs}"
EMBEDDING_MODEL="${EMBEDDING_MODEL:-all-MiniLM-L6-v2}"
LLM_MODEL="${LLM_MODEL:-gpt-4o-mini}"
JUDGE_MODEL="${JUDGE_MODEL:-gpt-4o}"
TOP_K="${TOP_K:-5}"

# 檢查 API Key
if [ -z "$OPENAI_API_KEY" ]; then
    echo "警告: OPENAI_API_KEY 未設定"
    echo "請先執行: export OPENAI_API_KEY='your-key'"
    echo ""
fi

# 解析參數
METHOD="$1"

if [ -z "$METHOD" ]; then
    echo "用法: $0 <method>"
    echo ""
    echo "可用方法:"
    echo "  naive_rag      - Naive RAG baseline (session-level chunking)"
    echo "  naive_rag_turn - Naive RAG baseline (turn-level chunking)"
    echo "  lme_sota       - LME SOTA baseline (User Fact Extraction)"
    echo "  lme_sota_icl   - LME SOTA with In-Context Learning"
    echo "  test           - 快速測試（只跑 5 個問題）"
    echo ""
    echo "環境變數配置:"
    echo "  DATA_PATH      - 資料檔案路徑（預設: data/longmemeval_oracle.json）"
    echo "  OUTPUT_DIR     - 輸出目錄（預設: ./simulation_logs）"
    echo "  EMBEDDING_MODEL - Embedding 模型（預設: all-MiniLM-L6-v2）"
    echo "  LLM_MODEL      - LLM 模型（預設: gpt-4o-mini）"
    echo "  JUDGE_MODEL    - Judge 模型（預設: gpt-4o）"
    echo "  TOP_K          - 檢索 Top-K（預設: 5）"
    echo ""
    exit 1
fi

# 檢查資料檔案
if [ ! -f "$DATA_PATH" ]; then
    echo "錯誤: 資料檔案不存在: $DATA_PATH"
    echo ""
    echo "可用的資料檔案:"
    ls -lh data/*.json 2>/dev/null || echo "  (無)"
    echo ""
    exit 1
fi

echo "=========================================="
echo "LongMemEval Online Simulation"
echo "=========================================="
echo "資料檔案: $DATA_PATH"
echo "輸出目錄: $OUTPUT_DIR"
echo "方法: $METHOD"
echo "=========================================="
echo ""

# 根據方法執行
case "$METHOD" in
    "naive_rag")
        echo "執行 NaiveRAG (Session-level Chunking)..."
        python src/simulation/run_online_simulation.py \
            --data_path "$DATA_PATH" \
            --method naive_rag \
            --chunk_by session \
            --embedding_model "$EMBEDDING_MODEL" \
            --llm_model "$LLM_MODEL" \
            --judge_model "$JUDGE_MODEL" \
            --output_dir "$OUTPUT_DIR" \
            --experiment_name naive_rag_session \
            --top_k "$TOP_K"
        ;;
    
    "naive_rag_turn")
        echo "執行 NaiveRAG (Turn-level Chunking)..."
        python src/simulation/run_online_simulation.py \
            --data_path "$DATA_PATH" \
            --method naive_rag \
            --chunk_by turn \
            --embedding_model "$EMBEDDING_MODEL" \
            --llm_model "$LLM_MODEL" \
            --judge_model "$JUDGE_MODEL" \
            --output_dir "$OUTPUT_DIR" \
            --experiment_name naive_rag_turn \
            --top_k "$TOP_K"
        ;;
    
    "lme_sota")
        echo "執行 LME_SOTA (User Fact Extraction, Zero-shot)..."
        python src/simulation/run_online_simulation.py \
            --data_path "$DATA_PATH" \
            --method lme_sota \
            --embedding_model "$EMBEDDING_MODEL" \
            --llm_model "$LLM_MODEL" \
            --judge_model "$JUDGE_MODEL" \
            --output_dir "$OUTPUT_DIR" \
            --experiment_name lme_sota_zeroshot \
            --top_k "$TOP_K"
        ;;
    
    "lme_sota_icl")
        echo "執行 LME_SOTA (User Fact Extraction, with ICL)..."
        python src/simulation/run_online_simulation.py \
            --data_path "$DATA_PATH" \
            --method lme_sota \
            --use_icl \
            --embedding_model "$EMBEDDING_MODEL" \
            --llm_model "$LLM_MODEL" \
            --judge_model "$JUDGE_MODEL" \
            --output_dir "$OUTPUT_DIR" \
            --experiment_name lme_sota_icl \
            --top_k "$TOP_K"
        ;;
    
    "test")
        echo "執行快速測試（5個問題）..."
        python src/simulation/run_online_simulation.py \
            --data_path "$DATA_PATH" \
            --method naive_rag \
            --chunk_by session \
            --embedding_model "$EMBEDDING_MODEL" \
            --llm_model "$LLM_MODEL" \
            --judge_model "$JUDGE_MODEL" \
            --output_dir "$OUTPUT_DIR" \
            --experiment_name test_run \
            --top_k "$TOP_K" \
            --max_questions 5
        ;;
    
    *)
        echo "錯誤: 未知的方法: $METHOD"
        echo "請執行 '$0' 查看可用方法"
        exit 1
        ;;
esac

echo ""
echo "=========================================="
echo "執行完成！"
echo "=========================================="
echo "結果已儲存至: $OUTPUT_DIR"
echo ""
echo "查看結果:"
echo "  ls -lh $OUTPUT_DIR/"
echo ""


