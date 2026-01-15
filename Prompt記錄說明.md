# Prompt 記錄功能說明

## 📋 更新內容

### 1. 修改了 `src/generation/run_generation.py`

現在生成檔案會包含完整的 prompt 資訊：

```json
{
  "question_id": "xxx",
  "hypothesis": "LLM 的回答",
  "prompt": "完整的 prompt（包含 system prompt + 檢索到的文本 + 問題）",
  "usage": {...},
  "tokens": {...}
}
```

### 2. 修改了 `src/evaluation/export_error_cases.py`

錯誤案例分析現在會包含 prompt 資訊：
- `error_analysis.jsonl` 中每個案例都有 `prompt` 欄位
- `error_analysis_summary.md` 中會顯示 prompt 的前 500 字元預覽

## 🔄 如何使用

### 重新跑實驗以記錄 Prompt

**重要**：現有的實驗結果**沒有 prompt 資訊**，需要重新跑才能記錄。

#### Oracle Full History

```bash
./run_experiment.sh -d oracle -m fullhistory \
  --model "llama3.1:8b-128k" \
  --eval-model "gpt-4o-mini"
```

#### RAG

```bash
./run_experiment.sh -d s -m rag -r stella -e userfact \
  -g turn -k 50 \
  --model "llama3.1:8b-128k" \
  --eval-model "gpt-4o-mini" \
  --skip-retrieval  # 如果已經有檢索結果
```

### 使用 `--resume` 模式

如果實驗已經跑過，可以用 `--resume` 模式重新生成（會覆蓋舊檔案）：

```bash
./run_experiment.sh -d oracle -m fullhistory \
  --model "llama3.1:8b-128k" \
  --eval-model "gpt-4o-mini" \
  --resume
```

## 📊 Prompt 內容結構

完整的 prompt 通常包含：

### 1. System Prompt
```
You are a helpful assistant...
```

### 2. 檢索到的文本（RAG）或完整歷史（Oracle）
```
Session 1 (2023/03/15):
User: ...
Assistant: ...

Session 2 (2023/03/20):
User: ...
Assistant: ...
```

### 3. 問題
```
Question: What was my first issue with my new car after its first service?
```

### 4. 指示（如果有 CoN 或其他技巧）
```
Please follow these steps:
1. Extract relevant information...
2. Reason over the information...
```

## 🔍 查看 Prompt 的方法

### 方法 1：直接查看生成檔案

```bash
# 查看特定 question_id 的 prompt
grep "question_id_here" generation_logs/xxx.jsonl | python3 -m json.tool | grep -A 50 "prompt"
```

### 方法 2：查看錯誤案例的 prompt

```bash
# 查看錯誤案例的 prompt
grep "question_id_here" error_analysis.jsonl | python3 -m json.tool | grep -A 100 "prompt"
```

### 方法 3：使用 Python 腳本分析

```python
import json

# 讀取生成檔案
with open('generation_logs/xxx.jsonl') as f:
    for line in f:
        entry = json.loads(line)
        if entry['question_id'] == 'target_id':
            print("="*80)
            print("Question:", entry['question_id'])
            print("="*80)
            print(entry['prompt'])
            print("="*80)
            print("LLM Output:")
            print(entry['hypothesis'])
            break
```

## 💡 為什麼需要 Prompt？

1. **Debug 錯誤案例**：
   - 查看 LLM 實際看到了什麼資訊
   - 確認檢索是否正確
   - 檢查 prompt 格式是否有問題

2. **分析檢索品質**：
   - RAG: 查看 Top-K 檢索結果是否包含答案
   - Oracle: 確認完整歷史是否包含所有證據

3. **改進 Prompt Engineering**：
   - 分析哪種 prompt 格式效果更好
   - 測試不同的指示（instructions）

4. **重現問題**：
   - 可以直接複製 prompt 到 LLM 測試
   - 方便與其他模型比較

## ⚠️ 注意事項

### 檔案大小

加入 prompt 後，生成檔案會變得**非常大**：

- **Oracle Full History**: 每個 prompt 可能有 10k-100k 字元
- **RAG**: 每個 prompt 可能有 2k-10k 字元

**建議**：
- 定期清理不需要的生成檔案
- 如果只需要分析錯誤案例，可以只保存錯誤案例的 prompt

### 隱私

Prompt 包含完整的對話歷史，可能包含敏感資訊。請注意：
- 不要將包含 prompt 的檔案上傳到公開位置
- 分享分析結果時，注意遮蔽敏感資訊

## 📈 使用場景

### 場景 1：分析 single-session-assistant 的檢索問題

```python
import json

# 找出 single-session-assistant 的錯誤案例
errors = [json.loads(line) for line in open('error_analysis.jsonl')]
assistant_errors = [e for e in errors if e['question_type'] == 'single-session-assistant']

for e in assistant_errors[:3]:
    print(f"\nQuestion: {e['question']}")
    print(f"Correct Answer: {e['correct_answer']}")
    
    # 檢查 prompt 中是否包含 assistant 的回覆
    if e['prompt']:
        if 'Assistant:' in e['prompt']:
            print("✓ Prompt 包含 Assistant 回覆")
        else:
            print("✗ Prompt 不包含 Assistant 回覆（這就是問題所在！）")
```

### 場景 2：比較 Oracle 和 RAG 的 prompt 長度

```python
import json

oracle_prompts = []
rag_prompts = []

# 讀取 Oracle 生成檔案
with open('oracle_generation.jsonl') as f:
    for line in f:
        entry = json.loads(line)
        if 'prompt' in entry:
            oracle_prompts.append(len(entry['prompt']))

# 讀取 RAG 生成檔案
with open('rag_generation.jsonl') as f:
    for line in f:
        entry = json.loads(line)
        if 'prompt' in entry:
            rag_prompts.append(len(entry['prompt']))

print(f"Oracle 平均 Prompt 長度: {sum(oracle_prompts)/len(oracle_prompts):.0f} 字元")
print(f"RAG 平均 Prompt 長度: {sum(rag_prompts)/len(rag_prompts):.0f} 字元")
```

## 🎯 總結

- ✅ 修改已完成，下次跑實驗會自動記錄 prompt
- ⚠️ 現有實驗結果需要重新跑才能有 prompt 資訊
- 📊 Prompt 資訊對於 debug 和改進系統非常有價值
- 💾 注意檔案大小和隱私問題
