# Time-Aware Query Expansion 設定指南

## 📋 概述

Time-Aware Query Expansion 是論文中針對 **Temporal Reasoning** 任務的重要優化方法。它通過：

1. 從對話歷史中提取帶時間戳的事件
2. 從查詢中推論時間範圍
3. 過濾檢索結果，只保留時間範圍內的相關會話

這對於回答時間相關的問題（如 "last month"、"two weeks ago"）非常重要。

## 🔧 設定步驟

### 步驟 1: 下載時間戳事件檔案

根據 README，需要從 Google Drive 下載：
- **連結**: https://drive.google.com/file/d/1ekTMgHPffoaBQV3ZOuv-qV9fW6wJj4eW/view?usp=sharing

**方法 A: 使用腳本自動下載**（需要 gdown）

```bash
# 安裝 gdown
pip install gdown

# 執行下載腳本
./download_timestamped_events.sh
```

**方法 B: 手動下載**

1. 訪問上述 Google Drive 連結
2. 下載 zip 檔案
3. 解壓到 `index_expansion_logs/` 目錄

### 步驟 2: 確認檔案結構

下載並解壓後，應該有以下檔案：

```bash
index_expansion_logs/
├── longmemeval_session_timestamped_events.json  # Session 級別
└── longmemeval_turn_timestamped_events.json     # Turn 級別（可能）
```

**檔案格式**（根據程式碼推斷）：

```json
[
  {
    "question_id": "...",
    "timestamped_facts": [
      [  // 第一個 session 的事件
        {"date": "2023/01/15", "event": "..."},
        {"date": "2023/01/20", "event": "..."}
      ],
      [  // 第二個 session 的事件
        {"date": "2023/02/01", "event": "..."}
      ],
      ...
    ]
  },
  ...
]
```

### 步驟 3: 驗證檔案

```bash
# 檢查檔案是否存在
ls -lh index_expansion_logs/*timestamp*

# 檢查檔案格式（顯示前幾行）
python3 -c "
import json
data = json.load(open('index_expansion_logs/longmemeval_session_timestamped_events.json'))
print(f'Total questions: {len(data)}')
print(f'First entry keys: {list(data[0].keys())}')
print(f'Sample timestamped_facts: {data[0][\"timestamped_facts\"][:2]}')
"
```

## 🚀 使用方法

### 在實驗中啟用 Time-Aware

```bash
# 基礎 RAG + Time-Aware
./run_experiment.sh \
  -d s \
  -m rag \
  -r stella \
  -e userfact \
  -t con \
  -g session \
  --time-aware

# 注意：
# 1. Time-Aware 主要針對 temporal-reasoning 任務
# 2. 需要對應粒度的時間戳檔案
# 3. 需要 OPENAI_API_KEY（用於推論時間範圍）
```

### 手動運行 Time-Aware

如果您已經有檢索結果，可以單獨運行：

```bash
cd src/index_expansion

python3 temp_query_search_pruning.py \
  ../../index_expansion_logs/longmemeval_session_timestamped_events.json \
  ../../retrieval_logs/flat-stella/session/longmemeval_s_cleaned.json_testlog_*.jsonl \
  session
```

**參數說明**：
1. **TIMESTAMP_EVENT_FILE**: 時間戳事件檔案路徑
2. **RETRIEVAL_LOG**: 檢索結果 JSONL 檔案
3. **GRANULARITY**: `session` 或 `turn`（必須與其他兩個檔案一致）

## 📊 效果

根據論文，Time-Aware Query Expansion 對 Temporal Reasoning 任務的效果：

- **Recall@5**: 提升 ~5-10%
- **NDCG@5**: 提升 ~3-8%
- **QA Accuracy**: 提升 ~5-15%（取決於基礎檢索器）

**範例輸出**：

```
Metrics before:
{'recall_all@5': 0.6234, 'ndcg_any@5': 0.7123}

Metrics after:
{'recall_all@5': 0.6891, 'ndcg_any@5': 0.7654}
```

## ⚠️ 注意事項

### 1. 檔案命名

根據程式碼，腳本期望的檔案名格式：
```
longmemeval_{granularity}_timestamped_events.json
```

其中 `{granularity}` 是 `session` 或 `turn`。

**如果您下載的檔案名不同**，請重命名：

```bash
cd index_expansion_logs

# 假設下載的檔案名是 data_session_timestamped_events.json
mv data_session_timestamped_events.json longmemeval_session_timestamped_events.json

# 或創建符號連結
ln -s actual_filename.json longmemeval_session_timestamped_events.json
```

### 2. API Key 需求

Time-Aware 需要調用 OpenAI API（預設 gpt-4o）來推論時間範圍：

```bash
# 在 .env 中設定
OPENAI_API_KEY=sk-your-key-here
```

**成本估算**：
- 每個問題 ~500-1000 tokens
- 500 個問題 ~$0.50-1.00（使用 gpt-4o-mini 更便宜）

### 3. 粒度一致性

確保三個組件使用相同的粒度：
- 時間戳事件檔案
- 檢索結果
- 命令行參數

**錯誤範例**：
```bash
# ❌ 錯誤：檢索用 turn，但時間戳用 session
python3 temp_query_search_pruning.py \
  longmemeval_session_timestamped_events.json \
  retrieval_log_turn.jsonl \
  turn  # 不一致！
```

### 4. 論文設定

根據 README，論文中使用：
- **粒度**: Session（雖然 Figure 5 顯示 Turn 更好）
- **模型**: gpt-4o（用於時間範圍推論）

## 🔍 故障排除

### 問題 1: 找不到時間戳檔案

```
錯誤: 時間戳事件檔案不存在: index_expansion_logs/longmemeval_session_timestamped_events.json
```

**解決方案**：
1. 確認檔案已下載並解壓
2. 檢查檔案名是否正確
3. 使用絕對路徑或檢查當前目錄

### 問題 2: JSON 格式錯誤

```
JSONDecodeError: Expecting value: line 1 column 1 (char 0)
```

**解決方案**：
1. 確認檔案完整下載（不是部分下載）
2. 檢查檔案不是 HTML 錯誤頁面
3. 使用 `file` 命令確認檔案類型：
   ```bash
   file index_expansion_logs/longmemeval_session_timestamped_events.json
   ```

### 問題 3: OpenAI API 錯誤

```
openai.error.AuthenticationError: Incorrect API key provided
```

**解決方案**：
1. 確認 `.env` 中設定了正確的 `OPENAI_API_KEY`
2. 檢查 API key 是否有效
3. 確認有足夠的配額

## 📚 相關檔案

- **實作**: `src/index_expansion/temp_query_search_pruning.py`
- **下載腳本**: `download_timestamped_events.sh`
- **主實驗腳本**: `run_experiment.sh`（已整合 `--time-aware` 選項）

## 🎯 完整實驗範例

```bash
# 1. 下載時間戳事件（如果還沒有）
./download_timestamped_events.sh

# 2. 執行完整實驗（論文最佳配置 + Time-Aware）
./run_experiment.sh \
  -d s \
  -m rag \
  -r stella \
  -e userfact \
  -t con \
  -g session \
  --time-aware

# 3. 查看結果
ls -lh retrieval_logs/flat-stella_expansion_w_session-userfact/llama-3.1-8b-instruct/joinmodemerge/*.timefiltered*
```

---

**最後更新**: 2025-12-11
**狀態**: ✅ 已整合到 `run_experiment.sh`

