# LongMemEval Online Simulation - 快速入門指南

## 📋 專案概述

這個實作將 LongMemEval (LME) 從靜態評估轉換為 **Online / Streaming** 評估場景，用於評估記憶系統在真實對話流中的表現。

### 核心目標

1. **模擬真實對話流**: 按照時間順序逐步接收 Sessions
2. **評估寫入成本**: 測量每個 Session 的 Adaptation 延遲與 Token 消耗
3. **評估即時可用性**: 在適當時機觸發 QA 評估，檢驗系統的 Freshness

## 🏗️ 架構組件

### 1. OnlineSessionLoader (資料載入器)
- 讀取 LME JSON 檔案
- 按時間順序逐個 yield Sessions
- 提供完整的 metadata（問題類型、證據 Session IDs 等）

### 2. ProbingTrigger (動態觸發器)
- 根據問題類型判斷何時觸發 QA 評估
- 支援不同觸發策略:
  - **Single/Multi-Session**: 遇到證據 Session 時立即觸發
  - **Knowledge-Update**: 舊證據、新證據分別觸發
  - **Temporal-Reasoning**: 僅在最後一個 Session 後觸發

### 3. MemoryAgent (記憶代理)
實作兩種 Baseline:

#### NaiveRAG (Baseline A)
- **observe()**: Session 切塊 → Embedding → 存入 List
- **answer()**: Cosine Similarity 檢索 → LLM 生成

#### LME_SOTA (Baseline B)
- **observe()**: LLM 提取 User Facts → Embedding → 存入
- **answer()**: 基於 Facts 檢索 → LLM 生成

### 4. MetricsLogger (指標記錄器)
- 記錄每步 Adaptation 成本（延遲、Token）
- 記錄每次 Inference 結果（準確率、延遲、Token）
- 輸出 CSV 和 JSON 格式的詳細記錄

## 🚀 安裝與設定

### 步驟 1: 安裝依賴

```bash
cd /home/yhchiang/LongMemEval
pip install -r src/simulation/requirements.txt
```

主要依賴:
- `sentence-transformers`: Embedding 模型
- `scikit-learn`: 相似度計算
- `openai`: LLM API
- `backoff`: API 重試機制

### 步驟 2: 設定 API Key

```bash
export OPENAI_API_KEY="your-openai-api-key"
```

或在執行時使用 `--llm_api_key` 參數。

### 步驟 3: 驗證組件

```bash
# 執行所有組件測試
./test_online_simulation.sh
```

## 💡 使用範例

### 範例 1: 快速測試（5個問題）

```bash
./run_online_simulation.sh test
```

### 範例 2: 執行 NaiveRAG Baseline

```bash
./run_online_simulation.sh naive_rag
```

### 範例 3: 執行 LME_SOTA Baseline (with ICL)

```bash
./run_online_simulation.sh lme_sota_icl
```

### 範例 4: 自訂配置

```bash
python src/simulation/run_online_simulation.py \
  --data_path data/longmemeval_oracle.json \
  --method naive_rag \
  --chunk_by session \
  --embedding_model all-MiniLM-L6-v2 \
  --llm_model gpt-4o-mini \
  --judge_model gpt-4o \
  --output_dir ./simulation_logs \
  --experiment_name my_experiment \
  --top_k 5 \
  --max_questions 10
```

### 範例 5: 只處理特定問題類型

```bash
# 只處理 single_hop 問題
python src/simulation/run_online_simulation.py \
  --data_path data/longmemeval_oracle.json \
  --method naive_rag \
  --question_type single_hop \
  --experiment_name single_hop_only

# 只處理 temporal-reasoning 問題
python src/simulation/run_online_simulation.py \
  --data_path data/longmemeval_oracle.json \
  --method lme_sota \
  --question_type temporal-reasoning \
  --experiment_name temporal_reasoning_test
```

## 📊 查看結果

執行完成後，在 `simulation_logs/` 目錄中會產生:

1. **Adaptation 記錄**: `{experiment_name}_adaptation_{timestamp}.csv/json`
   - 每個 Session 的寫入成本

2. **Inference 記錄**: `{experiment_name}_inference_{timestamp}.csv/json`
   - 每次 QA 評估的結果

3. **統計摘要**: `{experiment_name}_summary_{timestamp}.json`
   - 總體性能指標

### 查看統計摘要

```bash
# 找到最新的 summary 檔案
latest_summary=$(ls -t simulation_logs/*_summary_*.json | head -1)

# 顯示摘要
cat $latest_summary | python -m json.tool
```

### 使用 Python 分析結果

```python
import pandas as pd
import json

# 讀取 Adaptation 記錄
df_adapt = pd.read_csv('simulation_logs/xxx_adaptation_xxx.csv')
print(f"平均 Adaptation 延遲: {df_adapt['adaptation_latency'].mean():.2f}s")
print(f"總 Adaptation Tokens: {df_adapt['adaptation_tokens'].sum()}")

# 讀取 Inference 記錄
df_infer = pd.read_csv('simulation_logs/xxx_inference_xxx.csv')
print(f"平均準確率: {df_infer['accuracy'].mean():.4f}")
print(f"平均 Inference 延遲: {df_infer['inference_latency'].mean():.2f}s")

# 按問題類型分組
by_type = df_infer.groupby('trigger_reason')['accuracy'].mean()
print("\n按觸發類型的準確率:")
print(by_type)
```

## 🎯 對比實驗建議

### 實驗 1: NaiveRAG vs LME_SOTA

```bash
# 執行 NaiveRAG
./run_online_simulation.sh naive_rag

# 執行 LME_SOTA
./run_online_simulation.sh lme_sota_icl

# 對比結果
python -c "
import json
import glob

summaries = glob.glob('simulation_logs/*_summary_*.json')
for f in sorted(summaries)[-2:]:
    with open(f) as fp:
        data = json.load(fp)
        print(f\"\n{data['experiment_name']}:\")
        print(f\"  Avg Accuracy: {data['inference']['avg_accuracy']:.4f}\")
        print(f\"  Avg Adaptation Time: {data['adaptation']['avg_time_per_step']:.2f}s\")
        print(f\"  Avg Inference Time: {data['inference']['avg_time_per_inference']:.2f}s\")
"
```

### 實驗 2: 不同切塊粒度 (NaiveRAG)

```bash
# Session-level chunking
python src/simulation/run_online_simulation.py \
  --data_path data/longmemeval_oracle.json \
  --method naive_rag \
  --chunk_by session \
  --experiment_name naive_rag_session

# Turn-level chunking
python src/simulation/run_online_simulation.py \
  --data_path data/longmemeval_oracle.json \
  --method naive_rag \
  --chunk_by turn \
  --experiment_name naive_rag_turn
```

### 實驗 3: 不同問題類型的表現

```bash
#!/bin/bash
for qtype in single_hop two_hop temporal-reasoning knowledge_update multi_session_synthesis; do
  echo "處理問題類型: $qtype"
  python src/simulation/run_online_simulation.py \
    --data_path data/longmemeval_oracle.json \
    --method naive_rag \
    --question_type $qtype \
    --experiment_name naive_rag_${qtype}
done
```

## 🔧 進階配置

### 使用本地 LLM (例如 Ollama)

```bash
# 啟動 Ollama 服務
ollama serve

# 使用本地模型
python src/simulation/run_online_simulation.py \
  --data_path data/longmemeval_oracle.json \
  --method naive_rag \
  --llm_model llama3.1:8b \
  --llm_base_url http://localhost:11434/v1 \
  --llm_api_key "dummy"
```

### 自訂 Embedding 模型

```bash
# 使用更大的 Embedding 模型
python src/simulation/run_online_simulation.py \
  --data_path data/longmemeval_oracle.json \
  --method naive_rag \
  --embedding_model sentence-transformers/all-mpnet-base-v2
```

### 調整檢索參數

```bash
# 增加 Top-K
python src/simulation/run_online_simulation.py \
  --data_path data/longmemeval_oracle.json \
  --method naive_rag \
  --top_k 10
```

## 🐛 常見問題

### Q1: 執行時報錯 "OPENAI_API_KEY not found"

**解決方案**:
```bash
export OPENAI_API_KEY="your-key"
# 或
python src/simulation/run_online_simulation.py --llm_api_key "your-key" ...
```

### Q2: Sentence Transformers 下載模型失敗

**解決方案**:
```python
# 手動預先下載模型
from sentence_transformers import SentenceTransformer
model = SentenceTransformer('all-MiniLM-L6-v2')
```

### Q3: 記憶體不足

**解決方案**:
- 使用較小的 Embedding 模型 (例如 `all-MiniLM-L6-v2`)
- 限制問題數量: `--max_questions 10`
- 分批處理不同問題類型

### Q4: 執行速度太慢

**優化建議**:
- 使用更快的 LLM (例如 `gpt-4o-mini` 而非 `gpt-4o`)
- 使用本地 Embedding 模型（避免 API 呼叫）
- 減少 Top-K 數量

## 📁 檔案結構

```
LongMemEval/
├── src/simulation/
│   ├── __init__.py                  # 套件初始化
│   ├── online_session_loader.py     # Session 載入器
│   ├── probing_trigger.py           # 動態觸發器
│   ├── memory_agent.py              # 記憶代理 (NaiveRAG, LME_SOTA)
│   ├── metrics_logger.py            # 指標記錄器
│   ├── run_online_simulation.py     # 主程式
│   ├── README.md                    # 英文說明文件
│   └── requirements.txt             # 依賴套件
├── run_online_simulation.sh         # 執行腳本
├── test_online_simulation.sh        # 測試腳本
└── ONLINE_SIMULATION_快速入門.md    # 本文件
```

## 📚 詳細說明

更多技術細節請參考:
- **英文文件**: `src/simulation/README.md`
- **組件說明**: 各個 Python 檔案內的 docstring

## 🤝 貢獻與回饋

如有問題或建議，歡迎提出 Issue 或 Pull Request！

---

**最後更新**: 2025-12-11  
**版本**: 1.0.0  
**狀態**: ✅ 已完成基礎實作


