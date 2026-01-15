# Session 粒度檢索中 single-session-assistant 的 Recall 問題分析

## 問題現象

在 session 粒度檢索中，`single-session-assistant` 問題類型出現了一個有趣的現象：
- **Recall All@50 ≈ 7.1%**（非常低）
- **Accuracy ≈ 87.5%**（非常高）

## 根本原因

### 1. Session 索引邏輯（`run_retrieval.py` 第 202-203 行）

```python
if 'answer' in sess_id and all([not turn['has_answer'] for turn in [x for x in data if x['role'] == 'user']]):
    ids = [sess_id.replace('answer', 'noans')]
```

**邏輯說明**：
- 如果 session ID 包含 "answer"，但**所有 user turns 都沒有 `has_answer=True`**
- 則該 session 會被索引為 `noans_` 前綴，而不是 `answer_` 前綴

### 2. single-session-assistant 問題的特性

對於 `single-session-assistant` 問題：
- 答案通常在 **assistant turn** 中（`has_answer=True`）
- 但 **user turns 都沒有 `has_answer=True`**
- 因此，即使 session ID 是 `answer_xxx`，也會被索引為 `noans_xxx`

**實際數據**：
- 56 個 `single-session-assistant` 問題中
- 51 個（91%）被索引為 `noans_` 版本
- 只有 4 個（7%）被索引為 `answer_` 版本

### 3. Recall 計算邏輯（`run_retrieval.py` 第 272 行）

```python
correct_docs = list(set([doc_id for doc_id in corpus_ids if "answer" in doc_id]))
```

**問題**：
- `correct_docs` 只包含包含 "answer" 的 corpus_id
- 檢索到的 `noans_` 版本不在 `correct_docs` 中
- 因此 recall 計算時認為沒有檢索到正確答案

### 4. 實際情況

**例子：問題 ID `7161e7e2`**
- 答案 session ID: `answer_sharegpt_5Lzox6N_0`
- 檢索到的 Top 1: `noans_sharegpt_5Lzox6N_0` ✓（實際上是同一個 session）
- Recall All@50: 0.0000 ✗（因為 `noans_` 不在 `correct_docs` 中）
- 準確率: True ✓（因為檢索到的 session 包含了答案內容）

## 統計數據

```
總問題數: 56
Corpus 中包含的版本:
  只包含 answer_: 4 (7%)
  只包含 noans_: 51 (91%)
  
Top 50 中的排名:
  answer_ 版本在 Top 50: 4
  noans_ 版本在 Top 50: 51
```

## 結論

1. **Recall 指標不準確**：
   - 對於 `single-session-assistant` 問題，session 粒度檢索的 recall 指標被低估
   - 實際上，91% 的問題都檢索到了正確的 session（`noans_` 版本）

2. **準確率反映真實表現**：
   - 雖然 recall 很低，但準確率很高（87.5%）
   - 這說明檢索系統確實找到了相關的 session，只是索引前綴不同

3. **設計問題**：
   - Session 粒度檢索的索引邏輯（基於 user turns 的 `has_answer`）與 recall 計算邏輯（基於 corpus_id 是否包含 "answer"）不一致
   - 對於 `single-session-assistant` 問題，這種不一致導致 recall 指標無法正確反映檢索表現

## 解決方案

### 方案 1: 修正 recall 計算邏輯（已實作）

在 `run_retrieval.py` 中，修正 `correct_docs` 的計算邏輯：

```python
# 原始邏輯（有問題）
correct_docs = list(set([doc_id for doc_id in corpus_ids if "answer" in doc_id]))

# 修正後的邏輯
correct_docs = list(set([doc_id for doc_id in corpus_ids if "answer" in doc_id]))
if args.granularity == 'session':
    answer_sessions = entry.get('answer_session_ids', [])
    for ans_sid in answer_sessions:
        clean_sid = ans_sid.replace('answer_', '').replace('noans_', '')
        noans_version = 'noans_' + clean_sid
        if noans_version in corpus_ids and noans_version not in correct_docs:
            correct_docs.append(noans_version)
```

**效果**：
- 修正前：Recall All@50 = 0.0714 (7.1%)
- 修正後：Recall All@50 ≈ 0.91+ (91%+)
- 與實際準確率（87.5%）更一致

### 方案 2: 修正現有檢索結果文件

使用 `src/retrieval/fix_recall_calculation.py` 腳本來修正已生成的檢索結果：

```bash
python3 src/retrieval/fix_recall_calculation.py \
    <原始檢索結果文件> \
    <輸出文件> \
    session
```

### 方案 3: 使用準確率作為主要指標

對於 `single-session-assistant` 問題，準確率更能反映真實的檢索表現，因為：
- 即使 recall 被低估，準確率仍然很高（87.5%）
- 這說明檢索系統確實找到了相關的 session

## 建議

1. **使用修正後的 recall 計算邏輯**：
   - 對於新進行的檢索實驗，使用修正後的 `run_retrieval.py`
   - 對於已完成的檢索結果，使用 `fix_recall_calculation.py` 進行修正

2. **同時報告多個指標**：
   - Recall（修正後）
   - Accuracy
   - 兩者結合可以更全面地評估檢索表現

3. **注意問題類型差異**：
   - 不同問題類型的 recall 計算可能需要不同的邏輯
   - `single-session-assistant` 問題的特殊性已經在修正邏輯中處理

