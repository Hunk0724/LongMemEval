# Oracle 答案專用數據集實驗

## 📋 實驗背景

在 Oracle 模式下，我們發現：
- **原始 Oracle 數據**：每個問題平均包含 **21.9 個 turn**，其中只有 **1.79 個 turn** 是答案相關的（`has_answer=true`）
- **Noise 比例**：高達 **91.8%** 的 turn 都是 noise（與答案無關）
- **問題**：這些 noise turn 可能干擾 CoT 的推理過程

## 🎯 實驗假設

**假設**：如果只給 CoT 答案相關的 turn（移除所有 noise），CoT 的表現應該會更好。

**理由**：
1. 減少干擾：沒有 noise turn，模型可以更專注於相關資訊
2. 降低 token 成本：從平均 21.9 個 turn 減少到 1.79 個 turn
3. 提高準確率：這是 CoT 的「理想情況」（無 noise）

## 📊 數據集對比

| 指標 | 原始 Oracle | 答案專用 | 差異 |
|------|------------|---------|------|
| 總 turn 數 | 10,960 | 896 | -91.8% |
| 平均每個問題的 turn 數 | 21.9 | 1.79 | -91.8% |
| 答案 turn 數 | 896 | 896 | 相同 |
| Noise turn 數 | 10,064 | 0 | -100% |

## 🔧 使用方法

### 1. 數據集位置

```
data/longmemeval_oracle_answer_only.json
```

### 2. 執行實驗

```bash
# CoT 實驗（答案專用數據）
./run_experiment.sh -d oracle_answer_only -m fullhistory \
                    --model llama3.1:8b-128k -t cot

# CoN 實驗（答案專用數據，用於對比）
./run_experiment.sh -d oracle_answer_only -m fullhistory \
                    --model llama3.1:8b-128k -t con
```

### 3. 對比實驗

```bash
# 原始 Oracle + CoT（基準）
./run_experiment.sh -d oracle -m fullhistory \
                    --model llama3.1:8b-128k -t cot

# 答案專用 + CoT（測試）
./run_experiment.sh -d oracle_answer_only -m fullhistory \
                    --model llama3.1:8b-128k -t cot
```

## 📈 預期結果

### 如果假設成立（CoT 在答案專用數據上表現更好）

**預期觀察**：
- ✅ 答案專用 + CoT 的準確率 > 原始 Oracle + CoT 的準確率（63.40%）
- ✅ 說明 noise 確實影響了 CoT 的性能
- ✅ 驗證了「長文本干擾」假設（C 類問題分析中提到）

**意義**：
- 證實了 Oracle 實驗中 CoT 的表現受到 noise 影響
- 為 CoN 的價值提供更清晰的對比基準
- 說明 CoN 的「降噪效果」確實有幫助

### 如果假設不成立（CoT 在答案專用數據上表現相同或更差）

**可能原因**：
- CoT 可能需要上下文資訊（即使看似無關）
- 某些 noise turn 可能間接幫助推理
- 模型已經能夠很好地過濾 noise

## 🔍 分析重點

### 1. 準確率對比

| 配置 | 準確率 | 樣本數 |
|------|--------|--------|
| 原始 Oracle + CoT | 63.40% (317/500) | 500 |
| 答案專用 + CoT | 待測試 | 500 |
| 差異 | ? | - |

### 2. 按問題類型分析

特別關注：
- **B 類（壓縮受災區）**：90 題，CoT 對但 CoN 錯
  - 如果答案專用 + CoT 表現更好，說明這些題目確實受到 noise 影響
- **C 類（結構獲益區）**：76 題，CoT 錯但 CoN 對
  - 如果答案專用 + CoT 表現更好，說明 CoN 的獲益可能來自降噪

### 3. Token 成本對比

| 配置 | 平均 Input Tokens | 減少比例 |
|------|------------------|---------|
| 原始 Oracle + CoT | ~6,290 | - |
| 答案專用 + CoT | 待測試 | 預期 -91.8% |

## 📝 數據集創建方法

數據集由 `analysis_oracle/analyze_oracle_noise_impact.py` 創建：

```python
# 只保留 has_answer=true 的 turn
for session in entry['haystack_sessions']:
    answer_turns = [t for t in session if t.get('has_answer', False)]
    if answer_turns:
        new_sessions.append(answer_turns)
```

## 🎯 實驗目標

1. **驗證 noise 影響**：確認 noise turn 是否影響 CoT 性能
2. **建立理想基準**：為 CoT 建立「無 noise」的理想基準
3. **重新評估 CoN**：在更公平的基準上評估 CoN 的價值

## 📊 後續分析

實驗完成後，建議：

1. **對比分析**：
   - 原始 Oracle + CoT vs 答案專用 + CoT
   - 原始 Oracle + CoN vs 答案專用 + CoN

2. **深入分析**：
   - 哪些問題類型受益最多？
   - 哪些問題類型不受影響？
   - Token 成本 vs 準確率的 trade-off

3. **結論**：
   - 如果 noise 確實影響性能，說明 CoN 的降噪價值
   - 如果 noise 不影響，需要重新評估 CoN 的獲益來源

---

**創建日期**: 2024-12-19  
**數據集**: `data/longmemeval_oracle_answer_only.json`  
**創建腳本**: `analysis_oracle/analyze_oracle_noise_impact.py`


