#!/usr/bin/env python3
"""
比較不同 CoN 版本在 B+C 測試集上的準確率
由於測試集已經是 B 類和 C 類的題目，直接比較準確率即可
"""

import json
import argparse
from pathlib import Path
from collections import defaultdict

def load_eval_results(eval_file):
    """載入評估結果並計算準確率"""
    results = {
        'correct': 0,
        'total': 0,
        'by_type': defaultdict(lambda: {'correct': 0, 'total': 0}),
        'questions': []
    }
    
    with open(eval_file, 'r', encoding='utf-8') as f:
        for line in f:
            entry = json.loads(line)
            is_correct = entry.get('autoeval_label', {}).get('label', False)
            q_type = entry.get('question_type', 'unknown')
            
            results['total'] += 1
            results['by_type'][q_type]['total'] += 1
            
            if is_correct:
                results['correct'] += 1
                results['by_type'][q_type]['correct'] += 1
            
            results['questions'].append({
                'question_id': entry['question_id'],
                'question_type': q_type,
                'is_correct': is_correct,
                'hypothesis': entry['hypothesis']
            })
    
    return results

def print_comparison(results_dict):
    """列印比較結果"""
    
    print("\n" + "=" * 100)
    print("B+C 測試集準確率比較（166 題）")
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
        print(f"{'CoT（基準線）':<25} {results_dict['CoT']['correct']:<10} {results_dict['CoT']['total']:<10} {cot_acc:<14.1f}% 只答對原 B 類（90 題）")
    
    # CoN 版本
    for name in sorted(results_dict.keys()):
        if name == 'CoT':
            continue
        
        results = results_dict[name]
        acc = accuracies[name]
        
        # 判斷表現
        if 'CoT' in results_dict:
            cot_acc = accuracies['CoT']
            if acc > cot_acc + 5:
                comment = "✅ 顯著優於 CoT"
            elif acc > cot_acc:
                comment = "✓ 略優於 CoT"
            elif acc > cot_acc - 5:
                comment = "≈ 接近 CoT"
            else:
                comment = "✗ 低於 CoT"
        else:
            if acc > 90:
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
    print(f"   - CoT 基準線: 54.2% (90/166)")
    if 'CoT' in results_dict:
        print(f"   - 實際 CoT: {accuracies['CoT']:.1f}%")
    print(f"   - 最佳 CoN: {best_acc:.1f}%")
    
    if best_acc >= 100:
        print(f"   ✅ 達成理想目標：100% (B 類和 C 類都答對)")
    elif best_acc > 54.2:
        improvement = best_acc - 54.2
        print(f"   ✅ 超越 CoT 基準線 +{improvement:.1f}%")
    elif best_acc >= 50:
        print(f"   ○ 接近 CoT 基準線")
    else:
        print(f"   ✗ 未達到 CoT 基準線")
    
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
    parser.add_argument('--results', type=str, nargs='+', required=True,
                       help='評估結果檔案（可指定多個）')
    parser.add_argument('--names', type=str, nargs='+',
                       help='版本名稱（與 --results 對應）')
    parser.add_argument('--detailed', action='store_true',
                       help='顯示詳細統計（按問題類型）')
    
    args = parser.parse_args()
    
    # 如果沒有指定名稱，從檔案路徑提取
    if args.names is None:
        args.names = []
        for result_file in args.results:
            filename = Path(result_file).stem
            
            # 判斷是 CoT 還是 CoN
            if '/cot/' in result_file:
                args.names.append('CoT')
            elif '_con' in filename:
                # 提取 CoN 版本
                con_version = filename.split('_con')[1].split('_testlog')[0]
                if not con_version:
                    con_version = filename.split('_con')[1].split('_2024')[0]
                args.names.append(f"CoN_{con_version}")
            else:
                args.names.append(Path(result_file).stem)
    
    # 載入所有結果
    print("載入評估結果...")
    results_dict = {}
    for result_file, name in zip(args.results, args.names):
        results = load_eval_results(result_file)
        results_dict[name] = results
        print(f"✅ {name}: {results['correct']}/{results['total']} 題正確")
    
    # 列印比較結果
    print_comparison(results_dict)
    
    # 列印詳細統計
    if args.detailed:
        print_detailed_stats(results_dict)
    
    print("\n💡 提示:")
    print("   - 測試集包含 166 題（原 B 類 90 題 + 原 C 類 76 題）")
    print("   - CoT 基準線: 54.2% (只答對原 B 類)")
    print("   - 理想目標: 100% (B 類和 C 類都答對)")
    print("   - 使用 --detailed 查看按問題類型的詳細統計")
    print()

if __name__ == "__main__":
    main()

