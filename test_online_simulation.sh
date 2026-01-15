#!/bin/bash
# 測試 Online Simulation 各個組件
# 用法: ./test_online_simulation.sh

set -e

echo "=========================================="
echo "測試 LongMemEval Online Simulation 組件"
echo "=========================================="
echo ""

# 設定路徑
PROJECT_ROOT="/home/yhchiang/LongMemEval"
cd "$PROJECT_ROOT"

# 測試 1: OnlineSessionLoader
echo ">>> 測試 1/4: OnlineSessionLoader"
echo "正在測試 Session Loader..."
python src/simulation/online_session_loader.py data/longmemeval_oracle.json
echo "✓ OnlineSessionLoader 測試通過"
echo ""

# 測試 2: ProbingTrigger
echo ">>> 測試 2/4: ProbingTrigger"
echo "正在測試 Probing Trigger..."
python src/simulation/probing_trigger.py
echo "✓ ProbingTrigger 測試通過"
echo ""

# 測試 3: MetricsLogger
echo ">>> 測試 3/4: MetricsLogger"
echo "正在測試 Metrics Logger..."
python src/simulation/metrics_logger.py
echo "✓ MetricsLogger 測試通過"
echo ""

# 測試 4: MemoryAgent
echo ">>> 測試 4/4: MemoryAgent"
echo "正在測試 Memory Agent (這可能需要一些時間，會下載 embedding 模型)..."
python src/simulation/memory_agent.py
echo "✓ MemoryAgent 測試通過"
echo ""

echo "=========================================="
echo "所有組件測試通過！"
echo "=========================================="
echo ""
echo "接下來可以執行完整的模擬測試:"
echo "  ./run_online_simulation.sh test"
echo ""


