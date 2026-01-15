#!/usr/bin/env python3
"""
視覺化 CoT vs CoN 的分析結果
"""

import json
import matplotlib.pyplot as plt
import matplotlib
from pathlib import Path
from collections import defaultdict

# 設定中文字體
matplotlib.rcParams['font.sans-serif'] = ['DejaVu Sans', 'Arial Unicode MS', 'SimHei']
matplotlib.rcParams['axes.unicode_minus'] = False

def load_categories(base_dir):
    """載入四類問題"""
    categories = {}
    for cat in ['A_Easy', 'B_InfoLoss', 'C_StructureGain', 'D_Hard']:
        file_path = base_dir / f"{cat}_questions.jsonl"
        cases = []
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                cases.append(json.loads(line))
        categories[cat] = cases
    return categories

def plot_category_distribution(categories, output_file):
    """繪製四類問題的分布"""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
    
    # 左圖：餅圖
    labels = ['A. Easy\n(Both Correct)', 'B. Info Loss\n(CoT✓ CoN✗)', 
              'C. Structure Gain\n(CoT✗ CoN✓)', 'D. Hard\n(Both Wrong)']
    sizes = [len(categories['A_Easy']), len(categories['B_InfoLoss']),
             len(categories['C_StructureGain']), len(categories['D_Hard'])]
    colors = ['#2ecc71', '#e74c3c', '#3498db', '#95a5a6']
    explode = (0, 0.1, 0, 0)  # 突出 B 類
    
    ax1.pie(sizes, explode=explode, labels=labels, colors=colors, autopct='%1.1f%%',
            shadow=True, startangle=90, textprops={'fontsize': 10})
    ax1.set_title('Question Distribution by Category\n(Total: 500 questions)', 
                  fontsize=14, fontweight='bold')
    
    # 右圖：長條圖
    cat_names = ['A. Easy', 'B. Info Loss', 'C. Structure\nGain', 'D. Hard']
    bars = ax2.bar(cat_names, sizes, color=colors, alpha=0.7, edgecolor='black')
    
    # 在長條上標註數量
    for bar, size in zip(bars, sizes):
        height = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width()/2., height,
                f'{size}',
                ha='center', va='bottom', fontsize=12, fontweight='bold')
    
    ax2.set_ylabel('Number of Questions', fontsize=12)
    ax2.set_title('Question Count by Category', fontsize=14, fontweight='bold')
    ax2.set_ylim(0, max(sizes) * 1.15)
    ax2.grid(axis='y', alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"✓ 圖表已儲存: {output_file}")
    plt.close()

def plot_question_type_analysis(categories, output_file):
    """繪製按問題類型的分析"""
    # 統計每個問題類型在各分類中的數量
    type_stats = defaultdict(lambda: {'A': 0, 'B': 0, 'C': 0, 'D': 0})
    
    for cat_key, cases in categories.items():
        cat_short = cat_key.split('_')[0]
        for case in cases:
            q_type = case['question_type']
            type_stats[q_type][cat_short] += 1
    
    # 準備數據
    question_types = sorted(type_stats.keys())
    a_counts = [type_stats[qt]['A'] for qt in question_types]
    b_counts = [type_stats[qt]['B'] for qt in question_types]
    c_counts = [type_stats[qt]['C'] for qt in question_types]
    d_counts = [type_stats[qt]['D'] for qt in question_types]
    
    # 繪製堆疊長條圖
    fig, ax = plt.subplots(figsize=(14, 8))
    
    x = range(len(question_types))
    width = 0.6
    
    p1 = ax.bar(x, a_counts, width, label='A. Easy', color='#2ecc71', alpha=0.8)
    p2 = ax.bar(x, b_counts, width, bottom=a_counts, label='B. Info Loss', 
                color='#e74c3c', alpha=0.8)
    p3 = ax.bar(x, c_counts, width, 
                bottom=[a+b for a,b in zip(a_counts, b_counts)],
                label='C. Structure Gain', color='#3498db', alpha=0.8)
    p4 = ax.bar(x, d_counts, width,
                bottom=[a+b+c for a,b,c in zip(a_counts, b_counts, c_counts)],
                label='D. Hard', color='#95a5a6', alpha=0.8)
    
    # 標註 B 類（Info Loss）的數量
    for i, (qt, b_count) in enumerate(zip(question_types, b_counts)):
        if b_count > 0:
            y_pos = a_counts[i] + b_count / 2
            ax.text(i, y_pos, str(b_count), ha='center', va='center',
                   fontsize=10, fontweight='bold', color='white')
    
    ax.set_ylabel('Number of Questions', fontsize=12)
    ax.set_title('Question Distribution by Type and Category\n(Red = Info Loss from CoN)', 
                fontsize=14, fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels(question_types, rotation=45, ha='right')
    ax.legend(loc='upper right', fontsize=10)
    ax.grid(axis='y', alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"✓ 圖表已儲存: {output_file}")
    plt.close()

def plot_info_loss_analysis(detailed_file, output_file):
    """繪製 B 類的詳細分析"""
    # 載入詳細分析
    analyses = []
    with open(detailed_file, 'r', encoding='utf-8') as f:
        for line in f:
            analyses.append(json.loads(line))
    
    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(16, 12))
    
    # 1. 按問題類型統計
    type_counts = defaultdict(int)
    for analysis in analyses:
        type_counts[analysis['question_type']] += 1
    
    sorted_types = sorted(type_counts.items(), key=lambda x: x[1], reverse=True)
    types, counts = zip(*sorted_types)
    
    colors_gradient = plt.cm.Reds([0.4 + 0.6 * i / len(types) for i in range(len(types))])
    bars1 = ax1.barh(range(len(types)), counts, color=colors_gradient, alpha=0.8, edgecolor='black')
    ax1.set_yticks(range(len(types)))
    ax1.set_yticklabels(types, fontsize=10)
    ax1.set_xlabel('Number of Cases', fontsize=11)
    ax1.set_title('Info Loss Cases by Question Type\n(Most Affected Types)', 
                  fontsize=12, fontweight='bold')
    ax1.grid(axis='x', alpha=0.3)
    
    # 標註數量
    for i, (bar, count) in enumerate(zip(bars1, counts)):
        ax1.text(count, i, f' {count}', va='center', fontsize=10, fontweight='bold')
    
    # 2. Empty Notes 比例分布
    empty_ratios = [analysis['empty_ratio'] for analysis in analyses]
    ax2.hist(empty_ratios, bins=20, color='#e74c3c', alpha=0.7, edgecolor='black')
    ax2.axvline(sum(empty_ratios)/len(empty_ratios), color='blue', linestyle='--', 
                linewidth=2, label=f'Mean: {sum(empty_ratios)/len(empty_ratios):.1%}')
    ax2.set_xlabel('Empty Notes Ratio', fontsize=11)
    ax2.set_ylabel('Number of Cases', fontsize=11)
    ax2.set_title('Distribution of Empty Notes Ratio\n(Higher = More Info Loss)', 
                  fontsize=12, fontweight='bold')
    ax2.legend(fontsize=10)
    ax2.grid(axis='y', alpha=0.3)
    
    # 3. 證據數量分布
    evidence_counts = defaultdict(int)
    for analysis in analyses:
        ev_count = analysis['evidence_count']
        if ev_count == 1:
            evidence_counts['Single'] += 1
        else:
            evidence_counts[f'{ev_count} Ev'] += 1
    
    sorted_ev = sorted(evidence_counts.items(), 
                      key=lambda x: (0 if x[0] == 'Single' else int(x[0].split()[0])))
    ev_labels, ev_counts = zip(*sorted_ev)
    
    colors_ev = ['#3498db' if 'Single' in label else '#e74c3c' for label in ev_labels]
    bars3 = ax3.bar(range(len(ev_labels)), ev_counts, color=colors_ev, alpha=0.7, edgecolor='black')
    ax3.set_xticks(range(len(ev_labels)))
    ax3.set_xticklabels(ev_labels, fontsize=10)
    ax3.set_ylabel('Number of Cases', fontsize=11)
    ax3.set_title('Info Loss Cases by Evidence Count\n(Multi-Evidence = Higher Risk)', 
                  fontsize=12, fontweight='bold')
    ax3.grid(axis='y', alpha=0.3)
    
    # 標註數量
    for bar, count in zip(bars3, ev_counts):
        height = bar.get_height()
        ax3.text(bar.get_x() + bar.get_width()/2., height,
                f'{count}',
                ha='center', va='bottom', fontsize=10, fontweight='bold')
    
    # 4. Notes 數量 vs Empty 比例散點圖
    total_notes = [analysis['total_notes'] for analysis in analyses]
    ax4.scatter(total_notes, empty_ratios, alpha=0.5, c='#e74c3c', s=50, edgecolors='black')
    ax4.set_xlabel('Total Number of Notes', fontsize=11)
    ax4.set_ylabel('Empty Notes Ratio', fontsize=11)
    ax4.set_title('Notes Count vs Empty Ratio\n(Each point = 1 question)', 
                  fontsize=12, fontweight='bold')
    ax4.grid(alpha=0.3)
    
    # 添加趨勢線
    import numpy as np
    if len(total_notes) > 1:
        z = np.polyfit(total_notes, empty_ratios, 1)
        p = np.poly1d(z)
        ax4.plot(sorted(total_notes), p(sorted(total_notes)), "b--", alpha=0.8, linewidth=2)
    
    plt.tight_layout()
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"✓ 圖表已儲存: {output_file}")
    plt.close()

def plot_accuracy_comparison(categories, output_file):
    """繪製準確率對比"""
    # 計算每個問題類型的 CoT 和 CoN 準確率
    type_stats = defaultdict(lambda: {'cot_correct': 0, 'con_correct': 0, 'total': 0})
    
    for cat_key, cases in categories.items():
        for case in cases:
            q_type = case['question_type']
            type_stats[q_type]['total'] += 1
            
            if cat_key in ['A_Easy', 'B_InfoLoss']:  # CoT 對
                type_stats[q_type]['cot_correct'] += 1
            if cat_key in ['A_Easy', 'C_StructureGain']:  # CoN 對
                type_stats[q_type]['con_correct'] += 1
    
    # 準備數據
    question_types = sorted(type_stats.keys())
    cot_acc = [type_stats[qt]['cot_correct'] / type_stats[qt]['total'] * 100 
               for qt in question_types]
    con_acc = [type_stats[qt]['con_correct'] / type_stats[qt]['total'] * 100 
               for qt in question_types]
    
    # 繪製對比圖
    fig, ax = plt.subplots(figsize=(14, 8))
    
    x = range(len(question_types))
    width = 0.35
    
    bars1 = ax.bar([i - width/2 for i in x], cot_acc, width, 
                   label='CoT (Baseline)', color='#2ecc71', alpha=0.8, edgecolor='black')
    bars2 = ax.bar([i + width/2 for i in x], con_acc, width,
                   label='CoN (Compressed)', color='#e74c3c', alpha=0.8, edgecolor='black')
    
    # 標註數值
    for i, (cot, con) in enumerate(zip(cot_acc, con_acc)):
        ax.text(i - width/2, cot + 1, f'{cot:.1f}%', ha='center', fontsize=9, fontweight='bold')
        ax.text(i + width/2, con + 1, f'{con:.1f}%', ha='center', fontsize=9, fontweight='bold')
        
        # 標註差異
        diff = con - cot
        color = 'green' if diff > 0 else 'red'
        ax.text(i, max(cot, con) + 5, f'{diff:+.1f}%', ha='center', 
               fontsize=9, fontweight='bold', color=color)
    
    ax.set_ylabel('Accuracy (%)', fontsize=12)
    ax.set_title('Accuracy Comparison: CoT vs CoN by Question Type\n(Green = CoN Better, Red = CoT Better)', 
                fontsize=14, fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels(question_types, rotation=45, ha='right')
    ax.legend(loc='upper right', fontsize=11)
    ax.set_ylim(0, 110)
    ax.grid(axis='y', alpha=0.3)
    ax.axhline(y=50, color='gray', linestyle=':', alpha=0.5)
    
    plt.tight_layout()
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"✓ 圖表已儲存: {output_file}")
    plt.close()

def main():
    base_dir = Path(__file__).parent
    
    print("載入分類資料...")
    categories = load_categories(base_dir)
    
    print("\n生成視覺化圖表...")
    
    # 1. 四類問題分布
    plot_category_distribution(categories, base_dir / "fig1_category_distribution.png")
    
    # 2. 按問題類型分析
    plot_question_type_analysis(categories, base_dir / "fig2_question_type_analysis.png")
    
    # 3. B 類詳細分析
    detailed_file = base_dir / "B_InfoLoss_detailed_analysis.jsonl"
    if detailed_file.exists():
        plot_info_loss_analysis(detailed_file, base_dir / "fig3_info_loss_analysis.png")
    
    # 4. 準確率對比
    plot_accuracy_comparison(categories, base_dir / "fig4_accuracy_comparison.png")
    
    print("\n✅ 所有圖表生成完成！")

if __name__ == "__main__":
    main()

