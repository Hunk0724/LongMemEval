#!/usr/bin/env bash

# ============================================
# Docker GPU Retrieval Script for Blackwell (GB10)
# ============================================

# --- 載入 .env 變數 ---
if [ -f .env ]; then
    export $(grep -v '^#' .env | xargs)
    echo "Successfully loaded HF_TOKEN from .env"
else
    echo "Warning: .env file not found. Make sure HF_TOKEN is set in your environment."
fi

# Default arguments
GPU=${GPU:-"all"}
DOCKER_IMAGE="vllm/vllm-gb10-cuda13:latest"

# Pass all arguments to the internal python script
SCRIPT_ARGS="$@"

echo "=================================================="
echo "Running Retrieval via Docker (GPU Optimized)"
echo "Image:       $DOCKER_IMAGE"
echo "Arguments:   $SCRIPT_ARGS"
echo "=================================================="

# Define the command to run inside Docker
DOCKER_CMD="
pip install rank_bm25 nltk 'numpy<2.0' > /dev/null 2>&1 && \
export PYTHONPATH=\$PYTHONPATH:/workspace/LongMemEval && \
python3 LongMemEval/src/retrieval/run_retrieval.py $SCRIPT_ARGS
"

# Run Docker Container
# 使用 ${HF_TOKEN} 引用剛載入的變數
sudo docker run --rm --runtime nvidia --gpus "$GPU" \
    -v $(pwd):/workspace \
    -v ~/.cache/huggingface:/root/.cache/huggingface \
    -v /usr/local/cuda-13.0:/usr/local/cuda-13:ro \
    --env "HF_TOKEN=${HF_TOKEN}" \
    --env "TRITON_PTXAS_PATH=/usr/local/cuda-13/bin/ptxas" \
    --env "LD_LIBRARY_PATH=/usr/local/cuda-13/lib64:$LD_LIBRARY_PATH" \
    --workdir /workspace \
    --entrypoint /bin/bash \
    "$DOCKER_IMAGE" \
    -c "$DOCKER_CMD"