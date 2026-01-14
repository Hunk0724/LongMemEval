# UserFact 在 RAG 檢索中的使用方式

## 概述

UserFact 是一種 **Index Expansion** 技術，通過在檢索索引的每個 chunk 前面添加預先提取的用戶事實（user facts），來改善檢索效果。

## 工作流程

### 1. UserFact 的預先提取

UserFact 是**預先計算好的**，存儲在：
- `index_expansion_logs/merged_cache_turn-userfact_llama-3.1-8b-instruct_ICL.json`
- `index_expansion_logs/merged_cache_session-userfact_llama-3.1-8b-instruct_ICL.json`

這些文件是**官方預先提供的**，包含每個 session/turn 對應的 userfact。

### 2. 檢索時的合併方式

在 `run_retrieval.py` 中，當使用 `--index_expansion_method turn-userfact` 時：

```python
# 對於每個 turn
for cur_turn_id, cur_turn_content in enumerate(sess_entry):
    if cur_turn_content['role'] == 'user':
        # 從 cache 中獲取該 turn 的 userfact
        cur_item_expansions = fetch_expansion_from_cache(
            index_expansion_result_cache, 
            cur_sess_id + f'_{cur_turn_id+1}'
        )
        # 合併 userfact 到 corpus
        corpus, corpus_ids, corpus_timestamps = resolve_expansion(
            'turn-userfact', 
            'merge',  # join_mode
            corpus, corpus_ids, corpus_timestamps,
            cur_item_expansions, 
            cur_sess_id + f'_{cur_turn_id+1}', 
            ts
        )
```

### 3. 合併策略（`resolve_expansion`）

當 `join_mode = 'merge'` 時（這是 `run_experiment.sh` 的預設）：

```python
if 'merge' in resolution_strategy:
    for expansion_item in cur_item_expansions:
        # 將 userfact 添加到原始文本前面
        out_corpus.append(expansion_item + ' ' + existing_corpus[i])
```

**結果**：每個 corpus chunk 的格式變為：
```
[userfact1 userfact2 ...] [原始 turn 內容]
```

### 4. 檢索時的影響

當檢索器（如 stella）計算 query 與 corpus chunks 的相似度時：
- **沒有 userfact**：只比較 query 與原始 turn 內容
- **有 userfact**：比較 query 與 `userfact + 原始 turn 內容`

這樣的好處是：
- 如果 query 中包含與 userfact 相關的關鍵詞，即使原始 turn 內容沒有明確提到，也能提高相似度
- Userfact 提供了額外的語義信息，幫助檢索器更好地理解每個 chunk 的語義

## 為什麼檢索差異不大？

可能的原因：
1. **UserFact 提取質量**：如果 userfact 與原始內容重複度高，添加的價值有限
2. **Query 與 UserFact 的匹配度**：如果 query 中的關鍵詞在原始內容中已經存在，userfact 的額外信息幫助不大
3. **檢索器能力**：Stella 等檢索器可能已經能夠很好地理解原始內容的語義，userfact 的邊際收益較小

## 實際效果

從檢索指標來看：
- **Recall All@5**: 0.9540 (無 userfact) vs 0.9500 (有 userfact)
- **差異很小**（-0.4%），說明 userfact 在這個數據集上的幫助有限

## 重要澄清：UserFact 只用於檢索，不用於生成

### 檢索階段
- UserFact 被合併到 corpus 中：`corpus[i] = userfact + " " + original_text`
- 檢索器使用合併後的文本計算 query 與 corpus 的相似度
- 檢索結果中保存的 `text` 包含 userfact

### 生成階段
- `run_experiment.sh` 中設置：`--merge_key_expansion_into_value none`
- 當 `merge_key_expansion_into_value == 'none'` 時：
  - 使用原始 turn 數據（`corpusid2entry`），**不包含 userfact**
- 當 `merge_key_expansion_into_value == 'merge'` 時：
  - 使用包含 userfact 的文本（`corpusid2retvalue`）

**結論**：
- ✅ UserFact **只用於檢索計算相似度**，幫助找到更相關的 chunks
- ✅ **生成時使用的是原始 turn 內容**，不包含 userfact
- ✅ 這樣設計的好處：userfact 幫助檢索，但不會污染生成時的上下文

## 總結

UserFact 是通過**預先計算的 cache 文件**提供的：
1. **檢索時**：從 cache 中讀取 userfact，合併到 corpus 中，用於計算相似度
2. **生成時**：使用原始 turn 內容，不包含 userfact（因為 `merge_key_expansion_into_value = 'none'`）

這種設計讓 userfact 只影響檢索質量，而不會影響生成時的上下文內容。

