#!/usr/bin/env python3
"""
從完整的 LongMemEval 測試集中提取 B 類和 C 類的題目
生成一個小型測試集（166 題），用於快速驗證 CoN 壓縮程度的影響
"""

import json
from pathlib import Path

def load_categories(base_dir):
    """載入 B 類和 C 類問題"""
    categories = {}
    for cat in ['B_InfoLoss', 'C_StructureGain']:
        file_path = base_dir / f"{cat}_questions.jsonl"
        cases = []
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                cases.append(json.loads(line))
        categories[cat] = cases
    return categories

def load_original_testset(testset_path):
    """載入原始測試集（JSON 數組格式）"""
    with open(testset_path, 'r', encoding='utf-8') as f:
        questions = json.load(f)
    return questions

def create_bc_testset(original_questions, b_questions, c_questions):
    """創建只包含 B 類和 C 類的測試集"""
    
    # 收集所有 B 類和 C 類的 question_id
    bc_question_ids = set()
    for case in b_questions:
        bc_question_ids.add(case['question_id'])
    for case in c_questions:
        bc_question_ids.add(case['question_id'])
    
    print(f"B 類題目數: {len(b_questions)}")
    print(f"C 類題目數: {len(c_questions)}")
    print(f"總計: {len(bc_question_ids)} 題")
    
    # 從原始測試集中篩選出 B 類和 C 類的題目
    bc_questions = []
    
    for question in original_questions:
        if question['question_id'] in bc_question_ids:
            bc_questions.append(question)
    
    print(f"\n篩選後的題目數: {len(bc_questions)}")
    
    return bc_questions

def main():
    base_dir = Path(__file__).parent.parent
    analysis_dir = base_dir / "analysis_oracle"
    
    print("=" * 60)
    print("創建 B+C 類測試集")
    print("=" * 60)
    
    # 載入分類資料
    print("\n1. 載入 B 類和 C 類問題...")
    categories = load_categories(analysis_dir)
    b_questions = categories['B_InfoLoss']
    c_questions = categories['C_StructureGain']
    
    # 載入原始測試集
    print("\n2. 載入原始測試集...")
    original_testset = base_dir / "data/longmemeval_oracle.json"
    original_questions = load_original_testset(original_testset)
    print(f"原始測試集題目數: {len(original_questions)}")
    
    # 創建 B+C 測試集
    print("\n3. 創建 B+C 測試集...")
    bc_questions = create_bc_testset(original_questions, b_questions, c_questions)
    
    # 儲存新測試集（JSON 數組格式，與原始格式一致）
    output_path = base_dir / "data/longmemeval_oracle_bc_only.json"
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(bc_questions, f, ensure_ascii=False, indent=4)
    
    print(f"\n✅ B+C 測試集已儲存: {output_path}")
    
    # 統計資訊
    print("\n" + "=" * 60)
    print("測試集統計")
    print("=" * 60)
    print(f"B 類（CoT✓ CoN✗）: {len(b_questions)} 題")
    print(f"C 類（CoT✗ CoN✓）: {len(c_questions)} 題")
    print(f"總計: {len(bc_questions)} 題")
    
    # 按問題類型統計
    print("\n按問題類型統計:")
    type_counts = {}
    for question in bc_questions:
        q_type = question['question_type']
        type_counts[q_type] = type_counts.get(q_type, 0) + 1
    
    for q_type, count in sorted(type_counts.items()):
        print(f"  {q_type}: {count} 題")
    
    # 創建使用說明
    readme_path = analysis_dir / "BC_TESTSET_README.md"
    with open(readme_path, 'w', encoding='utf-8') as f:
        f.write("# B+C 類測試集使用說明\n\n")
        f.write("## 📋 測試集概述\n\n")
        f.write(f"- **檔案**: `data/longmemeval_oracle_bc_only.json`\n")
        f.write(f"- **格式**: JSON 數組（與原始測試集格式一致）\n")
        f.write(f"- **題目數**: {len(bc_questions)} 題\n")
        f.write(f"- **B 類（CoT✓ CoN✗）**: {len(b_questions)} 題\n")
        f.write(f"- **C 類（CoT✗ CoN✓）**: {len(c_questions)} 題\n\n")
        
        f.write("## 🎯 使用目的\n\n")
        f.write("這個測試集專門用於驗證 **CoN 壓縮程度** 的影響：\n\n")
        f.write("- **B 類**: 測試是否能減少「過度壓縮」導致的資訊遺失\n")
        f.write("- **C 類**: 測試是否仍能保持「長文本修復」的效果\n\n")
        
        f.write("## 🔬 實驗設計\n\n")
        f.write("### 實驗組\n\n")
        f.write("1. **CoT（對照組）**: 無壓縮\n")
        f.write("2. **CoN_light（輕度壓縮）**: 壓縮到 ~4K tokens（保留 50-60%）\n")
        f.write("3. **CoN_medium（中度壓縮）**: 壓縮到 ~2K tokens（保留 30-40%）\n")
        f.write("4. **CoN_heavy（重度壓縮）**: 壓縮到 ~500 tokens（保留 5-10%，當前設定）\n\n")
        
        f.write("### 觀察指標\n\n")
        f.write("| 實驗組 | B 類準確率 | C 類準確率 | 總準確率 | 說明 |\n")
        f.write("|--------|-----------|-----------|---------|------|\n")
        f.write("| CoT | 100% | 0% | 54.2% | 基準線 |\n")
        f.write("| CoN_light | ? | ? | ? | 期望：B↑ C保持 |\n")
        f.write("| CoN_medium | ? | ? | ? | 期望：B↑ C保持 |\n")
        f.write("| CoN_heavy | 0% | 100% | 45.8% | 當前結果 |\n\n")
        
        f.write("### 成功標準\n\n")
        f.write("- **理想結果**: 找到一個壓縮程度，使得 B 類和 C 類都能答對（總準確率 > 54.2%）\n")
        f.write("- **次佳結果**: B 類準確率提升，C 類準確率略降，但總準確率提升\n")
        f.write("- **失敗結果**: 所有壓縮程度都導致 B 類或 C 類大量失敗\n\n")
        
        f.write("## 🚀 執行實驗\n\n")
        f.write("### 1. 使用 B+C 測試集執行實驗\n\n")
        f.write("```bash\n")
        f.write("# 修改測試集路徑為 B+C 測試集\n")
        f.write("./run_experiment.sh -d oracle_bc -m fullhistory --model llama3.1:8b-128k -t cot\n")
        f.write("./run_experiment.sh -d oracle_bc -m fullhistory --model llama3.1:8b-128k -t con\n")
        f.write("```\n\n")
        
        f.write("### 2. 修改 CoN 壓縮程度（需要修改代碼）\n\n")
        f.write("在 `src/generation/run_generation.py` 中修改 CoN prompt，例如：\n\n")
        f.write("```python\n")
        f.write("# 輕度壓縮版本\n")
        f.write('con_prompt = "Write detailed reading notes (approximately 3000-4000 tokens) to extract all relevant user information..."\n\n')
        f.write("# 中度壓縮版本\n")
        f.write('con_prompt = "Write concise reading notes (approximately 1500-2000 tokens) to extract key user information..."\n')
        f.write("```\n\n")
        
        f.write("### 3. 分析結果\n\n")
        f.write("```bash\n")
        f.write("# 使用現有的分析工具\n")
        f.write("python3 analysis_oracle/compare_cot_con.py \\\n")
        f.write("  --cot-result evaluation_logs/oracle_bc_fullhistory_cot/..._eval.jsonl \\\n")
        f.write("  --con-result evaluation_logs/oracle_bc_fullhistory_con/..._eval.jsonl\n")
        f.write("```\n\n")
        
        f.write("## 📊 預期時間成本\n\n")
        f.write(f"- **完整測試集**: 500 題 × 3 種設定 = 1500 次推理\n")
        f.write(f"- **B+C 測試集**: {len(bc_questions)} 題 × 3 種設定 = {len(bc_questions) * 3} 次推理\n")
        f.write(f"- **時間節省**: 約 {(1 - len(bc_questions) / 500) * 100:.1f}%\n\n")
        
        f.write("## ⚠️ 注意事項\n\n")
        f.write("1. **Oracle 模式**: 這個測試集使用 Oracle Full History，每個問題都包含完整的對話歷史\n")
        f.write("2. **結果可推廣性**: 在 B+C 上的結果應該能代表整體趨勢\n")
        f.write("3. **最終驗證**: 找到最佳設定後，仍建議在完整測試集上驗證\n")
    
    print(f"\n✅ 使用說明已儲存: {readme_path}")
    print("\n" + "=" * 60)
    print("下一步:")
    print("  1. 查看 BC_TESTSET_README.md 了解使用方法")
    print("  2. 使用 data/longmemeval_oracle_bc_only.json 執行實驗")
    print("  3. 比較不同 CoN 壓縮程度的效果")
    print("=" * 60)

if __name__ == "__main__":
    main()

