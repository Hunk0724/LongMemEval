#!/usr/bin/env bash

# ============================================
# LongMemEval 資源準備腳本
# 下載和準備實驗所需的所有資源
# ============================================

set -e

export HOME_DIR=/home/yhchiang/LongMemEval
cd ${HOME_DIR}

# 顏色輸出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

echo_step() {
    echo -e "${BLUE}[STEP]${NC} $1"
}

echo_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

echo_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# ============================================
# 檢查需要什麼資源
# ============================================

check_requirements() {
    echo_step "=========================================="
    echo_step "檢查實驗需求"
    echo_step "=========================================="
    echo ""
    
    echo_info "您的實驗配置："
    echo "  - 檢索器: Stella (密集檢索)"
    echo "  - 生成模型: Ollama llama3.1:8b-128k"
    echo "  - 數據集: LongMemEval Oracle"
    echo ""
    
    echo_info "需要準備的資源："
    echo ""
    echo "1. 數據集 (必需)"
    echo "   - longmemeval_oracle.json"
    echo ""
    echo "2. Stella 檢索模型 (如果使用 Stella)"
    echo "   - dunzhang/stella_en_1.5B_v5 (約 3GB)"
    echo ""
    echo "3. Index Expansion 緩存 (可選，提升效果)"
    echo "   - session-keyphrase"
    echo "   - session-userfact"
    echo "   - session-summ"
    echo ""
    echo "4. Ollama 模型 (必需)"
    echo "   - llama3.1:8b-128k"
    echo ""
}

# ============================================
# 1. 下載數據集
# ============================================

download_dataset() {
    echo_step "=========================================="
    echo_step "步驟 1: 下載數據集"
    echo_step "=========================================="
    
    mkdir -p ${HOME_DIR}/data
    cd ${HOME_DIR}/data
    
    # Oracle 數據集（必需）
    if [ -f "longmemeval_oracle.json" ]; then
        echo_info "✓ longmemeval_oracle.json 已存在"
    else
        echo_info "下載 longmemeval_oracle.json..."
        wget https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned/resolve/main/longmemeval_oracle.json
        echo_info "✓ 下載完成"
    fi
    
    # 其他數據集（可選）
    echo ""
    read -p "是否下載其他數據集？(longmemeval_s, longmemeval_m) [y/N] " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        if [ ! -f "longmemeval_s_cleaned.json" ]; then
            echo_info "下載 longmemeval_s_cleaned.json..."
            wget https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned/resolve/main/longmemeval_s_cleaned.json
        fi
        
        if [ ! -f "longmemeval_m_cleaned.json" ]; then
            echo_info "下載 longmemeval_m_cleaned.json..."
            wget https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned/resolve/main/longmemeval_m_cleaned.json
        fi
    fi
    
    echo_info "數據集準備完成"
    echo ""
}

# ============================================
# 2. 準備 Stella 模型
# ============================================

prepare_stella() {
    echo_step "=========================================="
    echo_step "步驟 2: 準備 Stella 檢索模型"
    echo_step "=========================================="
    
    echo_info "Stella 是論文中效果最好的檢索器"
    echo_info "模型大小: 約 3GB"
    echo ""
    
    read -p "是否下載 Stella 模型？[Y/n] " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Nn]$ ]]; then
        mkdir -p ${HOME_DIR}/model_cache
        cd ${HOME_DIR}/model_cache
        
        if [ -d "dunzhang_stella_en_1.5B_v5" ]; then
            echo_info "✓ Stella 模型已存在"
        else
            echo_info "下載 Stella 模型..."
            echo_info "這可能需要幾分鐘..."
            
            # 使用 Python 下載（更可靠）
            python3 << 'EOF'
from huggingface_hub import snapshot_download
import os

cache_dir = "/home/yhchiang/LongMemEval/model_cache"
model_name = "dunzhang/stella_en_1.5B_v5"

print(f"下載 {model_name}...")
local_dir = os.path.join(cache_dir, "dunzhang_stella_en_1.5B_v5")

try:
    snapshot_download(
        repo_id=model_name,
        local_dir=local_dir,
        local_dir_use_symlinks=False
    )
    print(f"✓ 模型已下載到: {local_dir}")
except Exception as e:
    print(f"下載失敗: {e}")
    print("請手動下載或使用 BM25 檢索器")
EOF
            
            if [ -d "dunzhang_stella_en_1.5B_v5" ]; then
                echo_info "✓ Stella 模型下載完成"
            else
                echo_warning "Stella 模型下載失敗"
                echo_warning "您可以使用 BM25 檢索器（不需要下載模型）"
            fi
        fi
    else
        echo_warning "跳過 Stella 模型下載"
        echo_info "建議：使用 BM25 檢索器（不需要 GPU 和模型下載）"
        echo_info "修改 run_best_rag_experiments.sh 中的 RETRIEVER=\"flat-bm25\""
    fi
    
    echo ""
}

# ============================================
# 3. 下載 Index Expansion 緩存（可選）
# ============================================

download_index_expansion() {
    echo_step "=========================================="
    echo_step "步驟 3: Index Expansion 緩存（可選）"
    echo_step "=========================================="
    
    echo_info "Index Expansion 可以提升檢索效果 3-5%"
    echo_info "但需要下載預生成的緩存文件（約 100MB）"
    echo ""
    
    read -p "是否下載 Index Expansion 緩存？[y/N] " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        mkdir -p ${HOME_DIR}/index_expansion_logs
        cd ${HOME_DIR}/index_expansion_logs
        
        echo_info "下載 Index Expansion 緩存..."
        echo_warning "注意：這需要從 Google Drive 手動下載"
        echo ""
        echo "請訪問以下連結下載："
        echo "  https://drive.google.com/file/d/1Y6vImnr_WQZXv4bKzpqPdHMbyoat8b_P/view?usp=sharing"
        echo ""
        echo "下載後，請解壓到："
        echo "  ${HOME_DIR}/index_expansion_logs/"
        echo ""
        read -p "按 Enter 繼續（下載完成後）..."
        
        # 檢查文件
        if ls *_cache.json 1> /dev/null 2>&1; then
            echo_info "✓ 找到 Index Expansion 緩存文件："
            ls -lh *_cache.json
        else
            echo_warning "未找到緩存文件"
            echo_info "沒關係，可以不使用 Index Expansion"
        fi
    else
        echo_info "跳過 Index Expansion 緩存"
        echo_info "實驗仍然可以運行，只是效果可能略低"
    fi
    
    echo ""
}

# ============================================
# 4. 準備 Ollama 模型
# ============================================

prepare_ollama() {
    echo_step "=========================================="
    echo_step "步驟 4: 準備 Ollama 模型"
    echo_step "=========================================="
    
    # 檢查 Ollama 是否安裝
    if ! command -v ollama &> /dev/null; then
        echo_error "Ollama 未安裝"
        echo_info "請先安裝 Ollama:"
        echo "  curl -fsSL https://ollama.com/install.sh | sh"
        exit 1
    fi
    echo_info "✓ Ollama 已安裝"
    
    # 檢查模型
    if ollama list | grep -q "llama3.1:8b-128k"; then
        echo_info "✓ llama3.1:8b-128k 已存在"
    else
        echo_info "拉取 llama3.1:8b-128k 模型..."
        echo_info "模型大小: 約 4.9GB"
        ollama pull llama3.1:8b-128k
        echo_info "✓ 模型拉取完成"
    fi
    
    # 檢查 Ollama 服務
    echo ""
    echo_info "檢查 Ollama 服務..."
    if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
        echo_info "✓ Ollama 服務運行中"
    else
        echo_warning "Ollama 服務未運行"
        echo_info "啟動 Ollama 服務..."
        echo_info "請在另一個終端運行: ollama serve"
        echo ""
        read -p "按 Enter 繼續（確保 Ollama 已運行）..."
    fi
    
    echo ""
}

# ============================================
# 5. 檢查 Python 依賴
# ============================================

check_python_deps() {
    echo_step "=========================================="
    echo_step "步驟 5: 檢查 Python 依賴"
    echo_step "=========================================="
    
    echo_info "檢查必需的 Python 包..."
    
    python3 << 'EOF'
import sys

required_packages = {
    'torch': 'PyTorch',
    'transformers': 'Transformers',
    'sentence_transformers': 'Sentence Transformers',
    'rank_bm25': 'BM25',
    'tqdm': 'tqdm',
    'numpy': 'NumPy',
}

missing = []
for package, name in required_packages.items():
    try:
        __import__(package)
        print(f"✓ {name}")
    except ImportError:
        print(f"✗ {name} (缺失)")
        missing.append(package)

if missing:
    print(f"\n缺少的包: {', '.join(missing)}")
    print("\n請安裝:")
    print(f"  pip install {' '.join(missing)}")
    sys.exit(1)
else:
    print("\n✓ 所有必需的包都已安裝")
EOF
    
    if [ $? -ne 0 ]; then
        echo_error "缺少必需的 Python 包"
        echo_info "安裝完整依賴:"
        echo "  pip install -r requirements-full.txt"
        exit 1
    fi
    
    echo ""
}

# ============================================
# 6. 生成配置總結
# ============================================

generate_summary() {
    echo_step "=========================================="
    echo_step "資源準備總結"
    echo_step "=========================================="
    
    SUMMARY_FILE="${HOME_DIR}/resources_summary.txt"
    
    cat > ${SUMMARY_FILE} << EOF
LongMemEval 資源準備總結
========================
日期: $(date)

1. 數據集
---------
EOF
    
    if [ -f "${HOME_DIR}/data/longmemeval_oracle.json" ]; then
        echo "✓ longmemeval_oracle.json" >> ${SUMMARY_FILE}
        du -h ${HOME_DIR}/data/longmemeval_oracle.json >> ${SUMMARY_FILE}
    else
        echo "✗ longmemeval_oracle.json (缺失)" >> ${SUMMARY_FILE}
    fi
    
    cat >> ${SUMMARY_FILE} << EOF

2. 檢索模型
-----------
EOF
    
    if [ -d "${HOME_DIR}/model_cache/dunzhang_stella_en_1.5B_v5" ]; then
        echo "✓ Stella 模型" >> ${SUMMARY_FILE}
        du -sh ${HOME_DIR}/model_cache/dunzhang_stella_en_1.5B_v5 >> ${SUMMARY_FILE}
    else
        echo "✗ Stella 模型 (未安裝，可使用 BM25)" >> ${SUMMARY_FILE}
    fi
    
    cat >> ${SUMMARY_FILE} << EOF

3. Index Expansion 緩存
------------------------
EOF
    
    if [ -d "${HOME_DIR}/index_expansion_logs" ] && ls ${HOME_DIR}/index_expansion_logs/*_cache.json 1> /dev/null 2>&1; then
        echo "✓ Index Expansion 緩存" >> ${SUMMARY_FILE}
        ls -lh ${HOME_DIR}/index_expansion_logs/*_cache.json >> ${SUMMARY_FILE}
    else
        echo "✗ Index Expansion 緩存 (未安裝，可選)" >> ${SUMMARY_FILE}
    fi
    
    cat >> ${SUMMARY_FILE} << EOF

4. Ollama 模型
--------------
EOF
    
    if ollama list | grep -q "llama3.1:8b-128k"; then
        echo "✓ llama3.1:8b-128k" >> ${SUMMARY_FILE}
        ollama list | grep "llama3.1:8b-128k" >> ${SUMMARY_FILE}
    else
        echo "✗ llama3.1:8b-128k (缺失)" >> ${SUMMARY_FILE}
    fi
    
    cat >> ${SUMMARY_FILE} << EOF

5. 推薦配置
-----------
EOF
    
    if [ -d "${HOME_DIR}/model_cache/dunzhang_stella_en_1.5B_v5" ]; then
        cat >> ${SUMMARY_FILE} << EOF
使用 Stella 檢索器（效果最好）:
  RETRIEVER="flat-stella"
  需要: GPU
EOF
    else
        cat >> ${SUMMARY_FILE} << EOF
使用 BM25 檢索器（不需要 GPU）:
  RETRIEVER="flat-bm25"
  需要: 無特殊要求
EOF
    fi
    
    cat >> ${SUMMARY_FILE} << EOF

6. 下一步
---------
運行實驗:
  ./run_best_rag_experiments.sh

或先測試檢索:
  ./demo_experiment.sh bm25

EOF
    
    echo_info "總結已保存到: ${SUMMARY_FILE}"
    echo ""
    cat ${SUMMARY_FILE}
}

# ============================================
# 主流程
# ============================================

main() {
    echo_info "=========================================="
    echo_info "LongMemEval 資源準備"
    echo_info "=========================================="
    echo ""
    
    # 檢查需求
    check_requirements
    
    # 下載資源
    download_dataset
    prepare_stella
    download_index_expansion
    prepare_ollama
    check_python_deps
    
    # 生成總結
    generate_summary
    
    echo_info "=========================================="
    echo_info "資源準備完成！"
    echo_info "=========================================="
    echo ""
    echo_info "現在可以運行實驗："
    echo "  ./run_best_rag_experiments.sh"
    echo ""
    echo_info "或先測試檢索："
    echo "  ./demo_experiment.sh bm25"
    echo ""
}

# 運行
main "$@"

