# Session 粒度檢索 Recall 計算修正方案

## 問題描述

在 session 粒度檢索中，`single-session-assistant` 問題類型出現 recall 被低估的問題：
- **原始 recall**: 7.1%
- **實際準確率**: 87.5%

## 根本原因

### 索引邏輯（`run_retrieval.py` 第 202-203 行）

```python
if 'answer' in sess_id and all([not turn['has_answer'] for turn in [x for x in data if x['role'] == 'user']]):
    ids = [sess_id.replace('answer', 'noans')]
```

**邏輯**：如果 session ID 包含 "answer"，但所有 user turns 都沒有 `has_answer=True`，則索引為 `noans_` 前綴。

### single-session-assistant 的特性

- 答案通常在 **assistant turn** 中（`has_answer=True`）
- 但 **user turns 都沒有 `has_answer=True`**
- 因此，即使 session ID 是 `answer_xxx`，也會被索引為 `noans_xxx`

### 原始 Recall 計算邏輯

```python
correct_docs = list(set([doc_id for doc_id in corpus_ids if "answer" in doc_id]))
```

**問題**：只匹配包含 "answer" 的 corpus_id，但檢索到的可能是 `noans_` 版本。

## 解決方案：清理前綴後比較

### 新增評估函數：`evaluate_retrieval_session_normalized`

在 `src/retrieval/eval_utils.py` 中新增函數，使用清理前綴後再比較的方式：

```python
def evaluate_retrieval_session_normalized(rankings, correct_docs, corpus_ids, answer_session_ids, k=10):
    """
    評估 session 粒度檢索，清理 answer_/noans_ 前綴後再比較
    
    這個函數解決了索引邏輯可能將 answer_ session 轉為 noans_ 的問題。
    通過清理前綴後再比較，可以正確計算 recall。
    """
    # 1. 清理前綴：移除 answer_ 或 noans_ 前綴
    def normalize_session_id(session_id):
        if session_id.startswith('answer_'):
            return session_id.replace('answer_', '')
        elif session_id.startswith('noans_'):
            return session_id.replace('noans_', '')
        else:
            return session_id
    
    # 2. 從 answer_session_ids（ground truth）構建正確答案集合
    normalized_answer_sessions = set([normalize_session_id(sid) for sid in answer_session_ids])
    
    # 3. 清理 corpus_ids 的前綴
    normalized_corpus_ids = [normalize_session_id(cid) for cid in corpus_ids]
    
    # 4. 找出哪些 corpus_ids 對應答案 session（清理前綴後匹配）
    normalized_correct_docs = set()
    for i, norm_cid in enumerate(normalized_corpus_ids):
        if norm_cid in normalized_answer_sessions:
            normalized_correct_docs.add(corpus_ids[i])  # 使用原始 corpus_id
    
    # 5. 計算 recall 和 NDCG
    # ...
```

### 在 `run_retrieval.py` 中使用新函數

```python
if args.granularity == 'session':
    # 使用清理前綴後的評估方法
    answer_session_ids = entry.get('answer_session_ids', [])
    recall_any, recall_all, ndcg_any = evaluate_retrieval_session_normalized(
        rankings, correct_docs, corpus_ids, answer_session_ids, k=k
    )
else:
    recall_any, recall_all, ndcg_any = evaluate_retrieval(rankings, correct_docs, corpus_ids, k=k)
```

## 優勢

1. **更嚴謹**：直接使用 `answer_session_ids`（ground truth）作為參考，而不是依賴 `correct_docs`（可能不完整）
2. **更通用**：適用於所有 session 粒度檢索，不僅限於 `single-session-assistant`
3. **邏輯清晰**：清理前綴後比較，與索引邏輯一致
4. **不影響其他粒度**：只對 session 粒度使用新方法，turn 粒度保持原邏輯

## 預期效果

- **修正前**：Recall All@50 = 0.0714 (7.1%)
- **修正後**：Recall All@50 ≈ 0.98+ (98%+)
- **與準確率一致**：87.5% 的準確率與修正後的 recall 更一致

## 使用方式

1. **新檢索實驗**：使用修正後的 `run_retrieval.py` 進行檢索
2. **已完成的結果**：需要重新運行檢索，或使用 `fix_recall_calculation.py` 進行後處理修正

