#!/usr/bin/env python3
"""
對比 RAG+UF+CoT 和 RAG+UF+CoN 的結果，分析 CoN 壓縮對答題的影響

分類：
A. 強勢區 (Easy): CoT ✅ 對, CoN ✅ 對 - 題目簡單，證據明確，壓縮無損
B. 壓縮受災區 (Info Loss): CoT ✅ 對, CoN ❌ 錯 - CoN 造成資訊遺失
C. 結構獲益區 (Structure Gain): CoT ❌ 錯, CoN ✅ 對 - CoN 幫忙釐清邏輯
D. 推理盲區 (Hard): CoT ❌ 錯, CoN ❌ 錯 - 模型推理能力不足
"""

import json
import sys
from pathlib import Path
from collections import defaultdict

def load_eval_results(eval_file):
    """載入評估結果"""
    results = {}
    with open(eval_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
                question_id = entry['question_id']
                # 支持兩種格式
                is_correct = False
                if 'is_correct' in entry:
                    is_correct = entry['is_correct']
                elif 'autoeval_label' in entry:
                    is_correct = entry['autoeval_label'].get('label', False)
                
                results[question_id] = {
                    'is_correct': is_correct,
                    'llm_output': entry.get('llm_output', entry.get('hypothesis', '')),
                    'eval_reasoning': entry.get('eval_reasoning', '')
                }
            except (json.JSONDecodeError, KeyError) as e:
                print(f"Warning: Failed to parse line in {eval_file}: {e}", file=sys.stderr)
                continue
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
            'question_type': entry.get('question_type', 'unknown'),
            'correct_answer': entry.get('answer', entry.get('correct_answer', '')),
            'evidence_count': len(entry.get('answer_session_ids', entry.get('haystack_session_ids', [])))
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
        if qid not in ref_data:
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

def save_categories(categories, ref_data, cot_results, con_results, output_dir):
    """保存四類問題到文件"""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    for cat_name, qids in categories.items():
        output_file = output_dir / f"{cat_name}_questions.jsonl"
        with open(output_file, 'w', encoding='utf-8') as f:
            for qid in qids:
                entry = {
                    'question_id': qid,
                    'question': ref_data[qid]['question'],
                    'question_type': ref_data[qid]['question_type'],
                    'correct_answer': ref_data[qid]['correct_answer'],
                    'evidence_count': ref_data[qid]['evidence_count'],
                    'cot_correct': cot_results[qid]['is_correct'],
                    'con_correct': con_results[qid]['is_correct'],
                    'cot_output': cot_results[qid]['llm_output'],
                    'con_output': con_results[qid]['llm_output'],
                    'cot_eval_reasoning': cot_results[qid].get('eval_reasoning', ''),
                    'con_eval_reasoning': con_results[qid].get('eval_reasoning', '')
                }
                f.write(json.dumps(entry, ensure_ascii=False) + '\n')
        print(f"✓ 已保存 {len(qids)} 題到 {output_file}")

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

def main():
    if len(sys.argv) < 5:
        print("用法: python3 compare_rag_cot_con.py <data_file> <cot_eval_file> <con_eval_file> <output_dir>")
        print("\n範例:")
        print("  python3 compare_rag_cot_con.py \\")
        print("    data/longmemeval_s_cleaned.json \\")
        print("    eval_logs/.../rag_uf_cot.jsonl \\")
        print("    eval_logs/.../rag_uf_con.jsonl \\")
        print("    analysis_RAG/rag_categories/")
        sys.exit(1)
    
    data_file = sys.argv[1]
    cot_eval_file = sys.argv[2]
    con_eval_file = sys.argv[3]
    output_dir = sys.argv[4]
    
    print("="*80)
    print("RAG+UF+CoT vs RAG+UF+CoN 對比分析")
    print("="*80)
    
    # 載入數據
    print("\n載入參考數據...")
    ref_data = load_reference(data_file)
    
    print(f"載入 CoT 評估結果: {cot_eval_file}")
    cot_results = load_eval_results(cot_eval_file)
    
    print(f"載入 CoN 評估結果: {con_eval_file}")
    con_results = load_eval_results(con_eval_file)
    
    # 分類問題
    print("\n分類問題...")
    categories = categorize_questions(cot_results, con_results, ref_data)
    
    # 統計
    total = sum(len(qids) for qids in categories.values())
    print(f"\n總問題數: {total}")
    print(f"  A. 強勢區 (Easy): {len(categories['A_Easy'])} 題")
    print(f"  B. 壓縮受災區 (Info Loss): {len(categories['B_InfoLoss'])} 題")
    print(f"  C. 結構獲益區 (Structure Gain): {len(categories['C_StructureGain'])} 題")
    print(f"  D. 推理盲區 (Hard): {len(categories['D_Hard'])} 題")
    
    # 保存分類結果
    print(f"\n保存分類結果到 {output_dir}...")
    save_categories(categories, ref_data, cot_results, con_results, output_dir)
    
    # 按問題類型統計
    type_stats = analyze_by_question_type(categories, ref_data)
    
    print("\n" + "="*80)
    print("按問題類型統計")
    print("="*80)
    
    # 收集所有問題類型
    all_types = set()
    for stats in type_stats.values():
        all_types.update(stats.keys())
    all_types = sorted(all_types)
    
    print(f"\n{'Question Type':<30} {'A. Easy':<12} {'B. Info Loss':<15} {'C. Structure Gain':<18} {'D. Hard':<12}")
    print("-"*100)
    
    for q_type in all_types:
        a = type_stats['A_Easy'].get(q_type, 0)
        b = type_stats['B_InfoLoss'].get(q_type, 0)
        c = type_stats['C_StructureGain'].get(q_type, 0)
        d = type_stats['D_Hard'].get(q_type, 0)
        print(f"{q_type:<30} {a:<12} {b:<15} {c:<18} {d:<12}")
    
    # 準確率
    cot_acc = (len(categories['A_Easy']) + len(categories['B_InfoLoss'])) / total * 100
    con_acc = (len(categories['A_Easy']) + len(categories['C_StructureGain'])) / total * 100
    
    print("\n" + "="*80)
    print("準確率對比")
    print("="*80)
    print(f"  RAG+UF+CoT: {cot_acc:.2f}% ({len(categories['A_Easy']) + len(categories['B_InfoLoss'])}/{total})")
    print(f"  RAG+UF+CoN: {con_acc:.2f}% ({len(categories['A_Easy']) + len(categories['C_StructureGain'])}/{total})")
    print(f"  差異: {con_acc - cot_acc:+.2f}%")
    
    # 關鍵發現
    info_loss_count = len(categories['B_InfoLoss'])
    structure_gain_count = len(categories['C_StructureGain'])
    net_loss = info_loss_count - structure_gain_count
    
    print("\n" + "="*80)
    print("關鍵發現")
    print("="*80)
    print(f"  資訊遺失: {info_loss_count} 題 (CoT 對 → CoN 錯)")
    print(f"  結構獲益: {structure_gain_count} 題 (CoT 錯 → CoN 對)")
    print(f"  淨影響: {net_loss:+d} 題")
    
    print(f"\n✅ 分析完成！分類結果已保存到 {output_dir}")

if __name__ == '__main__':
    main()


