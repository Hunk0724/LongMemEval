# 修改日誌

> 記錄所有重要的修改和更新

## 2025-12-12 - 詳細分析工具

### ✨ 新功能

#### 詳細評估結果分析工具

**新增**: `src/evaluation/analyze_detailed_metrics.py`

**功能**: 深入分析評估結果，了解資料集的「物理特性」，幫助識別模型在不同情境下的表現差異。

**分析內容**:
1. **Evidence Position（證據位置）**: 檢測 Recency Bias 或 Lost-in-the-Middle 問題
2. **Evidence Quantity（證據數量）**: 分析跨 Session 檢索難度的影響
3. **Context Length（歷史長度）**: 評估不同歷史長度對 RAG 準確率的影響

**使用方式**:
```bash
python3 src/evaluation/analyze_detailed_metrics.py \
    generation_logs/fullhistory_oracle_none/llama-3.1-8b-instruct/con/xxx.jsonl \
    data/longmemeval_s_cleaned.json
```

**使用場景**:
- 驗證 Oracle 配置：確認模型有能力回答這些問題
- 分析 Full History：檢查 128k Context 是否真的有效
- 比較 RAG 方法：驗證不同切分策略的效果
- 識別問題模式：找出模型表現較差的情境

**依賴套件**: `pandas`, `matplotlib`, `seaborn`

**相關文檔**: 詳細說明請參考 `實驗配置說明.md` 中的「📊 詳細分析工具」章節

---

## 2025-12-12 - 斷點續傳與 Token 記錄功能

### ✨ 新功能

#### 1. 斷點續傳功能

**問題**: 執行 `./run_experiment.sh` 時如果中斷，再次執行需要重新處理所有問題，浪費時間和成本。

**解決方案**: 實作斷點續傳功能，自動檢測已處理的問題並跳過。

**使用方式**:
```bash
# 第一次執行
./run_experiment.sh -d oracle -m fullhistory --model "llama3.1:8b-128k" --eval-model "gpt-4o-mini"

# 如果中斷，加上 --resume 繼續執行
./run_experiment.sh -d oracle -m fullhistory --model "llama3.1:8b-128k" --eval-model "gpt-4o-mini" --resume
```

**功能特點**:
- 自動檢測已存在的輸出檔案
- 讀取已處理的 `question_id`，建立已處理清單
- 跳過已處理的問題，只處理剩餘問題
- 以追加模式寫入結果，避免覆蓋已有結果
- 顯示跳過和處理的統計資訊

**修改的檔案**:
- `src/generation/run_generation.py`: 加入 `--resume` 參數和斷點續傳邏輯
- `src/evaluation/evaluate_qa.py`: 加入斷點續傳支援
- `run_experiment.sh`: 加入 `--resume` 參數支援

#### 2. Token 記錄功能

**問題**: 無法知道每個問題使用了多少 tokens，無法分析不同文本長度下的表現。

**解決方案**: 記錄每個問題的詳細 token 資訊（input/output tokens）。

**輸出格式**:
```json
{
  "question_id": "gpt4_2655b836",
  "hypothesis": "GPS system not functioning correctly",
  "tokens": {
    "prompt_tokens": 1234,        // API 回傳的 prompt tokens
    "completion_tokens": 45,      // API 回傳的 completion tokens
    "total_tokens": 1279,         // API 回傳的 total tokens
    "prompt_token_count": 1230   // 實際計算的 prompt token 數（用於驗證）
  }
}
```

**功能特點**:
- 從 API 回應中自動提取 tokens 資訊（OpenAI/Ollama 都支援）
- 記錄到每個問題的輸出中
- 執行完成後顯示統計資訊（總 tokens、平均 tokens 等）
- 可用於分析不同文本長度下的表現和成本估算

**修改的檔案**:
- `src/generation/run_generation.py`: 加入 token 記錄邏輯
- `src/evaluation/evaluate_qa.py`: 加入評估階段的 token 記錄

### 📝 使用範例

#### 斷點續傳

```bash
# 第一次執行（處理所有問題）
./run_experiment.sh -d oracle -m fullhistory --model "llama3.1:8b-128k"

# 假設處理到第 200 個問題時中斷...

# 繼續執行（跳過已處理的 200 個問題）
./run_experiment.sh -d oracle -m fullhistory --model "llama3.1:8b-128k" --resume
```

#### 分析 Token 使用

```python
import json
import pandas as pd

# 讀取結果
results = []
with open('generation_logs/xxx.jsonl') as f:
    for line in f:
        results.append(json.loads(line))

df = pd.DataFrame(results)

# 分析 token 使用
print("平均 Input Tokens:", df['tokens'].apply(lambda x: x['prompt_tokens']).mean())
print("平均 Output Tokens:", df['tokens'].apply(lambda x: x['completion_tokens']).mean())
```

### ⚠️ 注意事項

1. **參數一致性**: 斷點續傳時，除了 `--resume` 外，其他參數必須與第一次執行時相同
2. **API 支援**: Token 記錄依賴 API 回應中的 `usage` 欄位（OpenAI 和大部分 Ollama 模型都支援）
3. **檔案鎖定**: 確保同時只有一個程序在寫入同一個檔案

---

## 2025-12-11 - 完整整合與文檔精簡

### 📝 文檔精簡
- ✅ 刪除 10 個冗餘文檔
- ✅ 創建統一的 `README_使用指南.md`
- ✅ 創建簡潔的 `從這裡開始.md` 索引
- ✅ 保留核心文檔：方法解釋、Time-Aware 設定

### 🔧 OpenAI 0.28.1 相容性修改

### 🔧 OpenAI API 相容性修改

**問題**：原始程式碼使用 OpenAI >= 1.0 的新 API，但環境中使用 `openai==0.28.1`

**解決方案**：修改所有相關檔案以相容 0.28.1 版本

#### 修改的檔案

1. **`src/generation/run_generation.py`**
   - 移除 `from openai import OpenAI`
   - 改用 `openai.api_key` 和 `openai.api_base` 設定
   - 修改 `chat_completions_with_backoff()` 函數簽名（移除 `client` 參數）
   - 使用 `openai.ChatCompletion.create()` 而非 `client.chat.completions.create()`
   - 修改錯誤處理：`openai.error.RateLimitError`
   - 修改回應存取：字典風格 `['content']` 而非屬性風格 `.content`

2. **`src/evaluation/evaluate_qa.py`**
   - 移除 `from openai import OpenAI`
   - 改用 `openai.api_key` 和 `openai.api_base` 設定
   - 修改函數調用（移除 `client` 參數）
   - 修改錯誤處理和回應存取方式

3. **`src/retrieval/run_retrieval.py`**
   - 移除所有 `OpenAI` 相關導入
   - BM25 檢索不需要 OpenAI API

#### 新增文檔

- **`OPENAI_0.28_COMPATIBILITY.md`**: 詳細的 API 差異對照表和驗證步驟
- **`test_openai_compatibility.py`**: 自動化相容性測試腳本

### ⚙️ 論文最佳配置修改

**問題**：腳本配置與論文最佳設定不一致

#### 1. 檢索粒度 (Granularity)

**修改前**：
```bash
GRANULARITY="session"  # 固定為 Session 級別
```

**修改後**：
```bash
GRANULARITY="turn"  # 預設為 Turn 級別（論文 Figure 5 顯示更好）
# 可透過 -g/--granularity 參數調整
```

**原因**：論文 Figure 5 明確指出 Turn (Round) 粒度表現優於 Session，特別是對 Llama 3.1 8B 模型

#### 2. Index Expansion 支援

**修改前**：
- 只支援 Session 級別的 expansion

**修改後**：
```bash
# Turn 級別支援
- turn-userfact
- turn-keyphrase

# Session 級別支援
- session-userfact
- session-keyphrase
- session-summ
```

**自動匹配**：腳本會根據選擇的粒度自動選擇對應的 expansion 緩存

#### 3. 新增參數

**`-g, --granularity`**：
```bash
./run_experiment.sh -d s -m rag -r stella -e userfact -t con -g turn
```

選項：
- `turn`（預設，論文推薦）
- `session`

### 📝 文檔更新

1. **`run_experiment.sh`**
   - 更新幫助信息，說明粒度選項
   - 更新預設值註釋，標註論文來源

2. **`START_HERE_開始閱讀.md`**
   - 新增 OpenAI 版本警告
   - 新增版本檢查指令

3. **`USAGE.md`** 和 **`QUICK_REF.txt`**
   - 待更新：新增粒度參數說明

### ✅ 驗證步驟

```bash
# 1. 檢查 OpenAI 版本
python -c "import openai; print(openai.__version__)"
# 應顯示：0.28.1

# 2. 執行相容性測試
python test_openai_compatibility.py

# 3. 測試檢索（不需要 OpenAI API）
./run_experiment.sh -d oracle -m rag -r bm25 -t direct --skip-generation --skip-evaluation

# 4. 測試完整流程（需要 Ollama + OpenAI API）
./run_experiment.sh -d oracle -m rag -r bm25 -t direct -k 10
```

### 🎯 論文最佳配置

根據論文，各任務類別的最佳配置：

```bash
# Temporal Reasoning
./run_experiment.sh -d s -m rag -r stella -e userfact -t con -g turn -k 50

# Multi-Session
./run_experiment.sh -d s -m rag -r stella -e userfact -t con -g turn -k 50

# Knowledge Update
./run_experiment.sh -d s -m rag -r stella -e userfact -t con -g turn -k 50

# Single-Session (User/Assistant/Preference)
./run_experiment.sh -d s -m rag -r stella -e userfact -t con -g turn -k 50
```

**關鍵設定**：
- **檢索器**: Stella (dense retrieval)
- **Expansion**: User Fact
- **閱讀方法**: Chain-of-Note (CoN)
- **粒度**: Turn (論文 Figure 5)
- **Top-K**: 50 (論文預設)

### ⚠️ 待處理問題

用戶提出的兩個重要問題：

1. **Time-Aware Query Expansion**
   - 論文中對 Temporal Reasoning 任務使用時間感知查詢擴展
   - 當前腳本只做純向量檢索
   - 需要實作時間範圍推論和過濾

2. **Turn-level Index Expansion 緩存**
   - 需要確認是否有 `turn-userfact` 和 `turn-keyphrase` 的緩存檔案
   - 如果沒有，需要生成或從論文作者處獲取

### 📋 下一步

1. 檢查 `index_expansion_logs/` 目錄中是否有 Turn 級別的緩存
2. 研究 Time-Aware Query Expansion 的實作方式
3. 更新 `USAGE.md` 和 `QUICK_REF.txt`
4. 執行完整的實驗驗證

