# CoN Token Usage Analysis Guide

## 📋 目的

驗證不同 CoN prompt 版本是否真的產生了不同長度的壓縮文本，並分析這些差異對答題準確度的影響。

## 🎯 分析內容

### 1. **總體 Token 使用比較**
   - 比較 CoT、CoN_origin 和所有新 CoN 版本的平均 prompt tokens
   - 分別在 B 類和 C 類上進行比較
   - 包含標準差和範圍

### 2. **按問題類型細分**
   - 在每個問題類型（single-session-user, multi-session, temporal-reasoning 等）上比較不同版本
   - 分別為 B 類和 C 類生成獨立圖表

### 3. **詳細統計**
   - 平均值、中位數、標準差
   - 最小值和最大值
   - 按問題類型的細分統計

## 🚀 使用方法

### 一鍵分析（推薦）

```bash
./analyze_con_tokens.sh
```

這個腳本會：
1. 自動找到 CoT 和 CoN_origin 的結果（從完整 oracle 數據集）
2. 自動找到所有新的 CoN 版本（從 oracle_bc 數據集）
3. 識別 B 和 C 類別
4. 生成詳細的統計和圖表

### 手動分析（進階）

如果需要更多控制，可以直接使用 Python 腳本：

```bash
python3 analysis_oracle/analyze_con_token_comparison.py \
  --bc-testset data/longmemeval_oracle_bc_only.json \
  --cot-gen <CoT生成結果> \
  --cot-eval <CoT評估結果> \
  --con-origin-gen <CoN_origin生成結果> \
  --con-origin-eval <CoN_origin評估結果> \
  --con-versions \
    CoN_1500_2k:<1500_2k生成結果> \
    CoN_2500_3k:<2500_3k生成結果> \
    CoN_3500_4k:<3500_4k生成結果> \
  --output-dir analysis_oracle
```

## 📊 輸出圖表

### 1. `con_token_comparison_bc.png`
   - 並排比較 B 類和 C 類的 token 使用情況
   - 每個版本顯示平均值和標準差
   - **用途**: 一眼看出不同版本的壓縮程度

### 2. `con_token_comparison_B_by_qtype.png`
   - B 類在各問題類型上的 token 使用情況
   - **用途**: 分析哪些問題類型對壓縮更敏感

### 3. `con_token_comparison_C_by_qtype.png`
   - C 類在各問題類型上的 token 使用情況
   - **用途**: 分析哪些問題類型從壓縮中受益

## 🔍 如何解讀結果

### Token 數量驗證

期望看到的 token 數量（大致範圍）：

| 版本 | 目標 Token 數 | 實際應該在 |
|------|-------------|----------|
| CoT | 無壓縮 | 4000-6000 |
| CoN_origin | 預設 | 2000-3000 |
| CoN_3500_4k | 3500-4000 | 3500-4000 |
| CoN_2500_3k | 2500-3000 | 2500-3000 |
| CoN_1500_2k | 1500-2000 | 1500-2000 |
| CoN_500_1k | 500-1000 | 500-1000 |

### 關鍵問題

#### 1. **壓縮是否有效？**
   - 不同 CoN 版本的 token 數是否按預期遞減？
   - 標準差是否合理（不要太大）？

#### 2. **B 類（Info Loss）分析**
   - CoT 的 token 數通常較高
   - CoN 壓縮後，token 數明顯降低
   - **假設**: token 數越低，B 類的準確率越低（信息丟失）

#### 3. **C 類（Structure Gain）分析**
   - CoT 的 token 數可能非常高（超過有效推理長度）
   - CoN 壓縮後，token 數降到合理範圍
   - **假設**: CoT token 數過高時，壓縮反而有幫助

#### 4. **最佳壓縮程度**
   - 結合 token 分析和準確率分析
   - 找到在 B 類和 C 類上都表現良好的平衡點

## 📈 結合準確率分析

token 分析應該與準確率分析結合使用：

```bash
# 1. Token 分析
./analyze_con_tokens.sh

# 2. 準確率分析
./compare_bc_quick.sh

# 3. 詳細分析（含問題類型）
./analyze_bc_detailed.sh
```

這樣可以同時看到：
- 每個版本使用了多少 tokens
- 每個版本的答題準確率
- 在不同問題類型上的表現

## 🎯 實驗驗證流程

### 完整流程

1. **生成不同壓縮程度的結果**（已完成或進行中）
   ```bash
   ./run_experiment.sh -d oracle_bc -m fullhistory \
     --model llama3.1:8b-128k -t con \
     --con-prompt prompts/con/1500_2k.txt --skip-retrieval
   
   ./run_experiment.sh -d oracle_bc -m fullhistory \
     --model llama3.1:8b-128k -t con \
     --con-prompt prompts/con/2500_3k.txt --skip-retrieval
   ```

2. **Token 分析**
   ```bash
   ./analyze_con_tokens.sh
   ```

3. **準確率比較**
   ```bash
   ./compare_bc_quick.sh
   ./analyze_bc_detailed.sh
   ```

4. **綜合分析**
   - 查看 token 圖表，確認壓縮效果
   - 查看準確率圖表，確認答題表現
   - 找出最佳平衡點

## 💡 預期發現

如果假設正確，應該看到：

### B 類（CoT 對，CoN 錯）
- CoT 使用較多 tokens（但仍在有效範圍內）
- CoN 壓縮程度越大，準確率越低
- **原因**: 壓縮丟失了關鍵信息

### C 類（CoT 錯，CoN 對）
- CoT 使用非常多 tokens（超過有效推理長度）
- CoN 壓縮後，準確率提高
- 適度壓縮（如 2500-3000 tokens）可能最優
- **原因**: 壓縮幫助模型聚焦關鍵信息

### 最佳版本
- 在 B 類上損失最小
- 在 C 類上收益最大
- 總體準確率最高（B+C）

## 📝 注意事項

1. **確保實驗完成**: 運行分析前，確保所有 CoN 版本的生成和評估都已完成
2. **不要同時運行**: 避免同時運行多個實驗，以免文件混淆
3. **驗證 token 數**: 如果 token 數不符合預期，檢查是否有文件錯誤
4. **結合多個視角**: token 分析只是一部分，需要結合準確率和問題類型進行綜合分析

## 🔗 相關工具

- `./compare_bc_quick.sh`: 快速比較準確率
- `./analyze_bc_detailed.sh`: 詳細分析（含問題類型分布）
- `./analyze_con_tokens.sh`: Token 使用分析（本工具）


