# Oracle CoT vs CoN 完整分析

本目錄包含 Oracle 實驗中 CoT 和 CoN 的完整對比分析。

## 📊 核心發現摘要

### 整體表現

| 指標 | CoT (Baseline) | CoN (Compressed) | 差異 |
|------|----------------|------------------|------|
| **準確率** | **63.40%** (317/500) | **60.60%** (303/500) | **-2.80%** |
| **Token 使用** | 平均 6,290 tokens | 平均 320 tokens | **-95%** 🎉 |

**結論**: CoN 大幅降低了 token 使用（95%），但準確率下降了 2.8%。

---

## 🎯 四類問題分析

| 分類 | CoT | CoN | 數量 | 佔比 | 解讀 |
|------|-----|-----|------|------|------|
| **A. 強勢區** | ✅ | ✅ | 227 | 45.4% | 題目簡單，壓縮無損 |
| **B. 壓縮受災區** | ✅ | ❌ | **90** | **18.0%** | **CoN 造成資訊遺失** ⚠️ |
| **C. 結構獲益區** | ❌ | ✅ | 76 | 15.2% | CoN 幫忙釐清邏輯 |
| **D. 推理盲區** | ❌ | ❌ | 107 | 21.4% | 模型能力不足 |

### 淨影響

- **資訊遺失**: 90 題 (CoT 對 → CoN 錯)
- **結構獲益**: 76 題 (CoT 錯 → CoN 對)
- **淨損失**: **14 題**

---

## ⚠️ B 類深入分析：壓縮受災區 (90 題)

### 最受影響的問題類型

| 問題類型 | 數量 | 佔 B 類比例 | 關鍵問題 |
|----------|------|-------------|----------|
| **temporal-reasoning** | **34** | **37.8%** | 時間推理最容易受 CoN 影響 |
| **multi-session** | **26** | **28.9%** | 多 session 資訊容易被壓縮遺失 |
| **single-session-user** | 10 | 11.1% | 用戶資訊提取不完整 |
| **knowledge-update** | 9 | 10.0% | 知識更新的變化資訊被遺失 |

### CoN 的主要問題

1. **數字資訊遺失**: 
   - **67/90 (74.4%)** 的案例中 CoN 沒有保留關鍵數字
   - 例如：日期、數量、時間間隔等

2. **時間推理困難**:
   - `temporal-reasoning` 類型有 **34 題**受影響
   - CoN 難以保留完整的時間線資訊
   - 例如："多少天前"、"哪個事件先發生"

3. **多證據整合失敗**:
   - **64/90 (71.1%)** 需要多個證據
   - CoN 在整合多個 session 時容易遺失部分資訊

4. **關鍵詞遺失**:
   - **22 個案例**中 CoN 提取的資訊與答案完全無關
   - CoN 可能誤判了問題的重點

### 典型失敗案例

#### 案例 1: 時間推理失敗

**問題**: How many days had passed between the Hindu festival of Holi and the Sunday mass at St. Mary's Church?

**正確答案**: 21 days

**CoT**: ✅ 正確計算了日期差異
**CoN**: ❌ 遺失了關鍵日期，計算錯誤

**原因**: CoN 的 notes 中沒有保留完整的日期資訊

---

#### 案例 2: 多證據整合失敗

**問題**: How many different doctors did I visit?

**正確答案**: three different doctors (primary care physician, ENT specialist, dermatologist)

**CoT**: ✅ 整合了 3 個 session 的資訊
**CoN**: ❌ 只提取了部分醫生資訊

**原因**: CoN 在壓縮多個 session 時遺失了部分醫生

---

## 📁 檔案說明

### 🎯 快速開始（推薦順序）

1. **`COMPREHENSIVE_SUMMARY.md`** ⭐ **從這裡開始！**
   - 完整的綜合摘要
   - 包含所有關鍵統計和表格
   - 最容易理解的入口

2. **視覺化圖表** (4 張)
   - `comprehensive_fig1_overall_accuracy.png` - 整體準確率對比
   - `comprehensive_fig2_category_distribution.png` - A/B/C/D 四類分布
   - `comprehensive_fig3_empty_notes.png` - CoN Empty Notes 分析
   - `comprehensive_fig4_evidence_analysis.png` - 單一 vs 多個證據分析

### 📊 詳細報告（需要深入分析時）

3. **`cot_vs_con_comparison.md`** (3,764 行)
   - 完整的四類問題對比分析
   - 包含所有 500 題的分類和詳細案例

4. **`B_InfoLoss_detailed_analysis.md`** (509 行)
   - B 類（壓縮受災區）的深入分析
   - 包含 CoN notes 質量分析
   - 展示典型失敗案例

5. **`C_StructureGain_detailed_analysis.md`** (745 行)
   - C 類（結構獲益區）的深入分析
   - 分析 CoN 為何反而答對
   - 長文本干擾的證據

### 📝 原始資料檔案

6. **`A_Easy_questions.jsonl`** (227 題)
   - 強勢區：CoT 和 CoN 都答對

7. **`B_InfoLoss_questions.jsonl`** (90 題)
   - 壓縮受災區：CoT 對，CoN 錯
   - **最重要的分析對象**

8. **`B_InfoLoss_detailed_analysis.jsonl`** (90 題)
   - B 類的詳細分析，包含：
     - CoN 提取的所有 notes
     - Notes 質量評估
     - Empty notes 比例
     - 數字遺失標記

9. **`C_StructureGain_questions.jsonl`** (76 題)
   - 結構獲益區：CoT 錯，CoN 對

10. **`C_StructureGain_detailed_analysis.jsonl`** (76 題)
    - C 類的詳細分析，包含：
      - CoN 提取的所有 notes
      - 壓縮比和文本長度
      - 獲益原因分析

11. **`D_Hard_questions.jsonl`** (107 題)
    - 推理盲區：CoT 和 CoN 都答錯

### 🎨 其他視覺化圖表

12. **基礎圖表** (4 張)
    - `fig1_category_distribution.png` - 四類問題分布
    - `fig2_question_type_analysis.png` - 按問題類型分析
    - `fig3_info_loss_analysis.png` - B 類詳細分析（4 個子圖）
    - `fig4_accuracy_comparison.png` - 準確率對比

### 🔧 分析腳本

13. **`compare_cot_con.py`** - 生成四類對比
14. **`analyze_info_loss.py`** - B 類深入分析
15. **`analyze_structure_gain.py`** - C 類深入分析
16. **`visualize_results.py`** - 生成基礎圖表
17. **`create_comprehensive_analysis.py`** - 生成綜合分析

---

## 💡 關鍵結論與建議

### 結論

1. **CoN 不是萬能的**:
   - 雖然節省了 95% 的 tokens，但準確率下降了 2.8%
   - 有 18% 的題目因為壓縮而答錯

2. **時間推理是 CoN 的致命傷**:
   - 37.8% 的失敗案例來自 `temporal-reasoning`
   - CoN 難以保留完整的時間線和日期資訊

3. **數字資訊容易遺失**:
   - 74.4% 的失敗案例中 CoN 沒有保留關鍵數字
   - 這是 CoN 最嚴重的問題

4. **多證據問題風險高**:
   - 71.1% 的失敗案例需要多個證據
   - CoN 在整合多個 session 時容易遺失資訊

### 建議

#### 1. 不要對以下問題使用 CoN

- ❌ `temporal-reasoning` (時間推理)
- ❌ 需要精確數字的問題
- ❌ 需要整合 3+ 個證據的問題

#### 2. 改進 CoN 的 Prompt

當前 CoN prompt:
```
Write reading notes to extract all the relevant user information 
relevant to answering the answer. If no relevant information is 
found, just output "empty".
```

**建議改進**:
```
Write reading notes to extract all the relevant user information 
relevant to answering the answer. 

IMPORTANT:
- Preserve ALL numbers, dates, and time information exactly as they appear
- If there are multiple pieces of information, list them all
- Only output "empty" if there is truly NO relevant information
```

#### 3. 混合策略

根據問題類型選擇策略：

| 問題類型 | 建議策略 | 原因 |
|----------|----------|------|
| `single-session-assistant` | ✅ 使用 CoN | 準確率高 (98% → 88%) |
| `single-session-user` | ✅ 使用 CoN | 準確率高 (89% → 83%) |
| `knowledge-update` | ⚠️ 謹慎使用 | 準確率尚可 (72% → 81%) |
| `single-session-preference` | ⚠️ 謹慎使用 | 準確率低 (47% → 53%) |
| `multi-session` | ❌ 避免使用 | 準確率低 (45% → 44%) |
| `temporal-reasoning` | ❌ 避免使用 | 準確率低 (53% → 44%) |

#### 4. 動態壓縮策略

```python
def should_use_con(question_type, evidence_count, has_numbers):
    # 避免時間推理和多 session
    if question_type in ['temporal-reasoning', 'multi-session']:
        return False
    
    # 避免多證據問題
    if evidence_count > 2:
        return False
    
    # 避免需要精確數字的問題
    if has_numbers:
        return False
    
    # 其他情況可以使用 CoN
    return True
```

---

## 📊 數據統計

### 按問題類型的準確率對比

| 問題類型 | CoT | CoN | 差異 | 樣本數 |
|----------|-----|-----|------|--------|
| `single-session-assistant` | 98.2% | 87.5% | -10.7% | 56 |
| `single-session-user` | 88.6% | 82.9% | -5.7% | 70 |
| `knowledge-update` | 71.8% | 80.8% | **+9.0%** ✅ | 78 |
| `single-session-preference` | 46.7% | 53.3% | **+6.6%** ✅ | 30 |
| `multi-session` | 45.1% | 43.6% | -1.5% | 133 |
| `temporal-reasoning` | 52.6% | 44.4% | -8.2% | 133 |

**觀察**:
- ✅ CoN 對 `knowledge-update` 和 `single-session-preference` 有幫助
- ❌ CoN 對 `temporal-reasoning` 和 `single-session-assistant` 傷害最大

---

## 🔬 進一步分析

### 查看具體案例

```bash
# 查看 B 類的第一個案例
head -1 B_InfoLoss_questions.jsonl | python3 -m json.tool

# 查看 B 類的詳細分析
head -1 B_InfoLoss_detailed_analysis.jsonl | python3 -m json.tool

# 統計 empty notes 的比例
cat B_InfoLoss_detailed_analysis.jsonl | \
  python3 -c "import json, sys; data=[json.loads(l) for l in sys.stdin]; \
  print(f'平均 empty 比例: {sum(d[\"empty_ratio\"] for d in data)/len(data):.1%}')"
```

### 分析腳本

- **`compare_cot_con.py`**: 生成四類問題的對比分析
- **`analyze_info_loss.py`**: 深入分析 B 類（壓縮受災區）

---

## 📖 相關文件

- 完整實驗指南: `../實驗完整指南.md`
- CoN 詳解: `../CoN_Chain-of-Note_詳解.md`
- Prompt 組成說明: `../Prompt組成詳解.md`

---

**最後更新**: 2024-12-16

