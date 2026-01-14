# 檢索日誌文件結構說明

## 文件格式

檢索日誌文件是 **JSONL 格式**（每行一個 JSON 對象），每個對象代表一個問題的檢索結果。

## 文件結構

### 頂層字段

```json
{
  "question_id": "問題的唯一標識符",
  "question_type": "問題類型（如 single-session-user, multi-session 等）",
  "question": "問題內容",
  "answer": "正確答案",
  "question_date": "問題日期",
  "haystack_dates": ["所有相關 sessions 的日期列表"],
  "haystack_sessions": [所有相關 sessions 的完整內容（JSON 數組）],
  "haystack_session_ids": ["所有相關 sessions 的 ID 列表"],
  "answer_session_ids": ["包含答案的 sessions 的 ID 列表"],
  "retrieval_results": {
    // 檢索結果（見下方詳細說明）
  }
}
```

### retrieval_results 結構

```json
{
  "query": "檢索查詢（通常是問題內容）",
  "ranked_items": [
    {
      "corpus_id": "文檔 ID（格式：session_id_turn_id 或 session_id）",
      "text": "文檔文本內容",
      "timestamp": "文檔時間戳"
    },
    // ... 更多檢索結果，按相關性排序
  ],
  "metrics": {
    "session": {
      // Session 級別的指標（如果 granularity=session）
      "recall_all@5": 0.0,
      "recall_any@5": 0.0,
      "ndcg_any@5": 0.0,
      // ... 其他 k 值（@10, @30, @50）
    },
    "turn": {
      // Turn 級別的指標（如果 granularity=turn）
      "recall_all@1": 0.0,
      "recall_any@1": 0.0,
      "ndcg_any@1": 0.0,
      "recall_all@3": 0.0,
      "recall_any@3": 0.0,
      "ndcg_any@3": 0.0,
      "recall_all@5": 0.0,
      "recall_any@5": 0.0,
      "ndcg_any@5": 0.0,
      "recall_all@10": 0.0,
      "recall_any@10": 0.0,
      "ndcg_any@10": 0.0,
      "recall_all@30": 0.0,
      "recall_any@30": 0.0,
      "ndcg_any@30": 0.0,
      "recall_all@50": 0.0,
      "recall_any@50": 0.0,
      "ndcg_any@50": 0.0
    }
  }
}
```

## 關鍵字段說明

### 1. ranked_items

按相關性排序的檢索結果列表，每個項目包含：
- **corpus_id**: 文檔的唯一標識符
  - 格式：`session_id_turn_id`（turn 級別）或 `session_id`（session 級別）
  - 例如：`noans_sharegpt_5Lzox6N_0_1` 表示 session `sharegpt_5Lzox6N_0` 的第 1 個 turn
- **text**: 文檔的文本內容
- **timestamp**: 文檔的時間戳

### 2. metrics

包含兩種級別的指標：
- **session**: Session 級別的指標（當 `granularity=session` 時）
- **turn**: Turn 級別的指標（當 `granularity=turn` 時）

### 3. 指標說明

#### recall_all@k
- **定義**: 所有正確答案文檔（correct_docs）是否都在 top-k 中
- **計算**: `all(doc in recalled_docs for doc in correct_docs)`
- **值**: 1.0（全部在）或 0.0（至少一個不在）
- **注意**: 如果 `correct_docs` 是空列表，`all([])` = `True`（1.0）

#### recall_any@k
- **定義**: 至少有一個正確答案文檔在 top-k 中
- **計算**: `any(doc in recalled_docs for doc in correct_docs)`
- **值**: 1.0（至少一個在）或 0.0（都不在）
- **注意**: 如果 `correct_docs` 是空列表，`any([])` = `False`（0.0）

#### ndcg_any@k
- **定義**: Normalized Discounted Cumulative Gain
- **計算**: 考慮排序位置的加權相關性分數
- **值**: 0.0 到 1.0 之間

### 4. correct_docs 的構建

`correct_docs` 是從 `corpus_ids` 中選出所有包含 "answer" 的 doc_id：

```python
correct_docs = [doc_id for doc_id in corpus_ids if "answer" in doc_id]
```

**重要**: 在構建 `corpus_ids` 時：
- 如果 session_id 包含 "answer" 但該 session 中**沒有** `has_answer=True` 的 turn，則會被替換為 "noans"
- 如果 turn 有 `has_answer=True`，則保留原始 session_id（包含 "answer"）
- 如果 turn 有 `has_answer=False`，則會被替換為 "noans"

因此，如果所有 answer sessions 的 turns 都有 `has_answer=False`，則 `correct_docs` 可能是空列表。

## 文件路徑結構

```
retrieval_logs/
├── flat-stella/                    # 無 userfact 的檢索結果
│   └── turn/
│       └── longmemeval_s_cleaned.json_retrievallog_turn_flat-stella
└── flat-stella_expansion_w_turn-userfact/  # 有 userfact 的檢索結果
    └── llama-3.1-8b-instruct/
        └── joinmodemerge/
            └── longmemeval_s_cleaned.json_retrievallog_turn_flat-stella
```

## 使用示例

### 讀取檢索日誌

```python
import json

with open('retrieval_logs/flat-stella/turn/...jsonl') as f:
    for line in f:
        data = json.loads(line)
        question_id = data['question_id']
        ranked_items = data['retrieval_results']['ranked_items']
        metrics = data['retrieval_results']['metrics']['turn']
        
        # 獲取 top-5 的檢索結果
        top5 = ranked_items[:5]
        
        # 獲取 recall_all@5
        recall_all_5 = metrics['recall_all@5']
```

### 分析檢索表現

可以使用 `src/evaluation/print_retrieval_metrics.py` 來快速查看整體指標：

```bash
python3 src/evaluation/print_retrieval_metrics.py <retrieval_log_file>
```

## 注意事項

1. **correct_docs 為空的情況**：
   - 當 `correct_docs = []` 時，`recall_all = 1.0` 但 `recall_any = 0.0`
   - 這不應該被解釋為"完美檢索"，而應該被視為"無法評估"

2. **文件大小**：
   - 檢索日誌文件可能很大（數十 MB 到數百 MB）
   - 每個問題的 `haystack_sessions` 包含完整的對話內容

3. **指標級別**：
   - `metrics.session`: Session 級別的評估（將 turn 聚合到 session）
   - `metrics.turn`: Turn 級別的評估（每個 turn 作為獨立文檔）




