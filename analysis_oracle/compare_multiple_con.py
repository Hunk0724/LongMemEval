#!/usr/bin/env python3
"""
比較多個 CoN 版本的結果
支援比較 CoT 和多個不同壓縮程度的 CoN
"""

import json
import argparse
from pathlib import Path
from collections import defaultdict

def load_eval_results(eval_file):
    """載入評估結果"""
    results = {}
    with open(eval_file, 'r', encoding='utf-8') as f:
        for line in f:
            entry = json.loads(line)
            qid = entry['question_id']
            is_correct = entry.get('autoeval_label', {}).get('label', False)
            results[qid] = {
                'is_correct': is_correct,
                'hypothesis': entry['hypothesis'],
                'prompt': entry.get('prompt', ''),
                'question_type': entry.get('question_type', 'unknown')
            }
    return results

def load_reference(ref_file):
    """載入參考資料"""
    ref_data = {}
    try:
        with open(ref_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except:
        with open(ref_file, 'r', encoding='utf-8') as f:
            data = [json.loads(line) for line in f]
    
    for entry in data:
        qid = entry['question_id']
        ref_data[qid] = {
            'question': entry['question'],
            'answer': entry['answer'],
            'question_type': entry['question_type'],
            'evidence_count': len(entry.get('haystack_session_ids', []))
        }
    return ref_data

def compare_results(cot_results, con_results_dict, ref_data):
    """比較 CoT 和多個 CoN 版本的結果"""
    
    # 分類統計
    categories = {name: defaultdict(list) for name in con_results_dict.keys()}
    
    for qid in cot_results.keys():
        cot_correct = cot_results[qid]['is_correct']
        
        for con_name, con_results in con_results_dict.items():
            if qid not in con_results:
                continue
            
            con_correct = con_results[qid]['is_correct']
            
            # 分類
            if cot_correct and con_correct:
                category = 'A_Easy'
            elif cot_correct and not con_correct:
                category = 'B_InfoLoss'
            elif not cot_correct and con_correct:
                category = 'C_StructureGain'
            else:
                category = 'D_Hard'
            
            categories[con_name][category].append({
                'question_id': qid,
                'question': ref_data[qid]['question'],
                'answer': ref_data[qid]['answer'],
                'question_type': ref_data[qid]['question_type'],
                'evidence_count': ref_data[qid]['evidence_count'],
                'cot_hypothesis': cot_results[qid]['hypothesis'],
                'con_hypothesis': con_results[qid]['hypothesis']
            })
    
    return categories

def print_comparison_table(categories, con_results_dict):
    """列印比較表格"""
    
    print("\n" + "=" * 100)
    print("CoT vs 多個 CoN 版本比較")
    print("=" * 100)
    
    # 表頭
    print(f"\n{'類別':<20} {'說明':<30}", end='')
    for con_name in categories.keys():
        print(f" {con_name:<15}", end='')
    print()
    print("-" * 100)
    
    # 各類別統計
    category_info = {
        'A_Easy': '兩者都對',
        'B_InfoLoss': 'CoT✓ CoN✗（資訊遺失）',
        'C_StructureGain': 'CoT✗ CoN✓（結構獲益）',
        'D_Hard': '兩者都錯'
    }
    
    for cat in ['A_Easy', 'B_InfoLoss', 'C_StructureGain', 'D_Hard']:
        print(f"{cat:<20} {category_info[cat]:<30}", end='')
        for con_name in categories.keys():
            count = len(categories[con_name][cat])
            print(f" {count:<15}", end='')
        print()
    
    print("-" * 100)
    
    # 總計和準確率
    print(f"{'總計':<20} {'':<30}", end='')
    for con_name in categories.keys():
        total = sum(len(categories[con_name][cat]) for cat in category_info.keys())
        print(f" {total:<15}", end='')
    print()
    
    print(f"{'準確率':<20} {'':<30}", end='')
    for con_name in categories.keys():
        total = sum(len(categories[con_name][cat]) for cat in category_info.keys())
        correct = len(categories[con_name]['A_Easy']) + len(categories[con_name]['C_StructureGain'])
        accuracy = (correct / total * 100) if total > 0 else 0
        print(f" {accuracy:.1f}%{' ':<10}", end='')
    print()
    
    print("=" * 100)

def print_detailed_stats(categories):
    """列印詳細統計"""
    
    for con_name, cats in categories.items():
        print(f"\n{'=' * 80}")
        print(f"詳細統計：{con_name}")
        print(f"{'=' * 80}")
        
        total = sum(len(cats[cat]) for cat in cats.keys())
        
        for cat in ['A_Easy', 'B_InfoLoss', 'C_StructureGain', 'D_Hard']:
            count = len(cats[cat])
            percentage = (count / total * 100) if total > 0 else 0
            print(f"\n{cat}: {count} 題 ({percentage:.1f}%)")
            
            # 按問題類型統計
            if count > 0:
                type_counts = defaultdict(int)
                for case in cats[cat]:
                    type_counts[case['question_type']] += 1
                
                print("  按問題類型:")
                for q_type, type_count in sorted(type_counts.items()):
                    type_percentage = (type_count / count * 100)
                    print(f"    {q_type}: {type_count} 題 ({type_percentage:.1f}%)")

def main():
    parser = argparse.ArgumentParser(description='比較 CoT 和多個 CoN 版本的結果')
    parser.add_argument('--cot-result', type=str, required=True, help='CoT 評估結果檔案')
    parser.add_argument('--con-results', type=str, nargs='+', required=True, 
                       help='CoN 評估結果檔案（可指定多個）')
    parser.add_argument('--con-names', type=str, nargs='+', 
                       help='CoN 版本名稱（與 --con-results 對應）')
    parser.add_argument('--reference', type=str, 
                       default='data/longmemeval_oracle_bc_only.json',
                       help='參考資料檔案')
    parser.add_argument('--output-dir', type=str, default='analysis_oracle',
                       help='輸出目錄')
    
    args = parser.parse_args()
    
    # 如果沒有指定名稱，從檔案路徑提取
    if args.con_names is None:
        args.con_names = []
        for con_file in args.con_results:
            # 從檔名中提取 CoN 版本（尋找 _con 後面的部分）
            filename = Path(con_file).stem
            if '_con' in filename:
                con_version = filename.split('_con')[1].split('_testlog')[0]
                args.con_names.append(f"CoN_{con_version}")
            else:
                args.con_names.append(Path(con_file).stem)
    
    # 載入資料
    print("載入評估結果...")
    cot_results = load_eval_results(args.cot_result)
    print(f"✅ CoT: {len(cot_results)} 題")
    
    con_results_dict = {}
    for con_file, con_name in zip(args.con_results, args.con_names):
        con_results = load_eval_results(con_file)
        con_results_dict[con_name] = con_results
        print(f"✅ {con_name}: {len(con_results)} 題")
    
    # 載入參考資料
    print(f"\n載入參考資料: {args.reference}")
    ref_data = load_reference(args.reference)
    print(f"✅ 參考資料: {len(ref_data)} 題")
    
    # 比較結果
    print("\n分析中...")
    categories = compare_results(cot_results, con_results_dict, ref_data)
    
    # 列印比較表格
    print_comparison_table(categories, con_results_dict)
    
    # 列印詳細統計
    print_detailed_stats(categories)
    
    # 儲存結果
    output_dir = Path(args.output_dir)
    output_dir.mkdir(exist_ok=True)
    
    for con_name, cats in categories.items():
        for cat, cases in cats.items():
            if len(cases) > 0:
                safe_name = con_name.replace('/', '_').replace(' ', '_')
                output_file = output_dir / f"{safe_name}_{cat}_questions.jsonl"
                with open(output_file, 'w', encoding='utf-8') as f:
                    for case in cases:
                        f.write(json.dumps(case, ensure_ascii=False) + '\n')
                print(f"\n✅ 已儲存: {output_file}")
    
    print("\n" + "=" * 80)
    print("分析完成！")
    print("=" * 80)

if __name__ == "__main__":
    main()

