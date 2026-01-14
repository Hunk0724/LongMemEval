# Session 粒度索引邏輯修正

## 問題根源

在 session 粒度檢索中，`single-session-assistant` 問題類型的 recall 被低估，原因是索引邏輯只檢查 **user turns** 的 `has_answer`，沒有考慮 **assistant turns** 的 `has_answer`。

### 原始邏輯（錯誤）

```python
if 'answer' in sess_id and all([not turn['has_answer'] for turn in [x for x in data if x['role'] == 'user']]):
    ids = [sess_id.replace('answer', 'noans')]
```

**問題**：
- 只檢查 `x['role'] == 'user'` 的 turns
- 對於 `single-session-assistant` 問題，答案在 assistant turn 中
- 即使 assistant turn 有 `has_answer=True`，也會被錯誤地索引為 `noans_`

### 修正後的邏輯

```python
if 'answer' in sess_id:
    has_any_answer = any(
        ('has_answer' in turn and turn['has_answer']) 
        for turn in data  # 檢查所有 turns，包括 assistant
    )
    if not has_any_answer:
        ids = [sess_id.replace('answer', 'noans')]
```

**改進**：
- 檢查 **所有 turns**（user 和 assistant）的 `has_answer`
- 與 turn 粒度索引邏輯一致（turn 粒度已經考慮 assistant turn）
- 確保 `answer_` session 只有在**所有 turns 都沒有 `has_answer=True`** 時才轉為 `noans_`

## 與 Turn 粒度的一致性

Turn 粒度索引邏輯（第 220-225 行）已經正確處理了 assistant turn：

```python
elif turn['role'] == 'assistant' and 'answer' in sess_id:
    # 對於 answer session，也索引包含答案的 assistant turns
    # 這對於 single-session-assistant 類型的問題很重要
    if 'has_answer' in turn and turn['has_answer']:
        corpus.append(turn['content'])
        ids.append(sess_id + '_' + str(i_turn+1))
```

現在 session 粒度索引邏輯與 turn 粒度保持一致。

## 測試結果

修正後的邏輯正確處理了以下情況：

1. **single-session-assistant**（只有 assistant turn 有 `has_answer=True`）
   - ✅ 保持 `answer_` 前綴

2. **所有 turns 都沒有 `has_answer=True`**
   - ✅ 轉為 `noans_` 前綴

3. **user turn 有 `has_answer=True`**
   - ✅ 保持 `answer_` 前綴

## 影響

1. **新索引的數據**：會正確地將 `answer_` session 索引為 `answer_`（如果任何 turn 有 `has_answer=True`）
2. **Recall 計算**：現在可以使用原始的 `evaluate_retrieval` 函數，不需要清理前綴
3. **向後兼容**：對於已經索引的舊數據，仍可使用 `evaluate_retrieval_session_normalized` 進行評估

## 建議

1. **重新索引數據**：使用修正後的邏輯重新運行檢索，生成新的索引
2. **使用原始評估**：新索引的數據可以直接使用 `evaluate_retrieval` 進行評估
3. **保留清理前綴函數**：`evaluate_retrieval_session_normalized` 可以保留作為向後兼容工具

