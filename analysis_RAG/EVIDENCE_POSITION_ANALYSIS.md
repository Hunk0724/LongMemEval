# Evidence 位置與準確率關係分析

## 🔍 當前系統的 Prompt 順序

### 代碼分析

從 `src/generation/run_generation.py` 的分析：

1. **檢索結果讀取** (第 125-179 行):
   ```python
   for ret_result_entry in entry['retrieval_results']['ranked_items']:
       # Rank 1 在最前面，Rank 50 在最後面
       retrieved_chunks.append(...)
   retrieved_chunks = retrieved_chunks[:topk_context]  # 取前 50 個
   ```

2. **⚠️ 關鍵發現** (第 244 行):
   ```python
   # sort sessions by their dates
   retrieved_chunks.sort(key=lambda x: x[0])  # 按日期重新排序！
   ```

3. **Prompt 構建** (第 247-272 行):
   ```python
   for i, cur_item in enumerate(retrieved_chunks):
       # 按排序後的順序構建 history_string
       history_string += '\n### Session {}:...'.format(i+1, ...)
   # 最後加上 Question
   prompt = answer_prompt_template.format(history_string, question_date_string, question_string)
   ```

### 實際 Prompt 順序

**不是按 Rank，而是按日期排序！**

```
[最早日期的 Chunk] ... [最晚日期的 Chunk] [Question]
```

這意味著：
- ❌ Rank 1 的 chunk **不一定**在最上面（取決於日期）
- ❌ Rank 50 的 chunk **不一定**在最下面（取決於日期）
- ✅ 實際位置取決於該 chunk 的**日期**，而不是**相關性 rank**

## 📊 兩種排序方式的對比

### 做法 A (Descending by Rank) - 當前**不是**這樣
```
[Rank 1] [Rank 2] ... [Rank 50] [Question]
```
- Rank 1 (最相關) 在最上面 (Primacy Zone)
- Rank 50 (最不相關) 在最下面，緊鄰 Question (Recency Zone)

### 做法 B (Ascending by Rank) - 當前**也不是**這樣
```
[Rank 50] ... [Rank 2] [Rank 1] [Question]
```
- Rank 1 (最相關) 在最下面，緊鄰 Question (Recency Zone)
- Rank 50 (最不相關) 在最上面 (Primacy Zone)

### 實際做法 C (By Date) - 當前系統**實際使用**
```
[最早日期] ... [最晚日期] [Question]
```
- 按時間順序排列，與相關性 rank 無關
- 可能最早日期的 chunk 是 Rank 50，最晚日期的 chunk 是 Rank 1

## 🎯 要分析 Rank 位置效應的解決方案

### 方案 1: 修改代碼保留 Rank 順序

修改 `run_generation.py` 第 244 行：

```python
# 選項 A: 按 rank 順序（Descending）
# 不排序，保持原始 rank 順序
# retrieved_chunks.sort(key=lambda x: x[0])  # 註釋掉這行

# 選項 B: 反轉 rank 順序（Ascending）
# retrieved_chunks.reverse()  # 反轉順序
```

### 方案 2: 從現有數據提取 Rank 信息

使用 `analyze_evidence_position.py` 腳本：

1. 從 `retrieval_results` 中提取每個 chunk 的 rank
2. 從 prompt 中提取每個 chunk 的實際位置
3. 建立 rank → position 的映射
4. 分析 rank 位置與準確率的關係

### 方案 3: 重新運行實驗（保留 Rank 順序）

如果需要分析 rank 位置效應，建議：

1. 修改 `run_generation.py`，註釋掉第 244 行的排序
2. 重新運行生成實驗
3. 然後分析 rank 位置與準確率的關係

## 📈 分析腳本

已創建 `analyze_evidence_position.py` 腳本，可以：

1. 檢查實際 prompt 中的 chunks 順序
2. 從 retrieval_results 中提取 rank 信息
3. 分析 rank 位置與準確率的關係（如果數據可用）

### 使用方法

```bash
python3 analysis_RAG/analyze_evidence_position.py \
  retrieval_logs/.../retrievallog_turn_flat-stella \
  generation_logs/.../rag_uf_cot.jsonl \
  generation_logs/.../rag_uf_cot.jsonl.eval-results-gpt-4o-mini \
  flat-turn
```

## 💡 建議

如果要分析 **Rank 位置效應**（Primacy vs Recency），需要：

1. **修改代碼**：註釋掉 `run_generation.py` 第 244 行的排序
2. **重新運行實驗**：使用保留 rank 順序的版本
3. **對比分析**：
   - 按 Rank Descending: `[Rank 1] ... [Rank 50] [Question]`
   - 按 Rank Ascending: `[Rank 50] ... [Rank 1] [Question]`
   - 按 Date (當前): `[最早] ... [最晚] [Question]`

## 🔬 預期分析

如果使用 Rank 順序，可以分析：

1. **Primacy Effect**: Rank 1-10 的位置是否影響準確率
2. **Recency Effect**: Rank 41-50 的位置是否影響準確率
3. **Middle Position**: Rank 20-30 的位置效應
4. **Rank vs Position**: 高 rank 但位置靠後 vs 低 rank 但位置靠前

---

**創建日期**: 2024-12-20  
**相關文件**: 
- `src/generation/run_generation.py` (第 244 行)
- `analysis_RAG/analyze_evidence_position.py`


