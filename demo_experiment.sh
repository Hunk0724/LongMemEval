#!/usr/bin/env bash

# ============================================
# LongMemEval 示範實驗腳本
# 這個腳本展示如何運行一個完整的實驗
# ============================================

set -e  # 遇到錯誤立即停止

# 設定路徑
export HOME_DIR=/home/yhchiang/LongMemEval
export PYTHONPATH=${PYTHONPATH}:${HOME_DIR}
cd ${HOME_DIR}

# 顏色輸出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

echo_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

echo_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# ============================================
# 檢查環境
# ============================================

check_environment() {
    echo_info "檢查環境設置..."
    
    # 檢查數據文件
    if [ ! -f "data/longmemeval_oracle.json" ]; then
        echo_error "找不到數據文件: data/longmemeval_oracle.json"
        echo_info "請先下載數據："
        echo "  mkdir -p data"
        echo "  cd data"
        echo "  wget https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned/resolve/main/longmemeval_oracle.json"
        exit 1
    fi
    
    # 檢查 Python 環境
    if ! python -c "import torch" 2>/dev/null; then
        echo_warning "PyTorch 未安裝，某些功能可能無法使用"
    fi
    
    echo_info "環境檢查完成"
}

# ============================================
# 實驗 1: BM25 檢索（最簡單，不需要 GPU）
# ============================================

run_bm25_retrieval() {
    echo_info "=========================================="
    echo_info "實驗 1: BM25 檢索"
    echo_info "=========================================="
    echo_info "說明: 使用 BM25 算法進行稀疏檢索"
    echo_info "優點: 不需要 GPU，速度快"
    echo_info "缺點: 效果不如密集檢索"
    echo ""
    
    cd ${HOME_DIR}/src/retrieval
    
    # Session 級別檢索
    echo_info "運行 BM25 session 級別檢索..."
    bash run_retrieval.sh \
        ${HOME_DIR}/data/longmemeval_oracle.json \
        flat-bm25 \
        session
    
    echo_info "檢索完成！結果保存在: ${HOME_DIR}/retrieval_logs/flat-bm25/session/"
    
    # 評估檢索結果
    echo_info "評估檢索結果..."
    cd ${HOME_DIR}/src/evaluation
    
    RETRIEVAL_LOG=$(ls -t ${HOME_DIR}/retrieval_logs/flat-bm25/session/longmemeval_oracle.json_retrievallog_* 2>/dev/null | head -1)
    if [ -z "${RETRIEVAL_LOG}" ]; then
        RETRIEVAL_LOG=$(ls -t ${HOME_DIR}/retrieval_logs/flat-bm25/session/*.jsonl 2>/dev/null | head -1)
    fi
    
    if [ -n "${RETRIEVAL_LOG}" ]; then
        echo_info "評估文件: ${RETRIEVAL_LOG}"
        python3 print_retrieval_metrics.py ${RETRIEVAL_LOG}
    else
        echo_warning "找不到檢索結果文件"
    fi
    
    echo_info "實驗 1 完成！"
    echo ""
}

# ============================================
# 實驗 2: 密集檢索（需要 GPU）
# ============================================

run_dense_retrieval() {
    echo_info "=========================================="
    echo_info "實驗 2: 密集檢索"
    echo_info "=========================================="
    echo_info "說明: 使用神經網絡模型進行密集檢索"
    echo_info "需要: GPU"
    echo ""
    
    # 檢查 GPU
    if ! command -v nvidia-smi &> /dev/null; then
        echo_warning "未檢測到 NVIDIA GPU，跳過密集檢索實驗"
        return
    fi
    
    cd ${HOME_DIR}/src/retrieval
    
    # 選擇檢索器
    RETRIEVER=${1:-"flat-contriever"}  # 默認使用 contriever
    
    echo_info "使用檢索器: ${RETRIEVER}"
    echo_info "運行檢索..."
    
    bash run_retrieval.sh \
        ${HOME_DIR}/data/longmemeval_oracle.json \
        ${RETRIEVER} \
        session
    
    echo_info "檢索完成！結果保存在: ${HOME_DIR}/retrieval_logs/${RETRIEVER}/session/"
    
    # 評估檢索結果
    echo_info "評估檢索結果..."
    cd ${HOME_DIR}/src/evaluation
    
    RETRIEVAL_LOG=$(ls -t ${HOME_DIR}/retrieval_logs/${RETRIEVER}/session/longmemeval_oracle.json_retrievallog_* 2>/dev/null | head -1)
    if [ -z "${RETRIEVAL_LOG}" ]; then
        RETRIEVAL_LOG=$(ls -t ${HOME_DIR}/retrieval_logs/${RETRIEVER}/session/*.jsonl 2>/dev/null | head -1)
    fi
    
    if [ -n "${RETRIEVAL_LOG}" ]; then
        echo_info "評估文件: ${RETRIEVAL_LOG}"
        python3 print_retrieval_metrics.py ${RETRIEVAL_LOG}
    else
        echo_warning "找不到檢索結果文件"
    fi
    
    echo_info "實驗 2 完成！"
    echo ""
}

# ============================================
# 實驗 3: RAG 生成（需要 OpenAI API Key）
# ============================================

run_rag_generation() {
    echo_info "=========================================="
    echo_info "實驗 3: RAG 生成"
    echo_info "=========================================="
    echo_info "說明: 使用檢索結果進行問答生成"
    echo_info "需要: OpenAI API Key"
    echo ""
    
    # 檢查 API Key
    if [ -z "${OPENAI_API_KEY}" ]; then
        echo_error "未設置 OPENAI_API_KEY 環境變量"
        echo_info "請先設置："
        echo "  export OPENAI_API_KEY=your_api_key"
        return 1
    fi
    
    # 找到最新的檢索結果
    RETRIEVER=${1:-"flat-bm25"}
    RETRIEVAL_LOG=$(ls -t ${HOME_DIR}/retrieval_logs/${RETRIEVER}/session/longmemeval_oracle.json_retrievallog_* 2>/dev/null | head -1)
    if [ -z "${RETRIEVAL_LOG}" ]; then
        RETRIEVAL_LOG=$(ls -t ${HOME_DIR}/retrieval_logs/${RETRIEVER}/session/*.jsonl 2>/dev/null | head -1)
    fi
    
    if [ ! -f "${RETRIEVAL_LOG}" ]; then
        echo_error "找不到檢索結果文件"
        echo_info "請先運行檢索實驗"
        return 1
    fi
    
    echo_info "使用檢索結果: ${RETRIEVAL_LOG}"
    
    cd ${HOME_DIR}/src/generation
    
    # 設置 OpenAI API Key
    # 需要修改 run_generation.sh 中的 API Key 設置
    echo_warning "請確保已在 run_generation.sh 中設置了 OPENAI_API_KEY"
    
    echo_info "運行 RAG 生成..."
    bash run_generation.sh \
        ${RETRIEVAL_LOG} \
        gpt-4o \
        ${RETRIEVER}-session \
        50 \
        json \
        false \
        con
    
    echo_info "生成完成！結果保存在: ${HOME_DIR}/generation_logs/${RETRIEVER}-session/gpt-4o/con/"
    
    # 評估生成結果
    echo_info "評估生成結果..."
    cd ${HOME_DIR}/src/evaluation
    
    HYPOTHESIS_FILE=$(ls -t ${HOME_DIR}/generation_logs/${RETRIEVER}-session/gpt-4o/con/*.jsonl | head -1)
    
    if [ -f "${HYPOTHESIS_FILE}" ]; then
        python3 evaluate_qa.py \
            gpt-4o \
            ${HYPOTHESIS_FILE} \
            ${HOME_DIR}/data/longmemeval_oracle.json
        
        python3 print_qa_metrics.py \
            gpt-4o \
            ${HYPOTHESIS_FILE}.log \
            ${HOME_DIR}/data/longmemeval_oracle.json
    fi
    
    echo_info "實驗 3 完成！"
    echo ""
}

# ============================================
# 實驗 4: 長上下文生成（需要 OpenAI API Key）
# ============================================

run_longcontext_generation() {
    echo_info "=========================================="
    echo_info "實驗 4: 長上下文生成"
    echo_info "=========================================="
    echo_info "說明: 將所有對話歷史一次性輸入模型"
    echo_info "需要: OpenAI API Key 或本地長上下文模型"
    echo ""
    
    if [ -z "${OPENAI_API_KEY}" ]; then
        echo_error "未設置 OPENAI_API_KEY 環境變量"
        return 1
    fi
    
    cd ${HOME_DIR}/src/generation
    
    echo_info "運行長上下文生成..."
    bash run_generation.sh \
        ${HOME_DIR}/data/longmemeval_oracle.json \
        gpt-4o \
        full-history-session \
        1000 \
        json \
        false \
        con
    
    echo_info "生成完成！"
    
    # 評估結果
    cd ${HOME_DIR}/src/evaluation
    HYPOTHESIS_FILE=$(ls -t ${HOME_DIR}/generation_logs/full-history-session/gpt-4o/con/*.jsonl | head -1)
    
    if [ -f "${HYPOTHESIS_FILE}" ]; then
        python3 evaluate_qa.py \
            gpt-4o \
            ${HYPOTHESIS_FILE} \
            ${HOME_DIR}/data/longmemeval_oracle.json
        
        python3 print_qa_metrics.py \
            gpt-4o \
            ${HYPOTHESIS_FILE}.log \
            ${HOME_DIR}/data/longmemeval_oracle.json
    fi
    
    echo_info "實驗 4 完成！"
    echo ""
}

# ============================================
# 實驗 5: 不同檢索粒度比較
# ============================================

compare_granularity() {
    echo_info "=========================================="
    echo_info "實驗 5: 比較不同檢索粒度"
    echo_info "=========================================="
    echo_info "說明: 比較 session 級別和 turn 級別檢索"
    echo ""
    
    cd ${HOME_DIR}/src/retrieval
    
    # Session 級別
    echo_info "運行 session 級別檢索..."
    bash run_retrieval.sh \
        ${HOME_DIR}/data/longmemeval_oracle.json \
        flat-bm25 \
        session
    
    # Turn 級別
    echo_info "運行 turn 級別檢索..."
    bash run_retrieval.sh \
        ${HOME_DIR}/data/longmemeval_oracle.json \
        flat-bm25 \
        turn
    
    # 比較結果
    echo_info "比較結果..."
    cd ${HOME_DIR}/src/evaluation
    
    echo_info "Session 級別結果："
    SESSION_LOG=$(ls -t ${HOME_DIR}/retrieval_logs/flat-bm25/session/longmemeval_oracle.json_retrievallog_* 2>/dev/null | head -1)
    if [ -n "${SESSION_LOG}" ]; then
        python3 print_retrieval_metrics.py ${SESSION_LOG}
    else
        echo_warning "找不到 session 級別檢索結果"
    fi
    
    echo ""
    echo_info "Turn 級別結果："
    TURN_LOG=$(ls -t ${HOME_DIR}/retrieval_logs/flat-bm25/turn/longmemeval_oracle.json_retrievallog_* 2>/dev/null | head -1)
    if [ -n "${TURN_LOG}" ]; then
        python3 print_retrieval_metrics.py ${TURN_LOG}
    else
        echo_warning "找不到 turn 級別檢索結果"
    fi
    
    echo_info "實驗 5 完成！"
    echo ""
}

# ============================================
# 實驗 6: 分析數據集
# ============================================

analyze_dataset() {
    echo_info "=========================================="
    echo_info "實驗 6: 分析數據集"
    echo_info "=========================================="
    echo ""
    
    python3 << 'EOF'
import json
from collections import Counter

# 讀取數據
data = json.load(open('/home/yhchiang/LongMemEval/data/longmemeval_oracle.json'))

print(f"總問題數: {len(data)}")
print()

# 統計問題類型
question_types = Counter([item['question_type'] for item in data])
print("問題類型分布:")
for qtype, count in question_types.most_common():
    print(f"  {qtype}: {count} ({count/len(data)*100:.1f}%)")
print()

# 統計對話歷史長度
session_counts = [len(item['haystack_sessions']) for item in data]
print(f"平均 session 數: {sum(session_counts)/len(session_counts):.1f}")
print(f"最少 session 數: {min(session_counts)}")
print(f"最多 session 數: {max(session_counts)}")
print()

# 統計 turn 數量
turn_counts = []
for item in data:
    total_turns = sum(len(session) for session in item['haystack_sessions'])
    turn_counts.append(total_turns)

print(f"平均 turn 數: {sum(turn_counts)/len(turn_counts):.1f}")
print(f"最少 turn 數: {min(turn_counts)}")
print(f"最多 turn 數: {max(turn_counts)}")
print()

# 統計答案 session 數量
answer_session_counts = [len(item['answer_session_ids']) for item in data]
print(f"平均答案 session 數: {sum(answer_session_counts)/len(answer_session_counts):.1f}")
print(f"最少答案 session 數: {min(answer_session_counts)}")
print(f"最多答案 session 數: {max(answer_session_counts)}")

EOF
    
    echo_info "實驗 6 完成！"
    echo ""
}

# ============================================
# 主菜單
# ============================================

show_menu() {
    echo ""
    echo "=========================================="
    echo "LongMemEval 示範實驗"
    echo "=========================================="
    echo ""
    echo "可用實驗："
    echo "  1) 檢查環境"
    echo "  2) BM25 檢索（最簡單，推薦先運行）"
    echo "  3) 密集檢索（需要 GPU）"
    echo "  4) RAG 生成（需要 OpenAI API Key）"
    echo "  5) 長上下文生成（需要 OpenAI API Key）"
    echo "  6) 比較不同檢索粒度"
    echo "  7) 分析數據集"
    echo "  8) 運行所有實驗（不包括需要 API Key 的）"
    echo "  0) 退出"
    echo ""
}

run_all_basic() {
    echo_info "運行所有基礎實驗..."
    check_environment
    run_bm25_retrieval
    compare_granularity
    analyze_dataset
    echo_info "所有基礎實驗完成！"
}

# ============================================
# 主程序
# ============================================

main() {
    if [ $# -eq 0 ]; then
        # 互動模式
        while true; do
            show_menu
            read -p "請選擇實驗 (0-8): " choice
            
            case $choice in
                1) check_environment ;;
                2) run_bm25_retrieval ;;
                3) run_dense_retrieval ;;
                4) run_rag_generation ;;
                5) run_longcontext_generation ;;
                6) compare_granularity ;;
                7) analyze_dataset ;;
                8) run_all_basic ;;
                0) echo_info "退出"; exit 0 ;;
                *) echo_error "無效選擇" ;;
            esac
            
            read -p "按 Enter 繼續..."
        done
    else
        # 命令行模式
        case $1 in
            check) check_environment ;;
            bm25) run_bm25_retrieval ;;
            dense) run_dense_retrieval $2 ;;
            rag) run_rag_generation $2 ;;
            longcontext) run_longcontext_generation ;;
            compare) compare_granularity ;;
            analyze) analyze_dataset ;;
            all) run_all_basic ;;
            *)
                echo "用法: $0 [命令]"
                echo ""
                echo "可用命令:"
                echo "  check       - 檢查環境"
                echo "  bm25        - BM25 檢索"
                echo "  dense [retriever] - 密集檢索"
                echo "  rag [retriever]   - RAG 生成"
                echo "  longcontext - 長上下文生成"
                echo "  compare     - 比較檢索粒度"
                echo "  analyze     - 分析數據集"
                echo "  all         - 運行所有基礎實驗"
                echo ""
                echo "或不帶參數運行以進入互動模式"
                exit 1
                ;;
        esac
    fi
}

# 運行主程序
main "$@"

