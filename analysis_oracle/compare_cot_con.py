#!/usr/bin/env python3
"""
對比 Oracle CoT 和 CoN 的結果，分析 CoN 壓縮對答題的影響

分類：
A. 強勢區 (Easy): CoT ✅ 對, CoN ✅ 對 - 題目簡單，證據明確，壓縮無損
B. 壓縮受災區 (Info Loss): CoT ✅ 對, CoN ❌ 錯 - CoN 造成資訊遺失
C. 結構獲益區 (Structure Gain): CoT ❌ 錯, CoN ✅ 對 - CoN 幫忙釐清邏輯
D. 推理盲區 (Hard): CoT ❌ 錯, CoN ❌ 錯 - 模型推理能力不足
"""

import json
from pathlib import Path
from collections import defaultdict

def load_eval_results(eval_file):
    """載入評估結果"""
    results = {}
    with open(eval_file, 'r', encoding='utf-8') as f:
        for line in f:
            entry = json.loads(line)
            question_id = entry['question_id']
            results[question_id] = {
                'is_correct': entry['is_correct'],
                'llm_output': entry.get('llm_output', ''),
                'eval_reasoning': entry.get('eval_reasoning', '')
            }
    return results

def load_reference(ref_file):
    """載入參考答案"""
    with open(ref_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    ref_dict = {}
    for entry in data:
        question_id = entry['question_id']
        ref_dict[question_id] = {
            'question': entry['question'],
            'question_type': entry['question_type'],
            'correct_answer': entry.get('answer', entry.get('correct_answer', '')),
            'evidence_count': len(entry.get('answer_session_ids', entry.get('haystack_session_ids', []))),
            'answer_session_ids': entry.get('answer_session_ids', entry.get('haystack_session_ids', []))
        }
    return ref_dict

def categorize_questions(cot_results, con_results, ref_data):
    """將問題分成四類"""
    categories = {
        'A_Easy': [],           # CoT ✅, CoN ✅
        'B_InfoLoss': [],       # CoT ✅, CoN ❌
        'C_StructureGain': [],  # CoT ❌, CoN ✅
        'D_Hard': []            # CoT ❌, CoN ❌
    }
    
    for qid in cot_results:
        if qid not in con_results:
            continue
        
        cot_correct = cot_results[qid]['is_correct']
        con_correct = con_results[qid]['is_correct']
        
        if cot_correct and con_correct:
            categories['A_Easy'].append(qid)
        elif cot_correct and not con_correct:
            categories['B_InfoLoss'].append(qid)
        elif not cot_correct and con_correct:
            categories['C_StructureGain'].append(qid)
        else:
            categories['D_Hard'].append(qid)
    
    return categories

def analyze_by_question_type(categories, ref_data):
    """按問題類型統計各分類"""
    stats = {}
    
    for cat_name, qids in categories.items():
        type_counts = defaultdict(int)
        for qid in qids:
            q_type = ref_data[qid]['question_type']
            type_counts[q_type] += 1
        stats[cat_name] = dict(type_counts)
    
    return stats

def analyze_by_evidence_count(categories, ref_data):
    """按證據數量統計各分類"""
    stats = {}
    
    for cat_name, qids in categories.items():
        evidence_counts = defaultdict(int)
        for qid in qids:
            ev_count = ref_data[qid]['evidence_count']
            if ev_count == 1:
                evidence_counts['Single'] += 1
            else:
                evidence_counts[f'{ev_count} Evidence'] += 1
        stats[cat_name] = dict(evidence_counts)
    
    return stats

def generate_markdown_report(categories, ref_data, cot_results, con_results, output_file):
    """生成 Markdown 分析報告"""
    
    total = sum(len(qids) for qids in categories.values())
    
    # 按問題類型統計
    type_stats = analyze_by_question_type(categories, ref_data)
    
    # 按證據數量統計
    evidence_stats = analyze_by_evidence_count(categories, ref_data)
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("# Oracle CoT vs CoN 對比分析\n\n")
        f.write("## 📊 整體分類統計\n\n")
        f.write("| 分類 | CoT | CoN | 數量 | 佔比 | 初步解讀 |\n")
        f.write("|------|-----|-----|------|------|----------|\n")
        
        categories_info = [
            ('A_Easy', '✅ 對', '✅ 對', '強勢區 (Easy)', '題目簡單，證據明確，壓縮無損'),
            ('B_InfoLoss', '✅ 對', '❌ 錯', '壓縮受災區 (Info Loss)', '**CoN 造成資訊遺失**'),
            ('C_StructureGain', '❌ 錯', '✅ 對', '結構獲益區 (Structure Gain)', 'CoN 幫忙釐清邏輯'),
            ('D_Hard', '❌ 錯', '❌ 錯', '推理盲區 (Hard)', '模型推理能力不足')
        ]
        
        for cat_key, cot_status, con_status, cat_name, interpretation in categories_info:
            count = len(categories[cat_key])
            percentage = count / total * 100
            f.write(f"| **{cat_name}** | {cot_status} | {con_status} | {count} | {percentage:.1f}% | {interpretation} |\n")
        
        f.write(f"\n**總計**: {total} 題\n\n")
        
        # 關鍵發現
        info_loss_count = len(categories['B_InfoLoss'])
        structure_gain_count = len(categories['C_StructureGain'])
        net_loss = info_loss_count - structure_gain_count
        
        f.write("## 🎯 關鍵發現\n\n")
        f.write(f"### CoN 壓縮的影響\n\n")
        f.write(f"- **資訊遺失**: {info_loss_count} 題 (CoT 對 → CoN 錯)\n")
        f.write(f"- **結構獲益**: {structure_gain_count} 題 (CoT 錯 → CoN 對)\n")
        f.write(f"- **淨損失**: {net_loss} 題\n\n")
        
        if net_loss > 0:
            f.write(f"⚠️ **CoN 壓縮造成了淨損失**，有 {net_loss} 題因為壓縮而答錯。\n\n")
        elif net_loss < 0:
            f.write(f"✅ **CoN 壓縮帶來了淨收益**，有 {-net_loss} 題因為壓縮而答對。\n\n")
        else:
            f.write(f"➡️ **CoN 壓縮影響持平**，資訊遺失與結構獲益相抵。\n\n")
        
        # 準確率對比
        cot_acc = (len(categories['A_Easy']) + len(categories['B_InfoLoss'])) / total
        con_acc = (len(categories['A_Easy']) + len(categories['C_StructureGain'])) / total
        
        f.write(f"### 準確率對比\n\n")
        f.write(f"- **CoT (Baseline)**: {cot_acc:.2%} ({len(categories['A_Easy']) + len(categories['B_InfoLoss'])}/{total})\n")
        f.write(f"- **CoN (Compressed)**: {con_acc:.2%} ({len(categories['A_Easy']) + len(categories['C_StructureGain'])}/{total})\n")
        f.write(f"- **差異**: {(cot_acc - con_acc):.2%}\n\n")
        
        # 按問題類型分析
        f.write("## 📋 按問題類型分析\n\n")
        
        # 收集所有問題類型
        all_types = set()
        for stats in type_stats.values():
            all_types.update(stats.keys())
        all_types = sorted(all_types)
        
        f.write("| 問題類型 | A. 強勢區 | B. 壓縮受災區 | C. 結構獲益區 | D. 推理盲區 | 總計 |\n")
        f.write("|----------|-----------|---------------|---------------|-------------|------|\n")
        
        type_totals = defaultdict(int)
        for qid in cot_results:
            if qid in ref_data:
                type_totals[ref_data[qid]['question_type']] += 1
        
        for q_type in all_types:
            a = type_stats['A_Easy'].get(q_type, 0)
            b = type_stats['B_InfoLoss'].get(q_type, 0)
            c = type_stats['C_StructureGain'].get(q_type, 0)
            d = type_stats['D_Hard'].get(q_type, 0)
            total_type = type_totals[q_type]
            f.write(f"| `{q_type}` | {a} | {b} | {c} | {d} | {total_type} |\n")
        
        f.write("\n")
        
        # 按證據數量分析
        f.write("## 🔍 按證據數量分析\n\n")
        f.write("| 證據數量 | A. 強勢區 | B. 壓縮受災區 | C. 結構獲益區 | D. 推理盲區 |\n")
        f.write("|----------|-----------|---------------|---------------|-------------|\n")
        
        # 收集所有證據數量類型
        all_evidence_types = set()
        for stats in evidence_stats.values():
            all_evidence_types.update(stats.keys())
        
        # 排序：Single 在前，然後按數字排序
        def sort_key(x):
            if x == 'Single':
                return (0, 0)
            else:
                num = int(x.split()[0])
                return (1, num)
        
        all_evidence_types = sorted(all_evidence_types, key=sort_key)
        
        for ev_type in all_evidence_types:
            a = evidence_stats['A_Easy'].get(ev_type, 0)
            b = evidence_stats['B_InfoLoss'].get(ev_type, 0)
            c = evidence_stats['C_StructureGain'].get(ev_type, 0)
            d = evidence_stats['D_Hard'].get(ev_type, 0)
            f.write(f"| {ev_type} | {a} | {b} | {c} | {d} |\n")
        
        f.write("\n")
        
        # 詳細案例列表
        f.write("## 📝 詳細案例列表\n\n")
        
        for cat_key, _, _, cat_name, _ in categories_info:
            qids = categories[cat_key]
            if not qids:
                continue
            
            f.write(f"### {cat_name} ({len(qids)} 題)\n\n")
            
            # 按問題類型分組
            by_type = defaultdict(list)
            for qid in qids:
                q_type = ref_data[qid]['question_type']
                by_type[q_type].append(qid)
            
            for q_type in sorted(by_type.keys()):
                type_qids = by_type[q_type]
                f.write(f"#### {q_type} ({len(type_qids)} 題)\n\n")
                
                for qid in type_qids[:10]:  # 每個類型最多顯示 10 題
                    ref = ref_data[qid]
                    f.write(f"**Question ID**: `{qid}`\n\n")
                    f.write(f"- **問題**: {ref['question']}\n")
                    f.write(f"- **正確答案**: {ref['correct_answer']}\n")
                    f.write(f"- **證據數量**: {ref['evidence_count']}\n")
                    f.write(f"- **CoT 輸出**: {cot_results[qid]['llm_output'][:200]}...\n")
                    f.write(f"- **CoN 輸出**: {con_results[qid]['llm_output'][:200]}...\n")
                    f.write("\n---\n\n")
                
                if len(type_qids) > 10:
                    f.write(f"*（還有 {len(type_qids) - 10} 題，已省略）*\n\n")
        
        f.write("\n## 🎯 分析建議\n\n")
        f.write("### 重點關注：B. 壓縮受災區\n\n")
        f.write("這些題目是 **CoN 造成資訊遺失** 的直接證據。建議：\n\n")
        f.write("1. 查看 `error_analysis.jsonl` 中這些題目的完整 prompt\n")
        f.write("2. 對比 CoT 和 CoN 的 prompt，找出遺失的關鍵資訊\n")
        f.write("3. 分析哪些類型的資訊容易被 CoN 遺失：\n")
        f.write("   - 時間資訊？\n")
        f.write("   - 數字資訊？\n")
        f.write("   - 多跳推理的中間步驟？\n")
        f.write("   - 變化資訊（例如：從 A 改成 B）？\n\n")
        
        f.write("### 次要關注：C. 結構獲益區\n\n")
        f.write("這些題目顯示 CoN 可能幫助模型：\n\n")
        f.write("1. 過濾無關資訊\n")
        f.write("2. 釐清邏輯結構\n")
        f.write("3. 或者只是偶然猜對\n\n")
        f.write("建議查看這些案例，判斷是真正的結構獲益還是偶然。\n\n")

def export_category_jsonl(categories, ref_data, cot_results, con_results, output_dir):
    """匯出各分類的詳細 JSONL"""
    
    for cat_key, qids in categories.items():
        output_file = output_dir / f"{cat_key}_questions.jsonl"
        
        with open(output_file, 'w', encoding='utf-8') as f:
            for qid in qids:
                entry = {
                    'question_id': qid,
                    'question': ref_data[qid]['question'],
                    'question_type': ref_data[qid]['question_type'],
                    'correct_answer': ref_data[qid]['correct_answer'],
                    'evidence_count': ref_data[qid]['evidence_count'],
                    'answer_session_ids': ref_data[qid]['answer_session_ids'],
                    'cot': {
                        'is_correct': cot_results[qid]['is_correct'],
                        'llm_output': cot_results[qid]['llm_output'],
                        'eval_reasoning': cot_results[qid]['eval_reasoning']
                    },
                    'con': {
                        'is_correct': con_results[qid]['is_correct'],
                        'llm_output': con_results[qid]['llm_output'],
                        'eval_reasoning': con_results[qid]['eval_reasoning']
                    }
                }
                f.write(json.dumps(entry, ensure_ascii=False) + '\n')
        
        print(f"✓ 已匯出: {output_file} ({len(qids)} 題)")

def main():
    # 檔案路徑
    base_dir = Path(__file__).parent.parent
    
    cot_eval_file = base_dir / "analysis_results/oracle_fullhistory_cot/error_analysis.jsonl"
    con_eval_file = base_dir / "analysis_results/oracle_fullhistory_con_prompt/error_analysis.jsonl"
    ref_file = base_dir / "data/longmemeval_oracle.json"
    
    output_dir = base_dir / "analysis_oracle"
    output_dir.mkdir(exist_ok=True)
    
    print("載入評估結果...")
    
    # 載入 CoT 結果（包含所有題目）
    cot_all = {}
    cot_eval_path = base_dir / "generation_logs/fullhistory_stella_userfact/llama3.1-8b-128k/cot/longmemeval_oracle.json_testlog_top1000context_jsonformat_useronlyfalse_20251215-0646.jsonl.eval-results-gpt-4o-mini"
    with open(cot_eval_path, 'r', encoding='utf-8') as f:
        for line in f:
            entry = json.loads(line)
            qid = entry['question_id']
            # 處理不同的評估結果格式
            if 'is_correct' in entry:
                is_correct = entry['is_correct']
            elif 'autoeval_label' in entry:
                label = entry['autoeval_label'].get('label', False)
                # label 可能是布林值或字串
                is_correct = label if isinstance(label, bool) else (label == 'correct')
            else:
                is_correct = False
            
            cot_all[qid] = {
                'is_correct': is_correct,
                'llm_output': entry.get('hypothesis', entry.get('llm_output', '')),
                'eval_reasoning': entry.get('autoeval_label', {}).get('reasoning', entry.get('eval_reasoning', ''))
            }
    
    # 載入 CoN 結果（包含所有題目）
    con_all = {}
    con_eval_path = base_dir / "generation_logs/fullhistory_stella_userfact/llama3.1-8b-128k/con/longmemeval_oracle.json_testlog_top1000context_jsonformat_useronlyfalse_20251215-1521.jsonl.eval-results-gpt-4o-mini"
    with open(con_eval_path, 'r', encoding='utf-8') as f:
        for line in f:
            entry = json.loads(line)
            qid = entry['question_id']
            # 處理不同的評估結果格式
            if 'is_correct' in entry:
                is_correct = entry['is_correct']
            elif 'autoeval_label' in entry:
                label = entry['autoeval_label'].get('label', False)
                # label 可能是布林值或字串
                is_correct = label if isinstance(label, bool) else (label == 'correct')
            else:
                is_correct = False
            
            con_all[qid] = {
                'is_correct': is_correct,
                'llm_output': entry.get('hypothesis', entry.get('llm_output', '')),
                'eval_reasoning': entry.get('autoeval_label', {}).get('reasoning', entry.get('eval_reasoning', ''))
            }
    
    print(f"✓ CoT 結果: {len(cot_all)} 題")
    print(f"✓ CoN 結果: {len(con_all)} 題")
    
    # 載入參考答案
    print("載入參考答案...")
    ref_data = load_reference(ref_file)
    print(f"✓ 參考答案: {len(ref_data)} 題")
    
    # 分類
    print("\n分類問題...")
    categories = categorize_questions(cot_all, con_all, ref_data)
    
    for cat_name, qids in categories.items():
        print(f"  {cat_name}: {len(qids)} 題")
    
    # 生成報告
    print("\n生成分析報告...")
    report_file = output_dir / "cot_vs_con_comparison.md"
    generate_markdown_report(categories, ref_data, cot_all, con_all, report_file)
    print(f"✓ 報告已儲存: {report_file}")
    
    # 匯出各分類的 JSONL
    print("\n匯出各分類的詳細資料...")
    export_category_jsonl(categories, ref_data, cot_all, con_all, output_dir)
    
    print("\n✅ 分析完成！")
    print(f"\n請查看: {output_dir}/cot_vs_con_comparison.md")

if __name__ == "__main__":
    main()

