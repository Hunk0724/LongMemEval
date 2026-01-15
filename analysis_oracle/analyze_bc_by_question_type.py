#!/usr/bin/env python3
"""
深入分析 B/C 類別中各問題類型的表現
幫助理解不同 CoN 版本在不同問題類型上的改善/損失
"""

import json
import argparse
from pathlib import Path
from collections import defaultdict

# 嘗試導入 matplotlib，如果失敗則禁用圖表功能
try:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False
    print("⚠️  matplotlib 未安裝，圖表功能將被禁用")

def load_bc_question_ids(bc_testset_file):
    """載入 B+C 測試集的 question_id 和問題類型"""
    questions = {}
    with open(bc_testset_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
        for entry in data:
            questions[entry['question_id']] = {
                'question_type': entry.get('question_type', 'unknown'),
                'question': entry.get('question', ''),
                'answer': entry.get('answer', '')
            }
    return questions

def load_eval_results(eval_file, bc_question_ids=None, question_type_map=None):
    """載入評估結果"""
    results = []
    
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
            
            # 從 question_type_map 中獲取問題類型（如果有的話）
            if question_type_map and question_id in question_type_map:
                q_type = question_type_map[question_id]
            else:
                q_type = entry.get('question_type', 'unknown')
            
            results.append({
                'question_id': question_id,
                'question_type': q_type,
                'is_correct': is_correct,
                'hypothesis': entry.get('hypothesis', ''),
                'prompt_tokens': entry.get('prompt_tokens', 0)
            })
    
    return results

def identify_bc_categories(cot_results, con_origin_results):
    """識別 B/C 類別"""
    b_category = {}  # question_id -> question_type
    c_category = {}
    
    cot_map = {q['question_id']: (q['is_correct'], q['question_type']) for q in cot_results}
    con_map = {q['question_id']: (q['is_correct'], q['question_type']) for q in con_origin_results}
    
    for qid in cot_map.keys():
        if qid in con_map:
            cot_correct, q_type = cot_map[qid]
            con_correct, _ = con_map[qid]
            
            if cot_correct and not con_correct:
                b_category[qid] = q_type
            elif not cot_correct and con_correct:
                c_category[qid] = q_type
    
    return b_category, c_category

def analyze_by_question_type(results, b_category, c_category):
    """按問題類型分析 B/C 類的表現"""
    
    # 統計各問題類型在 B/C 類中的分布
    b_type_stats = defaultdict(lambda: {'total': 0, 'correct': 0, 'prompt_tokens': []})
    c_type_stats = defaultdict(lambda: {'total': 0, 'correct': 0, 'prompt_tokens': []})
    
    for q in results:
        qid = q['question_id']
        q_type = q['question_type']
        
        if qid in b_category:
            b_type_stats[q_type]['total'] += 1
            if q['is_correct']:
                b_type_stats[q_type]['correct'] += 1
            b_type_stats[q_type]['prompt_tokens'].append(q['prompt_tokens'])
        
        elif qid in c_category:
            c_type_stats[q_type]['total'] += 1
            if q['is_correct']:
                c_type_stats[q_type]['correct'] += 1
            c_type_stats[q_type]['prompt_tokens'].append(q['prompt_tokens'])
    
    return b_type_stats, c_type_stats

def print_bc_composition(b_category, c_category):
    """列印 B/C 類的問題類型組成"""
    
    print("\n" + "=" * 100)
    print("B/C 類別的問題類型組成")
    print("=" * 100)
    
    # 統計 B 類
    b_type_count = defaultdict(int)
    for q_type in b_category.values():
        b_type_count[q_type] += 1
    
    print(f"\n【B 類 - 資訊遺失】共 {len(b_category)} 題（CoT✓ CoN_origin✗）")
    print("-" * 100)
    print(f"{'問題類型':<40} {'題數':<15} {'佔 B 類比例':<20}")
    print("-" * 100)
    for q_type in sorted(b_type_count.keys(), key=lambda x: b_type_count[x], reverse=True):
        count = b_type_count[q_type]
        percentage = count / len(b_category) * 100
        print(f"{q_type:<40} {count:<15} {percentage:.1f}%")
    
    # 統計 C 類
    c_type_count = defaultdict(int)
    for q_type in c_category.values():
        c_type_count[q_type] += 1
    
    print(f"\n【C 類 - 結構獲益】共 {len(c_category)} 題（CoT✗ CoN_origin✓）")
    print("-" * 100)
    print(f"{'問題類型':<40} {'題數':<15} {'佔 C 類比例':<20}")
    print("-" * 100)
    for q_type in sorted(c_type_count.keys(), key=lambda x: c_type_count[x], reverse=True):
        count = c_type_count[q_type]
        percentage = count / len(c_category) * 100
        print(f"{q_type:<40} {count:<15} {percentage:.1f}%")
    
    print("=" * 100)

def print_multi_version_comparison_table(results_dict, b_category, c_category):
    """列印多版本對比表格"""
    
    # 只處理新 CoN 版本
    con_versions = [name for name in sorted(results_dict.keys()) if name not in ['CoT', 'CoN_origin']]
    
    if len(con_versions) <= 1:
        return
    
    print("\n" + "=" * 150)
    print("多版本 CoN 對比表格")
    print("=" * 150)
    
    # 收集所有問題類型
    all_types = set()
    for q_type in b_category.values():
        all_types.add(q_type)
    for q_type in c_category.values():
        all_types.add(q_type)
    
    # B 類對比
    print(f"\n【B 類對比】原本 CoT✓ CoN_origin✗")
    print("-" * 150)
    
    # 表頭
    header = f"{'問題類型':<40}"
    for name in con_versions:
        header += f" {name[:20]:<22}"
    print(header)
    print("-" * 150)
    
    # 各問題類型
    for q_type in sorted(all_types):
        if q_type not in b_category.values():
            continue
        
        row = f"{q_type:<40}"
        for name in con_versions:
            results = results_dict[name]
            b_type_stats, _ = analyze_by_question_type(results, b_category, c_category)
            
            if q_type in b_type_stats:
                stats = b_type_stats[q_type]
                acc = (stats['correct'] / stats['total'] * 100) if stats['total'] > 0 else 0
                row += f" {stats['correct']}/{stats['total']} ({acc:.0f}%){' ':<10}"
            else:
                row += f" {'N/A':<22}"
        
        print(row)
    
    # B 類總計
    print("-" * 150)
    row = f"{'B 類總計':<40}"
    for name in con_versions:
        results = results_dict[name]
        b_type_stats, _ = analyze_by_question_type(results, b_category, c_category)
        
        b_total = sum(s['total'] for s in b_type_stats.values())
        b_correct = sum(s['correct'] for s in b_type_stats.values())
        b_acc = (b_correct / b_total * 100) if b_total > 0 else 0
        row += f" {b_correct}/{b_total} ({b_acc:.0f}%){' ':<10}"
    
    print(row)
    
    # C 類對比
    print(f"\n【C 類對比】原本 CoT✗ CoN_origin✓")
    print("-" * 150)
    
    # 表頭
    header = f"{'問題類型':<40}"
    for name in con_versions:
        header += f" {name[:20]:<22}"
    print(header)
    print("-" * 150)
    
    # 各問題類型
    for q_type in sorted(all_types):
        if q_type not in c_category.values():
            continue
        
        row = f"{q_type:<40}"
        for name in con_versions:
            results = results_dict[name]
            _, c_type_stats = analyze_by_question_type(results, b_category, c_category)
            
            if q_type in c_type_stats:
                stats = c_type_stats[q_type]
                acc = (stats['correct'] / stats['total'] * 100) if stats['total'] > 0 else 0
                row += f" {stats['correct']}/{stats['total']} ({acc:.0f}%){' ':<10}"
            else:
                row += f" {'N/A':<22}"
        
        print(row)
    
    # C 類總計
    print("-" * 150)
    row = f"{'C 類總計':<40}"
    for name in con_versions:
        results = results_dict[name]
        _, c_type_stats = analyze_by_question_type(results, b_category, c_category)
        
        c_total = sum(s['total'] for s in c_type_stats.values())
        c_correct = sum(s['correct'] for s in c_type_stats.values())
        c_acc = (c_correct / c_total * 100) if c_total > 0 else 0
        row += f" {c_correct}/{c_total} ({c_acc:.0f}%){' ':<10}"
    
    print(row)
    print("=" * 150)

def print_detailed_analysis(results_dict, b_category, c_category):
    """列印各 CoN 版本在不同問題類型上的詳細表現"""
    
    print("\n" + "=" * 120)
    print("各 CoN 版本在不同問題類型上的表現")
    print("=" * 120)
    
    # 收集所有問題類型
    all_types = set()
    for q_type in b_category.values():
        all_types.add(q_type)
    for q_type in c_category.values():
        all_types.add(q_type)
    
    # 對每個版本進行分析
    for name in sorted(results_dict.keys()):
        if name in ['CoT', 'CoN_origin']:
            continue
        
        print(f"\n{'=' * 120}")
        print(f"版本: {name}")
        print(f"{'=' * 120}")
        
        results = results_dict[name]
        b_type_stats, c_type_stats = analyze_by_question_type(results, b_category, c_category)
        
        # B 類分析
        print(f"\n【B 類表現】原本 CoT✓ CoN_origin✗，現在 {name} 的表現：")
        print("-" * 120)
        print(f"{'問題類型':<40} {'答對/總數':<15} {'準確率':<15} {'平均 Tokens':<20} {'說明':<30}")
        print("-" * 120)
        
        for q_type in sorted(b_type_stats.keys(), key=lambda x: b_type_stats[x]['total'], reverse=True):
            stats = b_type_stats[q_type]
            acc = (stats['correct'] / stats['total'] * 100) if stats['total'] > 0 else 0
            avg_tokens = sum(stats['prompt_tokens']) / len(stats['prompt_tokens']) if stats['prompt_tokens'] else 0
            
            # 判斷表現
            if acc >= 80:
                comment = "✅ 優秀，大幅減少資訊遺失"
            elif acc >= 50:
                comment = "✓ 良好，顯著改善"
            elif acc >= 30:
                comment = "○ 中等，有所改善"
            else:
                comment = "✗ 較差，仍有資訊遺失"
            
            print(f"{q_type:<40} {stats['correct']}/{stats['total']:<10} {acc:<14.1f}% {avg_tokens:<19.0f} {comment:<30}")
        
        b_total = sum(s['total'] for s in b_type_stats.values())
        b_correct = sum(s['correct'] for s in b_type_stats.values())
        b_acc = (b_correct / b_total * 100) if b_total > 0 else 0
        print("-" * 120)
        print(f"{'B 類總計':<40} {b_correct}/{b_total:<10} {b_acc:<14.1f}%")
        
        # C 類分析
        print(f"\n【C 類表現】原本 CoT✗ CoN_origin✓，現在 {name} 的表現：")
        print("-" * 120)
        print(f"{'問題類型':<40} {'答對/總數':<15} {'準確率':<15} {'平均 Tokens':<20} {'說明':<30}")
        print("-" * 120)
        
        for q_type in sorted(c_type_stats.keys(), key=lambda x: c_type_stats[x]['total'], reverse=True):
            stats = c_type_stats[q_type]
            acc = (stats['correct'] / stats['total'] * 100) if stats['total'] > 0 else 0
            avg_tokens = sum(stats['prompt_tokens']) / len(stats['prompt_tokens']) if stats['prompt_tokens'] else 0
            
            # 判斷表現
            if acc >= 90:
                comment = "✅ 優秀，完全保持能力"
            elif acc >= 70:
                comment = "✓ 良好，大部分保持"
            elif acc >= 50:
                comment = "○ 中等，部分損失"
            else:
                comment = "✗ 較差，顯著損失"
            
            print(f"{q_type:<40} {stats['correct']}/{stats['total']:<10} {acc:<14.1f}% {avg_tokens:<19.0f} {comment:<30}")
        
        c_total = sum(s['total'] for s in c_type_stats.values())
        c_correct = sum(s['correct'] for s in c_type_stats.values())
        c_acc = (c_correct / c_total * 100) if c_total > 0 else 0
        print("-" * 120)
        print(f"{'C 類總計':<40} {c_correct}/{c_total:<10} {c_acc:<14.1f}%")
        
        # 總結
        print(f"\n💡 總結:")
        print(f"   - B 類改善: {b_correct}/{b_total} ({b_acc:.1f}%) - 原本全錯，現在答對 {b_correct} 題")
        print(f"   - C 類保持: {c_correct}/{c_total} ({c_acc:.1f}%) - 原本全對，現在保持 {c_correct} 題")
        print(f"   - 淨改善: {b_correct - (c_total - c_correct):+d} 題")
    
    print("\n" + "=" * 120)

def plot_comparison(results_dict, b_category, c_category, output_dir):
    """繪製比較圖表"""
    
    if not MATPLOTLIB_AVAILABLE:
        print("⚠️  跳過圖表繪製（matplotlib 未安裝）")
        return
    
    # 收集所有問題類型
    all_types = set()
    for q_type in b_category.values():
        all_types.add(q_type)
    for q_type in c_category.values():
        all_types.add(q_type)
    all_types = sorted(all_types)
    
    # 1. 為每個 CoN 版本繪製單獨的圖表
    for name in sorted(results_dict.keys()):
        if name in ['CoT', 'CoN_origin']:
            continue
        
        results = results_dict[name]
        b_type_stats, c_type_stats = analyze_by_question_type(results, b_category, c_category)
        
        # 準備數據
        b_accs = []
        c_accs = []
        labels = []
        
        for q_type in all_types:
            if q_type in b_type_stats or q_type in c_type_stats:
                labels.append(q_type)
                
                # B 類準確率
                if q_type in b_type_stats:
                    stats = b_type_stats[q_type]
                    b_acc = (stats['correct'] / stats['total'] * 100) if stats['total'] > 0 else 0
                    b_accs.append(b_acc)
                else:
                    b_accs.append(0)
                
                # C 類準確率
                if q_type in c_type_stats:
                    stats = c_type_stats[q_type]
                    c_acc = (stats['correct'] / stats['total'] * 100) if stats['total'] > 0 else 0
                    c_accs.append(c_acc)
                else:
                    c_accs.append(0)
        
        # 繪製圖表
        fig, ax = plt.subplots(figsize=(14, 8))
        
        x = range(len(labels))
        width = 0.35
        
        bars1 = ax.bar([i - width/2 for i in x], b_accs, width, label='B Class (Info Loss)', color='#FF6B6B', alpha=0.8)
        bars2 = ax.bar([i + width/2 for i in x], c_accs, width, label='C Class (Structure Gain)', color='#4ECDC4', alpha=0.8)
        
        ax.set_xlabel('Question Type', fontsize=12, fontweight='bold')
        ax.set_ylabel('Accuracy (%)', fontsize=12, fontweight='bold')
        ax.set_title(f'{name} Performance on B/C Classes by Question Type', fontsize=14, fontweight='bold')
        ax.set_xticks(x)
        ax.set_xticklabels(labels, rotation=45, ha='right')
        ax.legend()
        ax.grid(axis='y', alpha=0.3)
        ax.set_ylim(0, 105)
        
        # 添加數值標籤
        for bars in [bars1, bars2]:
            for bar in bars:
                height = bar.get_height()
                if height > 0:
                    ax.text(bar.get_x() + bar.get_width()/2., height,
                           f'{height:.0f}%',
                           ha='center', va='bottom', fontsize=8)
        
        plt.tight_layout()
        
        # 保存圖表
        safe_name = name.replace('/', '_').replace(' ', '_')
        output_file = Path(output_dir) / f'bc_by_question_type_{safe_name}.png'
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"✅ 已保存單獨圖表: {output_file}")
    
    # 2. 繪製多版本對比圖表（B 類）
    plot_multi_version_comparison(results_dict, b_category, c_category, all_types, output_dir, 'B')
    
    # 3. 繪製多版本對比圖表（C 類）
    plot_multi_version_comparison(results_dict, b_category, c_category, all_types, output_dir, 'C')
    
    # 4. 繪製熱力圖（B 類和 C 類）
    plot_heatmap_comparison(results_dict, b_category, c_category, all_types, output_dir, 'B')
    plot_heatmap_comparison(results_dict, b_category, c_category, all_types, output_dir, 'C')
    
    # 5. 繪製改進的分組柱狀圖
    plot_grouped_bar_comparison(results_dict, b_category, c_category, all_types, output_dir)

def plot_multi_version_comparison(results_dict, b_category, c_category, all_types, output_dir, category_type):
    """繪製多個 CoN 版本的對比圖表（包含 CoT 和 CoN_origin 作為基準）"""
    
    if not MATPLOTLIB_AVAILABLE:
        return
    
    # 包含所有版本（CoT, CoN_origin, 和新 CoN 版本）
    all_versions = []
    
    # 先加入 CoT 和 CoN_origin（如果存在）
    if 'CoT' in results_dict:
        all_versions.append('CoT')
    if 'CoN_origin' in results_dict:
        all_versions.append('CoN_origin')
    
    # 再加入新 CoN 版本
    con_versions = [name for name in sorted(results_dict.keys()) if name not in ['CoT', 'CoN_origin']]
    all_versions.extend(con_versions)
    
    if len(all_versions) == 0:
        return
    
    # 收集數據
    version_data = {}
    labels = []
    
    for name in all_versions:
        results = results_dict[name]
        b_type_stats, c_type_stats = analyze_by_question_type(results, b_category, c_category)
        
        accs = []
        if category_type == 'B':
            stats_dict = b_type_stats
        else:
            stats_dict = c_type_stats
        
        for q_type in all_types:
            if q_type in stats_dict:
                stats = stats_dict[q_type]
                acc = (stats['correct'] / stats['total'] * 100) if stats['total'] > 0 else 0
                accs.append(acc)
            else:
                accs.append(0)
        
        version_data[name] = accs
        if not labels:
            labels = [q_type for q_type in all_types if q_type in stats_dict or any(q_type in analyze_by_question_type(results_dict[v], b_category, c_category)[0 if category_type == 'B' else 1] for v in all_versions)]
    
    # 過濾掉所有版本都沒有數據的問題類型
    filtered_labels = []
    filtered_data = {name: [] for name in all_versions}
    
    for i, q_type in enumerate(all_types):
        has_data = False
        for name in all_versions:
            results = results_dict[name]
            if category_type == 'B':
                b_type_stats, _ = analyze_by_question_type(results, b_category, c_category)
                if q_type in b_type_stats:
                    has_data = True
                    break
            else:
                _, c_type_stats = analyze_by_question_type(results, b_category, c_category)
                if q_type in c_type_stats:
                    has_data = True
                    break
        
        if has_data:
            filtered_labels.append(q_type)
            for name in all_versions:
                filtered_data[name].append(version_data[name][i])
    
    if not filtered_labels:
        return
    
    # 繪製對比圖表
    fig, ax = plt.subplots(figsize=(18, 10))
    
    x = range(len(filtered_labels))
    width = 0.8 / len(all_versions)
    
    # 為不同類型的版本使用不同顏色
    colors = {
        'CoT': '#2E86AB',  # 深藍色 - 基準線
        'CoN_origin': '#A23B72',  # 紫紅色 - 原始 CoN
    }
    # 為新 CoN 版本使用漸變色
    new_con_colors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#FFA07A', '#98D8C8', '#F7DC6F', '#BB8FCE']
    
    for i, name in enumerate(all_versions):
        # 選擇顏色
        if name in colors:
            color = colors[name]
            alpha = 0.9
        else:
            color = new_con_colors[(i - 2) % len(new_con_colors)]
            alpha = 0.8
        offset = (i - len(all_versions)/2 + 0.5) * width
        bars = ax.bar([xi + offset for xi in x], filtered_data[name], width, 
                      label=name, color=color, alpha=alpha)
        
        # 添加數值標籤
        for bar in bars:
            height = bar.get_height()
            if height > 0:
                ax.text(bar.get_x() + bar.get_width()/2., height,
                       f'{height:.0f}',
                       ha='center', va='bottom', fontsize=7)
    
    if category_type == 'B':
        category_name = 'B Class (Info Loss: CoT✓ CoN_origin✗)'
        title = 'Multi-Version Comparison on B Class by Question Type'
    else:
        category_name = 'C Class (Structure Gain: CoT✗ CoN_origin✓)'
        title = 'Multi-Version Comparison on C Class by Question Type'
    
    ax.set_xlabel('Question Type', fontsize=12, fontweight='bold')
    ax.set_ylabel('Accuracy (%)', fontsize=12, fontweight='bold')
    ax.set_title(title, fontsize=14, fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels(filtered_labels, rotation=45, ha='right')
    ax.legend(loc='upper left', bbox_to_anchor=(1, 1))
    ax.grid(axis='y', alpha=0.3)
    ax.set_ylim(0, 105)
    
    plt.tight_layout()
    
    # 添加說明文字
    if category_type == 'B':
        note = 'B Class: Questions where CoT was correct but CoN_origin was incorrect (info loss)'
    else:
        note = 'C Class: Questions where CoT was incorrect but CoN_origin was correct (structure gain)'
    
    fig.text(0.5, 0.02, note, ha='center', fontsize=10, style='italic', color='gray')
    
    # 保存圖表
    output_file = Path(output_dir) / f'bc_multi_version_comparison_{category_type}_class.png'
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"✅ 已保存多版本對比圖表（{category_type} 類）: {output_file}")

def plot_heatmap_comparison(results_dict, b_category, c_category, all_types, output_dir, category_type):
    """繪製熱力圖，顯示所有版本在各問題類型上的準確率"""
    
    if not MATPLOTLIB_AVAILABLE:
        return
    
    # 包含所有版本
    all_versions = []
    if 'CoT' in results_dict:
        all_versions.append('CoT')
    if 'CoN_origin' in results_dict:
        all_versions.append('CoN_origin')
    con_versions = [name for name in sorted(results_dict.keys()) if name not in ['CoT', 'CoN_origin']]
    all_versions.extend(con_versions)
    
    if len(all_versions) == 0:
        return
    
    # 收集數據
    question_types = []
    accuracy_matrix = []
    
    for name in all_versions:
        results = results_dict[name]
        if category_type == 'B':
            b_type_stats, _ = analyze_by_question_type(results, b_category, c_category)
            stats_dict = b_type_stats
        else:
            _, c_type_stats = analyze_by_question_type(results, b_category, c_category)
            stats_dict = c_type_stats
        
        if not question_types:
            question_types = sorted([q_type for q_type in stats_dict.keys()], 
                                   key=lambda x: stats_dict[x]['total'], reverse=True)
        
        accs = []
        for q_type in question_types:
            if q_type in stats_dict:
                stats = stats_dict[q_type]
                acc = (stats['correct'] / stats['total'] * 100) if stats['total'] > 0 else 0
                accs.append(acc)
            else:
                accs.append(0)
        
        accuracy_matrix.append(accs)
    
    if not question_types:
        return
    
    # 繪製熱力圖
    import numpy as np
    
    fig, ax = plt.subplots(figsize=(12, len(all_versions) * 0.6 + 2))
    
    im = ax.imshow(accuracy_matrix, cmap='RdYlGn', aspect='auto', vmin=0, vmax=100)
    
    # 設置刻度
    ax.set_xticks(range(len(question_types)))
    ax.set_yticks(range(len(all_versions)))
    ax.set_xticklabels(question_types, rotation=45, ha='right')
    ax.set_yticklabels(all_versions)
    
    # 添加數值標籤
    for i in range(len(all_versions)):
        for j in range(len(question_types)):
            text = ax.text(j, i, f'{accuracy_matrix[i][j]:.0f}%',
                          ha="center", va="center", color="black", fontsize=9)
    
    # 在右側添加總計信息
    total_col_x = len(question_types) + 0.5
    for i, name in enumerate(all_versions):
        results = results_dict[name]
        if category_type == 'B':
            b_type_stats, _ = analyze_by_question_type(results, b_category, c_category)
            total_correct = sum(s['correct'] for s in b_type_stats.values())
            total_questions = len(b_category)
        else:
            _, c_type_stats = analyze_by_question_type(results, b_category, c_category)
            total_correct = sum(s['correct'] for s in c_type_stats.values())
            total_questions = len(c_category)
        
        # 添加總計文字
        ax.text(total_col_x, i, f'{total_correct}/{total_questions}',
               ha="left", va="center", fontsize=10, fontweight='bold')
    
    # 標題和標籤
    if category_type == 'B':
        title = f'B Class (Info Loss) - Accuracy Heatmap (Total: {len(b_category)} questions)'
        note = f'B Class: CoT✓ CoN_origin✗ | Baseline: CoT {len(b_category)}/{len(b_category)}'
    else:
        title = f'C Class (Structure Gain) - Accuracy Heatmap (Total: {len(c_category)} questions)'
        note = f'C Class: CoT✗ CoN_origin✓ | Baseline: CoN_origin {len(c_category)}/{len(c_category)}'
    
    ax.set_title(title, fontsize=14, fontweight='bold', pad=20)
    ax.set_xlabel('Question Type', fontsize=12, fontweight='bold')
    ax.set_ylabel('Version', fontsize=12, fontweight='bold')
    
    # 添加顏色條
    cbar = plt.colorbar(im, ax=ax)
    cbar.set_label('Accuracy (%)', rotation=270, labelpad=20, fontsize=11)
    
    # 添加說明
    fig.text(0.5, 0.02, note, ha='center', fontsize=10, style='italic', color='gray')
    
    plt.tight_layout()
    
    # 保存圖表
    output_file = Path(output_dir) / f'bc_heatmap_{category_type}_class.png'
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"✅ 已保存熱力圖（{category_type} 類）: {output_file}")

def plot_grouped_bar_comparison(results_dict, b_category, c_category, all_types, output_dir):
    """繪製改進的分組柱狀圖，按問題類型分組"""
    
    if not MATPLOTLIB_AVAILABLE:
        return
    
    # 包含所有版本
    all_versions = []
    if 'CoT' in results_dict:
        all_versions.append('CoT')
    if 'CoN_origin' in results_dict:
        all_versions.append('CoN_origin')
    con_versions = [name for name in sorted(results_dict.keys()) if name not in ['CoT', 'CoN_origin']]
    all_versions.extend(con_versions)
    
    if len(all_versions) == 0:
        return
    
    # 收集所有問題類型
    all_question_types = set()
    for q_type in b_category.values():
        all_question_types.add(q_type)
    for q_type in c_category.values():
        all_question_types.add(q_type)
    
    all_question_types = sorted(all_question_types)
    
    # 為每個問題類型創建數據
    fig, axes = plt.subplots(1, 2, figsize=(20, 8))
    
    for category_idx, category_type in enumerate(['B', 'C']):
        ax = axes[category_idx]
        
        # 收集數據
        data_by_qtype = {}
        for q_type in all_question_types:
            data_by_qtype[q_type] = {'B': [], 'C': []}
        
        for name in all_versions:
            results = results_dict[name]
            b_type_stats, c_type_stats = analyze_by_question_type(results, b_category, c_category)
            
            for q_type in all_question_types:
                if q_type in b_type_stats:
                    stats = b_type_stats[q_type]
                    acc = (stats['correct'] / stats['total'] * 100) if stats['total'] > 0 else 0
                    data_by_qtype[q_type]['B'].append(acc)
                else:
                    data_by_qtype[q_type]['B'].append(0)
                
                if q_type in c_type_stats:
                    stats = c_type_stats[q_type]
                    acc = (stats['correct'] / stats['total'] * 100) if stats['total'] > 0 else 0
                    data_by_qtype[q_type]['C'].append(acc)
                else:
                    data_by_qtype[q_type]['C'].append(0)
        
        # 繪製柱狀圖
        x = range(len(all_question_types))
        width = 0.8 / len(all_versions)
        
        colors = {
            'CoT': '#2E86AB',
            'CoN_origin': '#A23B72',
        }
        new_con_colors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#FFA07A', '#98D8C8', '#F7DC6F']
        
        for i, name in enumerate(all_versions):
            if name in colors:
                color = colors[name]
                alpha = 0.9
            else:
                color = new_con_colors[(i - 2) % len(new_con_colors)]
                alpha = 0.8
            
            values = [data_by_qtype[q_type][category_type][i] for q_type in all_question_types]
            offset = (i - len(all_versions)/2 + 0.5) * width
            bars = ax.bar([xi + offset for xi in x], values, width, 
                         label=name, color=color, alpha=alpha)
            
            # 添加數值標籤
            for bar in bars:
                height = bar.get_height()
                if height > 0:
                    ax.text(bar.get_x() + bar.get_width()/2., height,
                           f'{height:.0f}',
                           ha='center', va='bottom', fontsize=7)
        
        # 設置標籤
        ax.set_xlabel('Question Type', fontsize=11, fontweight='bold')
        ax.set_ylabel('Accuracy (%)', fontsize=11, fontweight='bold')
        
        # 計算每個版本的總答對數
        legend_labels = []
        for name in all_versions:
            results = results_dict[name]
            if category_type == 'B':
                b_type_stats, _ = analyze_by_question_type(results, b_category, c_category)
                total_correct = sum(s['correct'] for s in b_type_stats.values())
                total_questions = len(b_category)
            else:
                _, c_type_stats = analyze_by_question_type(results, b_category, c_category)
                total_correct = sum(s['correct'] for s in c_type_stats.values())
                total_questions = len(c_category)
            
            legend_labels.append(f'{name}: {total_correct}/{total_questions}')
        
        if category_type == 'B':
            ax.set_title(f'B Class (Info Loss: CoT✓ CoN_origin✗) | Total: {len(b_category)} questions', 
                        fontsize=12, fontweight='bold')
        else:
            ax.set_title(f'C Class (Structure Gain: CoT✗ CoN_origin✓) | Total: {len(c_category)} questions', 
                        fontsize=12, fontweight='bold')
        
        ax.set_xticks(x)
        ax.set_xticklabels(all_question_types, rotation=45, ha='right')
        
        # 更新圖例，包含總答對數
        handles, _ = ax.get_legend_handles_labels()
        ax.legend(handles, legend_labels, loc='upper left', fontsize=8)
        
        ax.grid(axis='y', alpha=0.3)
        ax.set_ylim(0, 105)
    
    plt.suptitle('Multi-Version Comparison by Question Type', fontsize=14, fontweight='bold', y=0.98)
    plt.tight_layout()
    
    # 保存圖表
    output_file = Path(output_dir) / f'bc_grouped_bar_comparison.png'
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"✅ 已保存分組柱狀圖: {output_file}")

def main():
    parser = argparse.ArgumentParser(description='深入分析 B/C 類別中各問題類型的表現')
    parser.add_argument('--bc-testset', type=str, default='data/longmemeval_oracle_bc_only.json',
                       help='B+C 測試集檔案')
    parser.add_argument('--cot-result', type=str, required=True,
                       help='CoT 評估結果（完整 500 題）')
    parser.add_argument('--con-origin-result', type=str, required=True,
                       help='CoN 原始版本評估結果（完整 500 題）')
    parser.add_argument('--new-con-results', type=str, nargs='+', required=True,
                       help='新 CoN 實驗評估結果（166 題）')
    parser.add_argument('--new-con-names', type=str, nargs='+',
                       help='新 CoN 版本名稱')
    parser.add_argument('--output-dir', type=str, default='analysis_oracle',
                       help='輸出目錄')
    
    args = parser.parse_args()
    
    # 載入 B+C 測試集
    print(f"載入 B+C 測試集: {args.bc_testset}")
    bc_questions = load_bc_question_ids(args.bc_testset)
    bc_question_ids = set(bc_questions.keys())
    # 建立 question_type_map
    question_type_map = {qid: info['question_type'] for qid, info in bc_questions.items()}
    print(f"✅ B+C 測試集包含 {len(bc_question_ids)} 題")
    print(f"   問題類型: {set(question_type_map.values())}")
    
    # 載入 CoT 和 CoN_origin 結果
    print(f"\n載入評估結果...")
    print(f"  處理 CoT 結果...")
    cot_results = load_eval_results(args.cot_result, bc_question_ids, question_type_map)
    print(f"  ✅ CoT: {len(cot_results)} 題")
    
    print(f"  處理 CoN_origin 結果...")
    con_origin_results = load_eval_results(args.con_origin_result, bc_question_ids, question_type_map)
    print(f"  ✅ CoN_origin: {len(con_origin_results)} 題")
    
    # 識別 B/C 類別
    print(f"\n識別 B/C 類別...")
    b_category, c_category = identify_bc_categories(cot_results, con_origin_results)
    print(f"  ✅ B 類（資訊遺失）: {len(b_category)} 題")
    print(f"  ✅ C 類（結構獲益）: {len(c_category)} 題")
    
    # 列印 B/C 類的問題類型組成
    print_bc_composition(b_category, c_category)
    
    # 添加 CoT 和 CoN_origin 到 results_dict（用於對比）
    results_dict = {
        'CoT': cot_results,
        'CoN_origin': con_origin_results
    }
    
    # 載入新 CoN 實驗結果
    results_dict = {}
    
    if args.new_con_names is None:
        args.new_con_names = []
        for result_file in args.new_con_results:
            filename = Path(result_file).stem
            if '_con' in filename:
                con_version = filename.split('_con')[1].split('_testlog')[0]
                if not con_version:
                    con_version = filename.split('_con')[1].split('_2024')[0]
                args.new_con_names.append(f"CoN_{con_version}")
            else:
                args.new_con_names.append(Path(result_file).stem)
    
    print(f"\n載入新 CoN 實驗結果...")
    for result_file, name in zip(args.new_con_results, args.new_con_names):
        print(f"  處理 {name}...")
        results = load_eval_results(result_file, question_type_map=question_type_map)
        results_dict[name] = results
        print(f"  ✅ {name}: {len(results)} 題")
    
    # 多版本對比表格
    print_multi_version_comparison_table(results_dict, b_category, c_category)
    
    # 詳細分析
    print_detailed_analysis(results_dict, b_category, c_category)
    
    # 繪製圖表
    print(f"\n繪製比較圖表...")
    plot_comparison(results_dict, b_category, c_category, args.output_dir)
    
    print(f"\n✅ 分析完成！")
    print(f"   輸出目錄: {args.output_dir}")

if __name__ == "__main__":
    main()

