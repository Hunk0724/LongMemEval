# Index Expansion 設定說明

## 📋 `-e` 參數的具體設定

### 當前實驗使用的設定

根據 `run_experiment.sh` 的代碼分析：

```bash
# 當使用 -e userfact 時
EXPANSION="userfact"
EXPANSION_TYPE="turn-userfact"  # 如果是 turn 粒度
EXPANSION_JOIN_MODE="merge"     # 固定使用 merge 模式
EXPANSION_CACHE="index_expansion_logs/merged_cache_turn-userfact_llama-3.1-8b-instruct_ICL.json"
```

## 🎯 三個關鍵設定

### 1. EXPANSION_TYPE

**作用**：決定使用哪種 key expansion

**支援的類型**：

#### Turn 級別（`-g turn`）
- `turn-userfact`: 提取用戶事實（論文最佳設定）
- `turn-keyphrase`: 提取關鍵詞

#### Session 級別（`-g session`）
- `session-userfact`: 提取用戶事實
- `session-keyphrase`: 提取關鍵詞
- `session-summ`: 生成摘要

### 2. JOIN_MODE

**作用**：決定如何將 expansion 與原始 key 結合

**當前設定**：`merge` （固定，寫死在代碼中）

**論文支援的三種模式**：

#### `separate`
- 添加一個新的 (key, value) pair
- key = expansion
- value = 原始內容

#### `merge` ⭐ (當前使用)
- 將 expansion 與原始 key 合併
- 新 key = 原始 key + expansion
- value = 原始內容

#### `replace`
- 用 expansion 替換原始 key
- key = expansion
- value = expansion（不是原始內容）

### 3. CACHE

**作用**：預先生成的 expansion 結果緩存

**當前使用的緩存檔案**：

```bash
# Turn + User Fact
index_expansion_logs/merged_cache_turn-userfact_llama-3.1-8b-instruct_ICL.json

# Turn + Keyphrase
index_expansion_logs/merged_cache_turn-keyphrase_llama-3.1-8b-instruct_zeroshot.json

# Session + User Fact
index_expansion_logs/merged_cache_session-userfact_llama-3.1-8b-instruct_ICL.json

# Session + Keyphrase
index_expansion_logs/merged_cache_session-keyphrase_llama-3.1-8b-instruct_zeroshot.json

# Session + Summary
index_expansion_logs/merged_cache_session-summ_llama-3.1-8b-instruct_zeroshot.json
```

## 📊 實際運作方式

### 範例：Turn + User Fact + Merge

#### 1. 原始對話
```json
{
  "corpus_id": "answer_xxx_1",
  "text": "I've been listening to audiobooks during my daily commute, which takes 45 minutes each way."
}
```

#### 2. User Fact Expansion (從 cache 讀取)
```json
{
  "answer_xxx_1": "The user listens to audiobooks during their daily commute. The user's daily commute takes 45 minutes each way."
}
```

#### 3. Merge 模式的結果

**檢索階段**：
- Key (用於檢索) = 原始文本 + User Fact
- 檢索器會同時考慮原始對話和提取的事實

**生成階段**（在 prompt 中）：
```json
{
  "session_summary_facts": "The user listens to audiobooks during their daily commute. The user's daily commute takes 45 minutes each way.",
  "original_session": [
    {"role": "user", "content": "I've been listening to audiobooks..."}
  ]
}
```

## 🔍 代碼中的關鍵邏輯

### 檢索階段 (`run_retrieval.sh`)

```bash
bash run_retrieval.sh \
    "$DATA_FILE" \
    "$RETRIEVER_NAME" \
    "$GRANULARITY" \
    "turn-userfact" \        # EXPANSION_TYPE
    "merge" \                # JOIN_MODE
    "$EXPANSION_CACHE" \     # CACHE 檔案路徑
    "llama-3.1-8b-instruct"
```

### 生成階段 (`run_generation.py`)

**重要**：生成階段的 `--merge_key_expansion_into_value` 參數是 **`none`**！

```bash
--merge_key_expansion_into_value none
```

這意味著：
- ❌ 生成階段**不使用** expansion 的 merge 功能
- ✅ 只在**檢索階段**使用 expansion 來改善檢索品質

### 為什麼生成階段不用 merge？

讓我檢查一下代碼：

```python
# run_generation.py 中的邏輯
if merge_key_expansion_into_value is None or merge_key_expansion_into_value == 'none':
    if cot:
        answer_prompt_template = '...based on the relevant chat history...'
    # 不會在 prompt 中顯示 user fact
```

**結論**：
- 檢索階段：使用 user fact 來改善檢索（Key = 原始文本 + User Fact）
- 生成階段：LLM 只看到原始對話，不看到 user fact

## 💡 論文的設定

根據論文 README 和代碼分析：

| 階段 | EXPANSION_TYPE | JOIN_MODE | 效果 |
|------|---------------|-----------|------|
| **檢索** | `turn-userfact` | `merge` | Key = 原始文本 + User Fact，改善檢索 |
| **生成** | `none` | - | LLM 只看原始對話 |

**這與論文描述的 "Key=value+fact & Value=round" 一致**：
- Key（檢索用）= Value（原始對話）+ Fact（用戶事實）
- Value（給 LLM 看）= Round（原始對話）

## 🤔 疑問：為什麼不在生成階段也用 User Fact？

### 當前設定
```python
--merge_key_expansion_into_value none
```
**Prompt 中只有原始對話**

### 如果改成 merge
```python
--merge_key_expansion_into_value merge
```
**Prompt 中會同時有原始對話 + User Fact**

### 論文的選擇

論文選擇 `none` 可能是因為：
1. **避免信息冗餘**：User Fact 已經包含在原始對話中
2. **減少 token 數量**：不重複提供相同資訊
3. **實驗結果**：可能測試過 merge 模式效果不好

## 📈 不同設定的對比

### 設定 1：當前設定（論文最佳）
```bash
# 檢索階段
EXPANSION_TYPE="turn-userfact"
JOIN_MODE="merge"

# 生成階段
--merge_key_expansion_into_value none
```

**效果**：
- ✅ 檢索品質提升（Key 包含 User Fact）
- ✅ Prompt 簡潔（只有原始對話）
- ✅ Token 數量適中

### 設定 2：如果生成階段也用 merge
```bash
# 檢索階段
EXPANSION_TYPE="turn-userfact"
JOIN_MODE="merge"

# 生成階段
--merge_key_expansion_into_value merge
```

**效果**：
- ✅ 檢索品質提升
- ⚠️ Prompt 更長（原始對話 + User Fact）
- ⚠️ Token 數量增加
- ❓ 準確率可能不變或下降（信息冗餘）

### 設定 3：完全不用 expansion
```bash
# 檢索階段
EXPANSION="none"

# 生成階段
--merge_key_expansion_into_value none
```

**效果**：
- ⚠️ 檢索品質較差（Key 只有原始文本）
- ✅ Prompt 簡潔
- ✅ Token 數量最少
- ⚠️ 準確率較低

## 🎯 總結

### 當前 `-e userfact` 的完整設定

```bash
# 命令
./run_experiment.sh -d s -m rag -r stella -e userfact -g turn -k 50

# 實際執行的設定
EXPANSION_TYPE="turn-userfact"
EXPANSION_JOIN_MODE="merge"
EXPANSION_CACHE="index_expansion_logs/merged_cache_turn-userfact_llama-3.1-8b-instruct_ICL.json"

# 檢索階段
bash run_retrieval.sh ... turn-userfact merge $CACHE ...

# 生成階段
python run_generation.py ... --merge_key_expansion_into_value none ...
```

### 關鍵洞察

1. **檢索階段使用 User Fact**：
   - Key = 原始對話 + User Fact
   - 改善檢索品質

2. **生成階段不使用 User Fact**：
   - Prompt 只包含原始對話
   - 避免信息冗餘

3. **JOIN_MODE 固定為 merge**：
   - 代碼中寫死
   - 不支援 separate 或 replace 模式

4. **User Fact 是預先生成的**：
   - 從 cache 檔案讀取
   - 使用 llama-3.1-8b-instruct + ICL 生成

### 如何驗證

查看檢索日誌的路徑：
```bash
retrieval_logs/flat-stella_expansion_w_turn-userfact/llama-3.1-8b-instruct/joinmodemerge/
```

路徑名稱清楚顯示：
- 使用了 `turn-userfact` expansion
- JOIN_MODE 是 `merge`
