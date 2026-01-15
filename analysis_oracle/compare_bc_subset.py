#!/usr/bin/env python3
"""
比較不同 CoN 版本在 B+C 測試集上的準確率
支援從完整 500 題結果中提取 B+C 類的子集進行比較
"""

import json
import argparse
from pathlib import Path
from collections import defaultdict

def load_bc_question_ids(bc_testset_file):
    """載入 B+C 測試集的 question_id"""
    question_ids = set()
    with open(bc_testset_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
        for entry in data:
            question_ids.add(entry['question_id'])
    return question_ids

def identify_bc_categories(cot_results, con_origin_results):
    """
    根據 CoT 和 CoN_origin 的結果，識別每個問題屬於 B 類還是 C 類
    B 類: CoT✓ CoN_origin✗
    C 類: CoT✗ CoN_origin✓
    """
    b_category = set()  # CoT 對，CoN_origin 錯
    c_category = set()  # CoT 錯，CoN_origin 對
    
    # 建立 question_id 到結果的映射
    cot_map = {q['question_id']: q['is_correct'] for q in cot_results['questions']}
    con_map = {q['question_id']: q['is_correct'] for q in con_origin_results['questions']}
    
    for qid in cot_map.keys():
        if qid in con_map:
            cot_correct = cot_map[qid]
            con_correct = con_map[qid]
            
            if cot_correct and not con_correct:
                b_category.add(qid)
            elif not cot_correct and con_correct:
                c_category.add(qid)
    
    return b_category, c_category

def load_eval_results(eval_file, bc_question_ids=None):
    """
    載入評估結果並計算準確率
    如果提供 bc_question_ids，則只統計這些題目
    """
    results = {
        'correct': 0,
        'total': 0,
        'by_type': defaultdict(lambda: {'correct': 0, 'total': 0}),
        'questions': []
    }
    
    with open(eval_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:  # 跳過空行
                continue
            entry = json.loads(line)
            question_id = entry['question_id']
            
            # 如果指定了 bc_question_ids，只處理這些題目
            if bc_question_ids and question_id not in bc_question_ids:
                continue
            
            is_correct = entry.get('autoeval_label', {}).get('label', False)
            q_type = entry.get('question_type', 'unknown')
            
            results['total'] += 1
            results['by_type'][q_type]['total'] += 1
            
            if is_correct:
                results['correct'] += 1
                results['by_type'][q_type]['correct'] += 1
            
            results['questions'].append({
                'question_id': question_id,
                'question_type': q_type,
                'is_correct': is_correct,
                'hypothesis': entry['hypothesis']
            })
    
    return results

def print_comparison(results_dict, bc_count, b_category=None, c_category=None):
    """列印比較結果"""
    
    print("\n" + "=" * 100)
    print(f"B+C 測試集準確率比較（{bc_count} 題）")
    print("=" * 100)
    
    # 計算每個版本的準確率
    accuracies = {}
    for name, results in results_dict.items():
        accuracy = (results['correct'] / results['total'] * 100) if results['total'] > 0 else 0
        accuracies[name] = accuracy
    
    # 表頭
    print(f"\n{'版本':<25} {'正確':<10} {'總題數':<10} {'準確率':<15} {'說明':<30}")
    print("-" * 100)
    
    # CoT 基準線（如果有）
    if 'CoT' in results_dict:
        cot_acc = accuracies['CoT']
        print(f"{'CoT（基準線）':<25} {results_dict['CoT']['correct']:<10} {results_dict['CoT']['total']:<10} {cot_acc:<14.1f}% 原 B 類答對數")
    
    # CoN 原始版本（如果有）
    if 'CoN_origin' in results_dict:
        con_origin_acc = accuracies['CoN_origin']
        print(f"{'CoN_origin（對照組）':<25} {results_dict['CoN_origin']['correct']:<10} {results_dict['CoN_origin']['total']:<10} {con_origin_acc:<14.1f}% 原 C 類答對數")
    
    print("-" * 100)
    
    # 新 CoN 版本
    for name in sorted(results_dict.keys()):
        if name in ['CoT', 'CoN_origin']:
            continue
        
        results = results_dict[name]
        acc = accuracies[name]
        
        # 判斷表現
        if 'CoT' in results_dict:
            cot_acc = accuracies['CoT']
            if acc >= 100:
                comment = "🏆 完美！B+C 都答對"
            elif acc > cot_acc + 10:
                comment = "✅ 顯著優於 CoT"
            elif acc > cot_acc + 5:
                comment = "✅ 明顯優於 CoT"
            elif acc > cot_acc:
                comment = "✓ 略優於 CoT"
            elif acc > cot_acc - 5:
                comment = "≈ 接近 CoT"
            else:
                comment = "✗ 低於 CoT"
        else:
            if acc >= 100:
                comment = "🏆 完美"
            elif acc > 90:
                comment = "✅ 優秀"
            elif acc > 70:
                comment = "✓ 良好"
            elif acc > 50:
                comment = "○ 中等"
            else:
                comment = "✗ 需改進"
        
        print(f"{name:<25} {results['correct']:<10} {results['total']:<10} {acc:<14.1f}% {comment:<30}")
    
    print("-" * 100)
    
    # 最佳版本
    best_name = max(accuracies.keys(), key=lambda k: accuracies[k])
    best_acc = accuracies[best_name]
    print(f"\n🏆 最佳版本: {best_name} ({best_acc:.1f}%)")
    
    # 目標達成情況
    print(f"\n📊 目標達成情況:")
    if 'CoT' in results_dict:
        cot_acc = accuracies['CoT']
        cot_correct = results_dict['CoT']['correct']
        print(f"   - CoT 基準線: {cot_acc:.1f}% ({cot_correct}/{bc_count}，原 B 類答對數)")
    if 'CoN_origin' in results_dict:
        con_origin_acc = accuracies['CoN_origin']
        con_origin_correct = results_dict['CoN_origin']['correct']
        print(f"   - CoN_origin: {con_origin_acc:.1f}% ({con_origin_correct}/{bc_count}，原 C 類答對數)")
    
    print(f"   - 最佳 CoN: {best_acc:.1f}%")
    
    if best_acc >= 100:
        print(f"   🏆 達成理想目標：100% (B 類和 C 類都答對)")
    elif 'CoT' in results_dict and best_acc > cot_acc:
        improvement = best_acc - cot_acc
        print(f"   ✅ 超越 CoT 基準線 +{improvement:.1f}%")
    elif 'CoT' in results_dict and best_acc >= cot_acc - 5:
        print(f"   ○ 接近 CoT 基準線")
    else:
        print(f"   ✗ 未達到預期目標")
    
    print("=" * 100)
    
    # 如果有 B/C 分類資訊，顯示詳細分析
    if b_category is not None and c_category is not None:
        print_bc_breakdown(results_dict, b_category, c_category)

def print_bc_breakdown(results_dict, b_category, c_category):
    """列印 B/C 類別的詳細分析"""
    
    print("\n" + "=" * 100)
    print(f"B/C 類別詳細分析")
    print("=" * 100)
    print(f"\n原始分類:")
    print(f"  - B 類（資訊遺失）: {len(b_category)} 題 - CoT✓ CoN_origin✗")
    print(f"  - C 類（結構獲益）: {len(c_category)} 題 - CoT✗ CoN_origin✓")
    
    # 表頭
    print(f"\n{'版本':<30} {'B 類答對':<20} {'C 類答對':<20} {'總計':<15}")
    print("-" * 100)
    
    for name in sorted(results_dict.keys()):
        results = results_dict[name]
        
        # 計算在 B 類和 C 類中的表現
        b_correct = 0
        c_correct = 0
        
        for q in results['questions']:
            qid = q['question_id']
            if qid in b_category and q['is_correct']:
                b_correct += 1
            elif qid in c_category and q['is_correct']:
                c_correct += 1
        
        b_acc = (b_correct / len(b_category) * 100) if len(b_category) > 0 else 0
        c_acc = (c_correct / len(c_category) * 100) if len(c_category) > 0 else 0
        total_acc = (results['correct'] / results['total'] * 100) if results['total'] > 0 else 0
        
        print(f"{name:<30} {b_correct}/{len(b_category)} ({b_acc:.1f}%){' ':<8} {c_correct}/{len(c_category)} ({c_acc:.1f}%){' ':<8} {results['correct']}/{results['total']} ({total_acc:.1f}%)")
    
    print("-" * 100)
    
    # 分析新 CoN 版本的改善
    print(f"\n💡 改善分析:")
    
    for name in sorted(results_dict.keys()):
        if name in ['CoT', 'CoN_origin']:
            continue
        
        results = results_dict[name]
        
        # 計算改善
        b_correct = sum(1 for q in results['questions'] if q['question_id'] in b_category and q['is_correct'])
        c_correct = sum(1 for q in results['questions'] if q['question_id'] in c_category and q['is_correct'])
        
        b_improvement = b_correct - 0  # 原本 B 類在 CoN_origin 都答錯
        c_loss = len(c_category) - c_correct  # 原本 C 類在 CoN_origin 都答對
        
        print(f"\n   {name}:")
        print(f"     - B 類改善: +{b_improvement} 題（從 0 → {b_correct}）")
        print(f"     - C 類損失: -{c_loss} 題（從 {len(c_category)} → {c_correct}）")
        print(f"     - 淨改善: {b_improvement - c_loss:+d} 題")
        
        if b_improvement > c_loss:
            print(f"     ✅ 整體改善！減少資訊遺失的收益 > 長文本處理能力的損失")
        elif b_improvement == c_loss:
            print(f"     ○ 持平。改善與損失相當")
        else:
            print(f"     ✗ 整體退步。減少資訊遺失的收益 < 長文本處理能力的損失")
    
    print("=" * 100)

def print_detailed_stats(results_dict):
    """列印詳細統計（按問題類型）"""
    
    print("\n" + "=" * 100)
    print("按問題類型統計")
    print("=" * 100)
    
    # 收集所有問題類型
    all_types = set()
    for results in results_dict.values():
        all_types.update(results['by_type'].keys())
    
    # 表頭
    print(f"\n{'問題類型':<30}", end='')
    for name in sorted(results_dict.keys()):
        print(f" {name:<20}", end='')
    print()
    print("-" * 100)
    
    # 各問題類型的準確率
    for q_type in sorted(all_types):
        print(f"{q_type:<30}", end='')
        for name in sorted(results_dict.keys()):
            if q_type in results_dict[name]['by_type']:
                stats = results_dict[name]['by_type'][q_type]
                acc = (stats['correct'] / stats['total'] * 100) if stats['total'] > 0 else 0
                print(f" {stats['correct']}/{stats['total']} ({acc:.1f}%){' ':<8}", end='')
            else:
                print(f" {'N/A':<20}", end='')
        print()
    
    print("=" * 100)

def main():
    parser = argparse.ArgumentParser(description='比較不同 CoN 版本在 B+C 測試集上的準確率')
    parser.add_argument('--bc-testset', type=str, default='data/longmemeval_oracle_bc_only.json',
                       help='B+C 測試集檔案（用於提取 question_id）')
    parser.add_argument('--cot-result', type=str,
                       help='CoT 評估結果（完整 500 題）')
    parser.add_argument('--con-origin-result', type=str,
                       help='CoN 原始版本評估結果（完整 500 題）')
    parser.add_argument('--new-con-results', type=str, nargs='+',
                       help='新 CoN 實驗評估結果（166 題）')
    parser.add_argument('--new-con-names', type=str, nargs='+',
                       help='新 CoN 版本名稱（與 --new-con-results 對應）')
    parser.add_argument('--detailed', action='store_true',
                       help='顯示詳細統計（按問題類型）')
    
    args = parser.parse_args()
    
    # 載入 B+C 測試集的 question_id
    print(f"載入 B+C 測試集: {args.bc_testset}")
    bc_question_ids = load_bc_question_ids(args.bc_testset)
    print(f"✅ B+C 測試集包含 {len(bc_question_ids)} 題")
    
    # 載入所有結果
    print("\n載入評估結果...")
    results_dict = {}
    
    # CoT 結果（從 500 題中提取 B+C）
    cot_results = None
    if args.cot_result:
        print(f"  處理 CoT 結果（從 500 題中提取 B+C）...")
        cot_results = load_eval_results(args.cot_result, bc_question_ids)
        results_dict['CoT'] = cot_results
        print(f"  ✅ CoT: {cot_results['correct']}/{cot_results['total']} 題正確")
    
    # CoN 原始版本結果（從 500 題中提取 B+C）
    con_origin_results = None
    if args.con_origin_result:
        print(f"  處理 CoN_origin 結果（從 500 題中提取 B+C）...")
        con_origin_results = load_eval_results(args.con_origin_result, bc_question_ids)
        results_dict['CoN_origin'] = con_origin_results
        print(f"  ✅ CoN_origin: {con_origin_results['correct']}/{con_origin_results['total']} 題正確")
    
    # 新 CoN 實驗結果（已經是 166 題）
    if args.new_con_results:
        # 如果沒有指定名稱，從檔案路徑提取
        if args.new_con_names is None:
            args.new_con_names = []
            for result_file in args.new_con_results:
                filename = Path(result_file).stem
                # 提取 CoN 版本
                if '_con' in filename:
                    con_version = filename.split('_con')[1].split('_testlog')[0]
                    if not con_version:
                        con_version = filename.split('_con')[1].split('_2024')[0]
                    args.new_con_names.append(f"CoN_{con_version}")
                else:
                    args.new_con_names.append(Path(result_file).stem)
        
        for result_file, name in zip(args.new_con_results, args.new_con_names):
            print(f"  處理 {name} 結果（166 題）...")
            results = load_eval_results(result_file)  # 不需要過濾，已經是 B+C
            results_dict[name] = results
            print(f"  ✅ {name}: {results['correct']}/{results['total']} 題正確")
    
    # 識別 B/C 類別
    b_category = None
    c_category = None
    if cot_results and con_origin_results:
        print(f"\n識別 B/C 類別...")
        b_category, c_category = identify_bc_categories(cot_results, con_origin_results)
        print(f"  ✅ B 類（資訊遺失）: {len(b_category)} 題")
        print(f"  ✅ C 類（結構獲益）: {len(c_category)} 題")
    
    # 列印比較結果
    print_comparison(results_dict, len(bc_question_ids), b_category, c_category)
    
    # 列印詳細統計
    if args.detailed:
        print_detailed_stats(results_dict)
    
    print("\n💡 提示:")
    print(f"   - 測試集包含 {len(bc_question_ids)} 題（原 B 類 + 原 C 類）")
    print("   - CoT: 從完整 500 題結果中提取 B+C 類")
    print("   - CoN_origin: 從完整 500 題結果中提取 B+C 類")
    print("   - 新 CoN 版本: 直接使用 166 題結果")
    print("   - 使用 --detailed 查看按問題類型的詳細統計")
    print()

if __name__ == "__main__":
    main()

