# LongMemEval Online Simulation

## 📋 概述

這是一個將 LongMemEval (LME) 靜態評估轉換為 **Online / Streaming** 評估場景的實作。

**核心目標：**
- 模擬真實對話流
- 評估系統的 **寫入成本 (Adaptation Cost)**
- 評估系統的 **即時可用性 (Freshness)**

## 🏗️ 架構設計

### 核心組件

1. **`OnlineSessionLoader`** (`online_session_loader.py`)
   - 載入 LME JSON 資料檔案
   - 以 Generator 方式按時間順序逐個產生 Sessions
   - 提供完整的 metadata（包含 answer_session_ids 供 Trigger 判斷）

2. **`ProbingTrigger`** (`probing_trigger.py`)
   - 根據問題類型與當前 Session ID 判斷是否觸發 QA 評估
   - 支援不同問題類型的觸發規則：
     - **Single/Multi-Session**: 遇到證據 Session 時立即觸發
     - **Knowledge-Update**: 舊證據、新證據分別觸發
     - **Temporal-Reasoning**: 僅在最後一個 Session 後觸發

3. **`MemoryAgent`** (`memory_agent.py`)
   - 抽象介面定義 `observe()` 和 `answer()` 方法
   - **NaiveRAG**: 簡單的 Chunking + Embedding + Retrieval
   - **LME_SOTA**: 使用 LLM 提取 User Facts + Retrieval

4. **`MetricsLogger`** (`metrics_logger.py`)
   - 記錄每個步驟的 Adaptation 成本（延遲、Token）
   - 記錄每次 QA 評估的結果（準確率、延遲、Token）
   - 支援輸出 CSV 和 JSON 格式

5. **`run_online_simulation.py`** (主程式)
   - 整合所有組件
   - 執行完整的 Online Simulation Loop
   - 使用 GPT-4o Judge 評估答案準確性

## 🚀 快速開始

### 1. 安裝依賴

```bash
cd /home/yhchiang/LongMemEval
pip install sentence-transformers scikit-learn numpy tqdm openai backoff
```

### 2. 準備資料

確保有 LME 資料檔案（例如 `data/longmemeval_s_cleaned.json` 或 `data/longmemeval_oracle.json`）

### 3. 設定 API Key

```bash
export OPENAI_API_KEY="your-openai-api-key"
```

或在執行時使用 `--llm_api_key` 參數。

### 4. 執行模擬

#### 範例 1: 使用 NaiveRAG 方法

```bash
python src/simulation/run_online_simulation.py \
  --data_path data/longmemeval_oracle.json \
  --method naive_rag \
  --chunk_by session \
  --embedding_model all-MiniLM-L6-v2 \
  --llm_model gpt-4o-mini \
  --judge_model gpt-4o \
  --output_dir ./simulation_logs \
  --experiment_name naive_rag_test \
  --top_k 5 \
  --max_questions 5
```

#### 範例 2: 使用 LME_SOTA 方法（with ICL）

```bash
python src/simulation/run_online_simulation.py \
  --data_path data/longmemeval_oracle.json \
  --method lme_sota \
  --use_icl \
  --embedding_model all-MiniLM-L6-v2 \
  --llm_model gpt-4o-mini \
  --judge_model gpt-4o \
  --output_dir ./simulation_logs \
  --experiment_name lme_sota_icl_test \
  --top_k 5 \
  --max_questions 5
```

#### 範例 3: 只處理特定問題類型

```bash
python src/simulation/run_online_simulation.py \
  --data_path data/longmemeval_oracle.json \
  --method naive_rag \
  --question_type single_hop \
  --output_dir ./simulation_logs \
  --experiment_name single_hop_test
```

### 5. 查看結果

執行完成後，會在 `output_dir` 中產生以下檔案：

- `{experiment_name}_adaptation_{timestamp}.csv`: Adaptation 記錄（CSV）
- `{experiment_name}_adaptation_{timestamp}.json`: Adaptation 記錄（JSON）
- `{experiment_name}_inference_{timestamp}.csv`: Inference 記錄（CSV）
- `{experiment_name}_inference_{timestamp}.json`: Inference 記錄（JSON）
- `{experiment_name}_summary_{timestamp}.json`: 統計摘要

## 📊 輸出格式

### Adaptation Log 欄位

| 欄位 | 說明 |
|------|------|
| `step_id` | 步驟 ID |
| `question_id` | 問題 ID |
| `session_id` | Session ID |
| `session_date` | Session 日期 |
| `adaptation_latency` | 寫入延遲（秒） |
| `adaptation_tokens` | 使用的 Token 數 |
| `method` | 方法名稱 |
| `timestamp` | 記錄時間 |

### Inference Log 欄位

| 欄位 | 說明 |
|------|------|
| `step_id` | 步驟 ID |
| `question_id` | 問題 ID |
| `trigger_reason` | 觸發原因 |
| `question` | 問題內容 |
| `predicted_answer` | 預測答案 |
| `expected_answer` | 期望答案 |
| `accuracy` | 準確率（0-1） |
| `inference_latency` | 推論延遲（秒） |
| `inference_tokens` | 使用的 Token 數 |
| `method` | 方法名稱 |
| `timestamp` | 記錄時間 |

## 🧪 測試個別組件

### 測試 SessionLoader

```bash
cd /home/yhchiang/LongMemEval
python src/simulation/online_session_loader.py data/longmemeval_oracle.json
```

### 測試 ProbingTrigger

```bash
python src/simulation/probing_trigger.py
```

### 測試 MetricsLogger

```bash
python src/simulation/metrics_logger.py
```

### 測試 MemoryAgent

```bash
python src/simulation/memory_agent.py
```

## ⚙️ 參數說明

### 必要參數

- `--data_path`: LME 資料檔案路徑
- `--method`: 記憶方法（`naive_rag` 或 `lme_sota`）

### 可選參數

**資料與輸出:**
- `--output_dir`: 輸出目錄（預設: `./simulation_logs`）
- `--experiment_name`: 實驗名稱（預設: `online_sim`）

**模型配置:**
- `--embedding_model`: Embedding 模型（預設: `all-MiniLM-L6-v2`）
- `--llm_model`: LLM 模型（預設: `gpt-4o-mini`）
- `--judge_model`: Judge 模型（預設: `gpt-4o`）
- `--llm_api_key`: LLM API Key
- `--llm_base_url`: LLM Base URL

**方法專用:**
- `--chunk_by`: NaiveRAG 切塊粒度（`session` 或 `turn`，預設: `session`）
- `--use_icl`: LME_SOTA 是否使用 In-Context Learning

**檢索配置:**
- `--top_k`: 檢索 Top-K（預設: 5）

**實驗配置:**
- `--max_questions`: 限制問題數量（用於測試）
- `--question_type`: 僅處理特定問題類型

## 📈 評估指標

### Adaptation (寫入) 指標

- **Adaptation Latency**: 每個 Session 的處理時間
- **Adaptation Tokens**: 每個 Session 使用的 Token 數
- **Total Adaptation Cost**: 累計的寫入成本

### Inference (QA) 指標

- **Accuracy**: GPT-4o Judge 評分（0-1）
- **Inference Latency**: 問答延遲
- **Inference Tokens**: 問答使用的 Token 數
- **Trigger Distribution**: 不同觸發類型的分佈

## 🔬 實驗建議

### 對比實驗

1. **NaiveRAG vs LME_SOTA**
   ```bash
   # NaiveRAG
   python src/simulation/run_online_simulation.py \
     --data_path data/longmemeval_oracle.json \
     --method naive_rag \
     --experiment_name naive_rag_full
   
   # LME_SOTA
   python src/simulation/run_online_simulation.py \
     --data_path data/longmemeval_oracle.json \
     --method lme_sota \
     --use_icl \
     --experiment_name lme_sota_full
   ```

2. **不同切塊粒度**
   ```bash
   # Session-level
   python src/simulation/run_online_simulation.py \
     --method naive_rag --chunk_by session
   
   # Turn-level
   python src/simulation/run_online_simulation.py \
     --method naive_rag --chunk_by turn
   ```

3. **不同問題類型**
   ```bash
   for qtype in single_hop two_hop temporal-reasoning knowledge_update; do
     python src/simulation/run_online_simulation.py \
       --data_path data/longmemeval_oracle.json \
       --method naive_rag \
       --question_type $qtype \
       --experiment_name naive_rag_${qtype}
   done
   ```

## 🐛 故障排除

### 問題 1: OpenAI API 錯誤

**錯誤**: `openai.error.AuthenticationError`

**解決方案**:
```bash
export OPENAI_API_KEY="your-key"
# 或使用 --llm_api_key 參數
```

### 問題 2: 記憶體不足

**錯誤**: `CUDA out of memory` 或 `MemoryError`

**解決方案**:
- 使用較小的 Embedding 模型
- 減少 `--max_questions` 數量
- 分批處理問題類型

### 問題 3: Sentence Transformers 下載失敗

**解決方案**:
```bash
# 手動下載模型
from sentence_transformers import SentenceTransformer
model = SentenceTransformer('all-MiniLM-L6-v2')
```

## 📝 TODO

- [ ] 支援更多 Baseline 方法（例如 BM25）
- [ ] 支援 Time-Aware Query Expansion
- [ ] 支援 Multi-GPU 並行處理
- [ ] 支援斷點續傳
- [ ] 視覺化分析工具

## 📚 相關檔案

- **原始 LME 實作**: `src/retrieval/run_retrieval.py`, `src/generation/run_generation.py`
- **Index Expansion**: `src/index_expansion/batch_expansion_session_userfact.py`
- **資料結構參考**: `data/custom_history/sample_haystack_and_timestamp.py`

---

**最後更新**: 2025-12-11
**作者**: LongMemEval Online Simulation Team


