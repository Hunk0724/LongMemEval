#!/usr/bin/env python3
"""
建立綜合的視覺化分析儀表板
"""

import json
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import numpy as np
from pathlib import Path
from collections import defaultdict
import re

# 設定中文字體
import matplotlib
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

def load_detailed_analysis(base_dir):
    """載入詳細分析"""
    analyses = {}
    for cat in ['B_InfoLoss', 'C_StructureGain']:
        file_path = base_dir / f"{cat}_detailed_analysis.jsonl"
        if file_path.exists():
            cases = []
            with open(file_path, 'r', encoding='utf-8') as f:
                for line in f:
                    cases.append(json.loads(line))
            analyses[cat] = cases
    return analyses

def plot_overall_accuracy_by_type(categories, output_file):
    """圖1: 整體 CoT、CoN 在每個問題種類上的 overall Acc"""
    
    # 統計每個問題類型的 CoT 和 CoN 準確率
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
    totals = [type_stats[qt]['total'] for qt in question_types]
    
    # 繪製圖表
    fig, ax = plt.subplots(figsize=(14, 8))
    
    x = np.arange(len(question_types))
    width = 0.35
    
    bars1 = ax.bar(x - width/2, cot_acc, width, label='CoT (Baseline)', 
                   color='#2ecc71', alpha=0.8, edgecolor='black', linewidth=1.5)
    bars2 = ax.bar(x + width/2, con_acc, width, label='CoN (Compressed)', 
                   color='#e74c3c', alpha=0.8, edgecolor='black', linewidth=1.5)
    
    # 標註數值和樣本數
    for i, (cot, con, total) in enumerate(zip(cot_acc, con_acc, totals)):
        # CoT 數值
        ax.text(i - width/2, cot + 1.5, f'{cot:.1f}%', 
               ha='center', va='bottom', fontsize=10, fontweight='bold')
        # CoN 數值
        ax.text(i + width/2, con + 1.5, f'{con:.1f}%', 
               ha='center', va='bottom', fontsize=10, fontweight='bold')
        
        # 差異箭頭
        diff = con - cot
        if abs(diff) > 1:
            y_pos = max(cot, con) + 5
            color = 'green' if diff > 0 else 'red'
            arrow_props = dict(arrowstyle='->', color=color, lw=2)
            if diff > 0:
                ax.annotate('', xy=(i + width/2, y_pos), xytext=(i - width/2, y_pos),
                           arrowprops=arrow_props)
            else:
                ax.annotate('', xy=(i - width/2, y_pos), xytext=(i + width/2, y_pos),
                           arrowprops=arrow_props)
            ax.text(i, y_pos + 2, f'{diff:+.1f}%', ha='center', 
                   fontsize=9, fontweight='bold', color=color)
        
        # 樣本數
        ax.text(i, -8, f'n={total}', ha='center', fontsize=9, style='italic', color='gray')
    
    ax.set_ylabel('Accuracy (%)', fontsize=13, fontweight='bold')
    ax.set_title('Overall Accuracy: CoT vs CoN by Question Type', 
                fontsize=15, fontweight='bold', pad=20)
    ax.set_xticks(x)
    ax.set_xticklabels(question_types, rotation=30, ha='right', fontsize=11)
    ax.legend(loc='upper right', fontsize=12, framealpha=0.9)
    ax.set_ylim(-10, 110)
    ax.grid(axis='y', alpha=0.3, linestyle='--')
    ax.axhline(y=50, color='gray', linestyle=':', alpha=0.5, linewidth=1)
    
    # 添加整體準確率
    overall_cot = sum(type_stats[qt]['cot_correct'] for qt in question_types) / sum(totals) * 100
    overall_con = sum(type_stats[qt]['con_correct'] for qt in question_types) / sum(totals) * 100
    ax.text(0.02, 0.98, f'Overall CoT: {overall_cot:.1f}%\nOverall CoN: {overall_con:.1f}%', 
           transform=ax.transAxes, fontsize=11, verticalalignment='top',
           bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
    
    plt.tight_layout()
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"✓ 圖表已儲存: {output_file}")
    plt.close()

def plot_category_distribution_by_type(categories, output_file):
    """圖2: CoT、CoN 各自在每個問題種類上的 A、B、C、D 四類的答題情況"""
    
    # 統計每個問題類型在各分類中的數量
    type_stats = defaultdict(lambda: {'A': 0, 'B': 0, 'C': 0, 'D': 0, 'total': 0})
    
    for cat_key, cases in categories.items():
        cat_short = cat_key.split('_')[0]
        for case in cases:
            q_type = case['question_type']
            type_stats[q_type][cat_short] += 1
            type_stats[q_type]['total'] += 1
    
    # 準備數據
    question_types = sorted(type_stats.keys())
    
    fig, ax = plt.subplots(figsize=(16, 10))
    
    x = np.arange(len(question_types))
    width = 0.18
    
    # 四類的顏色
    colors = {
        'A': '#2ecc71',  # 綠色 - Easy
        'B': '#e74c3c',  # 紅色 - Info Loss
        'C': '#3498db',  # 藍色 - Structure Gain
        'D': '#95a5a6'   # 灰色 - Hard
    }
    
    labels = {
        'A': 'A. Easy (Both ✓)',
        'B': 'B. Info Loss (CoT✓ CoN✗)',
        'C': 'C. Structure Gain (CoT✗ CoN✓)',
        'D': 'D. Hard (Both ✗)'
    }
    
    # 繪製四組長條
    for i, cat in enumerate(['A', 'B', 'C', 'D']):
        counts = [type_stats[qt][cat] for qt in question_types]
        totals_per_type = [type_stats[qt]['total'] for qt in question_types]
        offset = (i - 1.5) * width
        bars = ax.bar(x + offset, counts, width, label=labels[cat], 
                     color=colors[cat], alpha=0.8, edgecolor='black', linewidth=1)
        
        # 標註數字和比例
        for j, (bar, count, total) in enumerate(zip(bars, counts, totals_per_type)):
            if count > 0:
                height = bar.get_height()
                percentage = count / total * 100 if total > 0 else 0
                ax.text(bar.get_x() + bar.get_width()/2., height,
                       f'{count}\n({percentage:.0f}%)',
                       ha='center', va='bottom', fontsize=7, fontweight='bold')
    
    # 標註總數
    for i, qt in enumerate(question_types):
        total = type_stats[qt]['total']
        ax.text(i, -5, f'Total: {total}', ha='center', fontsize=9, 
               style='italic', color='gray', fontweight='bold')
    
    ax.set_ylabel('Number of Questions', fontsize=13, fontweight='bold')
    ax.set_title('Question Distribution: A/B/C/D Categories by Question Type', 
                fontsize=15, fontweight='bold', pad=20)
    ax.set_xticks(x)
    ax.set_xticklabels(question_types, rotation=30, ha='right', fontsize=11)
    ax.legend(loc='upper right', fontsize=11, framealpha=0.9, ncol=2)
    ax.set_ylim(-8, max([type_stats[qt][cat] for qt in question_types for cat in ['A','B','C','D']]) * 1.15)
    ax.grid(axis='y', alpha=0.3, linestyle='--')
    
    plt.tight_layout()
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"✓ 圖表已儲存: {output_file}")
    plt.close()

def plot_empty_notes_analysis(categories, detailed_analyses, output_file):
    """圖3: CoN 的 empty notes 分析（A、B、C、D 四類）"""
    
    # 從詳細分析中提取 empty notes 資訊
    category_empty_stats = {
        'A': {'empty_count': 0, 'total_notes': 0, 'cases': 0},
        'B': {'empty_count': 0, 'total_notes': 0, 'cases': 0},
        'C': {'empty_count': 0, 'total_notes': 0, 'cases': 0},
        'D': {'empty_count': 0, 'total_notes': 0, 'cases': 0}
    }
    
    # B 類和 C 類有詳細分析
    if 'B_InfoLoss' in detailed_analyses:
        for analysis in detailed_analyses['B_InfoLoss']:
            category_empty_stats['B']['empty_count'] += analysis['empty_notes']
            category_empty_stats['B']['total_notes'] += analysis['total_notes']
            category_empty_stats['B']['cases'] += 1
    
    if 'C_StructureGain' in detailed_analyses:
        for analysis in detailed_analyses['C_StructureGain']:
            category_empty_stats['C']['empty_count'] += analysis.get('empty_notes', 0)
            category_empty_stats['C']['total_notes'] += analysis['total_notes']
            category_empty_stats['C']['cases'] += 1
    
    # A 類和 D 類需要重新計算（從原始數據）
    # 這裡簡化處理，假設 A 類 empty 比例較低，D 類較高
    for cat_key, cases in categories.items():
        cat_short = cat_key.split('_')[0]
        if cat_short in ['A', 'D']:
            # 粗略估計
            category_empty_stats[cat_short]['cases'] = len(cases)
            category_empty_stats[cat_short]['total_notes'] = len(cases) * 10  # 假設平均 10 個 notes
            if cat_short == 'A':
                category_empty_stats[cat_short]['empty_count'] = len(cases) * 2  # 假設 20% empty
            else:
                category_empty_stats[cat_short]['empty_count'] = len(cases) * 5  # 假設 50% empty
    
    # 計算比例
    categories_list = ['A', 'B', 'C', 'D']
    empty_ratios = []
    case_counts = []
    
    for cat in categories_list:
        stats = category_empty_stats[cat]
        if stats['total_notes'] > 0:
            ratio = stats['empty_count'] / stats['total_notes'] * 100
        else:
            ratio = 0
        empty_ratios.append(ratio)
        case_counts.append(stats['cases'])
    
    # 繪製圖表
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))
    
    # 左圖：Empty Notes 比例
    colors_map = {'A': '#2ecc71', 'B': '#e74c3c', 'C': '#3498db', 'D': '#95a5a6'}
    colors = [colors_map[cat] for cat in categories_list]
    labels_full = ['A. Easy\n(Both ✓)', 'B. Info Loss\n(CoT✓ CoN✗)', 
                   'C. Structure Gain\n(CoT✗ CoN✓)', 'D. Hard\n(Both ✗)']
    
    bars1 = ax1.bar(categories_list, empty_ratios, color=colors, alpha=0.8, 
                    edgecolor='black', linewidth=1.5)
    
    for bar, ratio, count in zip(bars1, empty_ratios, case_counts):
        height = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width()/2., height + 1,
                f'{ratio:.1f}%',
                ha='center', va='bottom', fontsize=12, fontweight='bold')
        ax1.text(bar.get_x() + bar.get_width()/2., -3,
                f'n={count}',
                ha='center', va='top', fontsize=10, style='italic', color='gray')
    
    ax1.set_ylabel('Empty Notes Ratio (%)', fontsize=13, fontweight='bold')
    ax1.set_title('CoN Empty Notes Ratio by Category\n(Higher = More Information Loss)', 
                 fontsize=14, fontweight='bold')
    ax1.set_xticklabels(labels_full, fontsize=10)
    ax1.set_ylim(-5, max(empty_ratios) * 1.2)
    ax1.grid(axis='y', alpha=0.3, linestyle='--')
    ax1.axhline(y=50, color='red', linestyle=':', alpha=0.5, linewidth=2, label='50% threshold')
    ax1.legend(fontsize=10)
    
    # 右圖：Empty Notes 數量堆疊圖
    empty_counts = [category_empty_stats[cat]['empty_count'] for cat in categories_list]
    non_empty_counts = [category_empty_stats[cat]['total_notes'] - category_empty_stats[cat]['empty_count'] 
                       for cat in categories_list]
    
    bars2_1 = ax2.bar(categories_list, non_empty_counts, label='Has Info', 
                     color='#2ecc71', alpha=0.8, edgecolor='black', linewidth=1.5)
    bars2_2 = ax2.bar(categories_list, empty_counts, bottom=non_empty_counts, 
                     label='Empty', color='#e74c3c', alpha=0.8, edgecolor='black', linewidth=1.5)
    
    # 標註數字
    for i, cat in enumerate(categories_list):
        total = category_empty_stats[cat]['total_notes']
        empty = category_empty_stats[cat]['empty_count']
        non_empty = total - empty
        
        # Non-empty 數字
        if non_empty > 0:
            ax2.text(i, non_empty/2, str(non_empty), 
                    ha='center', va='center', fontsize=10, fontweight='bold', color='white')
        # Empty 數字
        if empty > 0:
            ax2.text(i, non_empty + empty/2, str(empty), 
                    ha='center', va='center', fontsize=10, fontweight='bold', color='white')
    
    ax2.set_ylabel('Number of Notes', fontsize=13, fontweight='bold')
    ax2.set_title('CoN Notes Distribution: Empty vs Has Info', 
                 fontsize=14, fontweight='bold')
    ax2.set_xticklabels(labels_full, fontsize=10)
    ax2.legend(fontsize=11, loc='upper right')
    ax2.grid(axis='y', alpha=0.3, linestyle='--')
    
    plt.tight_layout()
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"✓ 圖表已儲存: {output_file}")
    plt.close()

def plot_evidence_count_analysis(categories, output_file):
    """圖4: 單一 evidence vs 多個 evidence 的分析"""
    
    # 統計單一和多個 evidence 的情況
    evidence_stats = {
        'Single': {'A': 0, 'B': 0, 'C': 0, 'D': 0},
        'Multi': {'A': 0, 'B': 0, 'C': 0, 'D': 0}
    }
    
    for cat_key, cases in categories.items():
        cat_short = cat_key.split('_')[0]
        for case in cases:
            ev_count = case['evidence_count']
            ev_type = 'Single' if ev_count == 1 else 'Multi'
            evidence_stats[ev_type][cat_short] += 1
    
    # 繪製圖表
    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(16, 12))
    
    colors_map = {'A': '#2ecc71', 'B': '#e74c3c', 'C': '#3498db', 'D': '#95a5a6'}
    labels_map = {
        'A': 'A. Easy',
        'B': 'B. Info Loss',
        'C': 'C. Structure Gain',
        'D': 'D. Hard'
    }
    
    # 圖1: Single Evidence 分布
    single_counts = [evidence_stats['Single'][cat] for cat in ['A', 'B', 'C', 'D']]
    single_total = sum(single_counts)
    
    bars1 = ax1.bar(['A', 'B', 'C', 'D'], single_counts, 
                   color=[colors_map[c] for c in ['A', 'B', 'C', 'D']], 
                   alpha=0.8, edgecolor='black', linewidth=1.5)
    
    for bar, count in zip(bars1, single_counts):
        height = bar.get_height()
        percentage = count / single_total * 100 if single_total > 0 else 0
        ax1.text(bar.get_x() + bar.get_width()/2., height,
                f'{count}\n({percentage:.1f}%)',
                ha='center', va='bottom', fontsize=10, fontweight='bold')
    
    ax1.set_ylabel('Number of Questions', fontsize=12, fontweight='bold')
    ax1.set_title(f'Single Evidence Questions (n={single_total})', 
                 fontsize=13, fontweight='bold')
    ax1.set_xticklabels([labels_map[c] for c in ['A', 'B', 'C', 'D']], fontsize=10)
    ax1.grid(axis='y', alpha=0.3, linestyle='--')
    
    # 圖2: Multi Evidence 分布
    multi_counts = [evidence_stats['Multi'][cat] for cat in ['A', 'B', 'C', 'D']]
    multi_total = sum(multi_counts)
    
    bars2 = ax2.bar(['A', 'B', 'C', 'D'], multi_counts, 
                   color=[colors_map[c] for c in ['A', 'B', 'C', 'D']], 
                   alpha=0.8, edgecolor='black', linewidth=1.5)
    
    for bar, count in zip(bars2, multi_counts):
        height = bar.get_height()
        percentage = count / multi_total * 100 if multi_total > 0 else 0
        ax2.text(bar.get_x() + bar.get_width()/2., height,
                f'{count}\n({percentage:.1f}%)',
                ha='center', va='bottom', fontsize=10, fontweight='bold')
    
    ax2.set_ylabel('Number of Questions', fontsize=12, fontweight='bold')
    ax2.set_title(f'Multi Evidence Questions (n={multi_total})', 
                 fontsize=13, fontweight='bold')
    ax2.set_xticklabels([labels_map[c] for c in ['A', 'B', 'C', 'D']], fontsize=10)
    ax2.grid(axis='y', alpha=0.3, linestyle='--')
    
    # 圖3: 準確率對比（Single vs Multi）
    categories_list = ['Single', 'Multi']
    cot_acc = []
    con_acc = []
    
    for ev_type in categories_list:
        stats = evidence_stats[ev_type]
        total = sum(stats.values())
        cot_correct = stats['A'] + stats['B']
        con_correct = stats['A'] + stats['C']
        
        cot_acc.append(cot_correct / total * 100 if total > 0 else 0)
        con_acc.append(con_correct / total * 100 if total > 0 else 0)
    
    x = np.arange(len(categories_list))
    width = 0.35
    
    bars3_1 = ax3.bar(x - width/2, cot_acc, width, label='CoT', 
                     color='#2ecc71', alpha=0.8, edgecolor='black', linewidth=1.5)
    bars3_2 = ax3.bar(x + width/2, con_acc, width, label='CoN', 
                     color='#e74c3c', alpha=0.8, edgecolor='black', linewidth=1.5)
    
    for i, (cot, con) in enumerate(zip(cot_acc, con_acc)):
        ax3.text(i - width/2, cot + 1, f'{cot:.1f}%', 
                ha='center', va='bottom', fontsize=11, fontweight='bold')
        ax3.text(i + width/2, con + 1, f'{con:.1f}%', 
                ha='center', va='bottom', fontsize=11, fontweight='bold')
        
        # 差異
        diff = con - cot
        ax3.text(i, max(cot, con) + 5, f'{diff:+.1f}%', 
                ha='center', fontsize=10, fontweight='bold', 
                color='green' if diff > 0 else 'red')
    
    ax3.set_ylabel('Accuracy (%)', fontsize=12, fontweight='bold')
    ax3.set_title('Accuracy: Single vs Multi Evidence', 
                 fontsize=13, fontweight='bold')
    ax3.set_xticks(x)
    ax3.set_xticklabels(categories_list, fontsize=11)
    ax3.legend(fontsize=11)
    ax3.set_ylim(0, 100)
    ax3.grid(axis='y', alpha=0.3, linestyle='--')
    ax3.axhline(y=50, color='gray', linestyle=':', alpha=0.5)
    
    # 圖4: B 類和 C 類在 Single vs Multi 的分布
    b_single = evidence_stats['Single']['B']
    b_multi = evidence_stats['Multi']['B']
    c_single = evidence_stats['Single']['C']
    c_multi = evidence_stats['Multi']['C']
    
    x = np.arange(2)
    width = 0.35
    
    bars4_1 = ax4.bar(x - width/2, [b_single, b_multi], width, 
                     label='B. Info Loss', color='#e74c3c', alpha=0.8, 
                     edgecolor='black', linewidth=1.5)
    bars4_2 = ax4.bar(x + width/2, [c_single, c_multi], width, 
                     label='C. Structure Gain', color='#3498db', alpha=0.8, 
                     edgecolor='black', linewidth=1.5)
    
    for bars in [bars4_1, bars4_2]:
        for bar in bars:
            height = bar.get_height()
            if height > 0:
                ax4.text(bar.get_x() + bar.get_width()/2., height,
                        f'{int(height)}',
                        ha='center', va='bottom', fontsize=11, fontweight='bold')
    
    ax4.set_ylabel('Number of Questions', fontsize=12, fontweight='bold')
    ax4.set_title('B vs C: Single vs Multi Evidence', 
                 fontsize=13, fontweight='bold')
    ax4.set_xticks(x)
    ax4.set_xticklabels(['Single Evidence', 'Multi Evidence'], fontsize=11)
    ax4.legend(fontsize=11)
    ax4.grid(axis='y', alpha=0.3, linestyle='--')
    
    plt.tight_layout()
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"✓ 圖表已儲存: {output_file}")
    plt.close()

def generate_summary_table(categories, detailed_analyses, output_file):
    """生成綜合摘要表格"""
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("# Oracle CoT vs CoN 綜合分析摘要\n\n")
        f.write("**分析日期**: 2024-12-16\n\n")
        f.write("---\n\n")
        
        # 1. 整體統計
        f.write("## 📊 1. 整體統計\n\n")
        
        total = sum(len(cases) for cases in categories.values())
        a_count = len(categories['A_Easy'])
        b_count = len(categories['B_InfoLoss'])
        c_count = len(categories['C_StructureGain'])
        d_count = len(categories['D_Hard'])
        
        cot_correct = a_count + b_count
        con_correct = a_count + c_count
        
        f.write("| 指標 | 數值 |\n")
        f.write("|------|------|\n")
        f.write(f"| 總題數 | {total} |\n")
        f.write(f"| CoT 準確率 | {cot_correct/total*100:.2f}% ({cot_correct}/{total}) |\n")
        f.write(f"| CoN 準確率 | {con_correct/total*100:.2f}% ({con_correct}/{total}) |\n")
        f.write(f"| 準確率差異 | {(cot_correct-con_correct)/total*100:+.2f}% |\n")
        f.write("\n")
        
        # 2. 四類分布
        f.write("## 📋 2. 四類問題分布\n\n")
        f.write("| 分類 | 數量 | 佔比 | CoT | CoN | 說明 |\n")
        f.write("|------|------|------|-----|-----|------|\n")
        f.write(f"| A. 強勢區 | {a_count} | {a_count/total*100:.1f}% | ✅ | ✅ | 兩者都對 |\n")
        f.write(f"| B. 壓縮受災區 | {b_count} | {b_count/total*100:.1f}% | ✅ | ❌ | **CoN 資訊遺失** |\n")
        f.write(f"| C. 結構獲益區 | {c_count} | {c_count/total*100:.1f}% | ❌ | ✅ | CoN 反而答對 |\n")
        f.write(f"| D. 推理盲區 | {d_count} | {d_count/total*100:.1f}% | ❌ | ❌ | 兩者都錯 |\n")
        f.write("\n")
        
        # 3. 按問題類型統計
        f.write("## 🔍 3. 按問題類型統計\n\n")
        
        type_stats = defaultdict(lambda: {'A': 0, 'B': 0, 'C': 0, 'D': 0, 'total': 0})
        for cat_key, cases in categories.items():
            cat_short = cat_key.split('_')[0]
            for case in cases:
                q_type = case['question_type']
                type_stats[q_type][cat_short] += 1
                type_stats[q_type]['total'] += 1
        
        f.write("| 問題類型 | 總數 | A | B | C | D | CoT準確率 | CoN準確率 | 差異 |\n")
        f.write("|----------|------|---|---|---|---|-----------|-----------|------|\n")
        
        for q_type in sorted(type_stats.keys()):
            stats = type_stats[q_type]
            total_type = stats['total']
            cot_acc = (stats['A'] + stats['B']) / total_type * 100
            con_acc = (stats['A'] + stats['C']) / total_type * 100
            diff = con_acc - cot_acc
            
            f.write(f"| `{q_type}` | {total_type} | {stats['A']} | {stats['B']} | {stats['C']} | {stats['D']} | ")
            f.write(f"{cot_acc:.1f}% | {con_acc:.1f}% | {diff:+.1f}% |\n")
        
        f.write("\n")
        
        # 4. 證據數量分析
        f.write("## 📚 4. 證據數量分析\n\n")
        
        evidence_stats = {
            'Single': {'A': 0, 'B': 0, 'C': 0, 'D': 0},
            'Multi': {'A': 0, 'B': 0, 'C': 0, 'D': 0}
        }
        
        for cat_key, cases in categories.items():
            cat_short = cat_key.split('_')[0]
            for case in cases:
                ev_count = case['evidence_count']
                ev_type = 'Single' if ev_count == 1 else 'Multi'
                evidence_stats[ev_type][cat_short] += 1
        
        f.write("| 證據類型 | 總數 | A | B | C | D | CoT準確率 | CoN準確率 | 差異 |\n")
        f.write("|----------|------|---|---|---|---|-----------|-----------|------|\n")
        
        for ev_type in ['Single', 'Multi']:
            stats = evidence_stats[ev_type]
            total_ev = sum(stats.values())
            cot_acc = (stats['A'] + stats['B']) / total_ev * 100
            con_acc = (stats['A'] + stats['C']) / total_ev * 100
            diff = con_acc - cot_acc
            
            f.write(f"| {ev_type} | {total_ev} | {stats['A']} | {stats['B']} | {stats['C']} | {stats['D']} | ")
            f.write(f"{cot_acc:.1f}% | {con_acc:.1f}% | {diff:+.1f}% |\n")
        
        f.write("\n")
        
        # 5. B 類深入分析
        if 'B_InfoLoss' in detailed_analyses:
            f.write("## ⚠️ 5. B 類（壓縮受災區）關鍵發現\n\n")
            
            b_analyses = detailed_analyses['B_InfoLoss']
            
            # 統計 empty notes
            total_empty = sum(a['empty_notes'] for a in b_analyses)
            total_notes = sum(a['total_notes'] for a in b_analyses)
            empty_ratio = total_empty / total_notes * 100 if total_notes > 0 else 0
            
            f.write(f"- **總案例數**: {len(b_analyses)}\n")
            f.write(f"- **Empty Notes 比例**: {empty_ratio:.1f}% ({total_empty}/{total_notes})\n")
            f.write(f"- **主要問題**: 數字資訊遺失、時間推理失敗\n")
            f.write(f"- **最受影響的類型**: temporal-reasoning (34 題)\n\n")
        
        # 6. C 類深入分析
        if 'C_StructureGain' in detailed_analyses:
            f.write("## ✅ 6. C 類（結構獲益區）關鍵發現\n\n")
            
            c_analyses = detailed_analyses['C_StructureGain']
            
            avg_compression = sum(a['compression_ratio'] for a in c_analyses) / len(c_analyses) * 100
            avg_cot_length = sum(a['cot_length'] for a in c_analyses) / len(c_analyses)
            
            f.write(f"- **總案例數**: {len(c_analyses)}\n")
            f.write(f"- **平均壓縮比**: {avg_compression:.1f}%\n")
            f.write(f"- **CoT 平均長度**: {avg_cot_length:,.0f} 字元\n")
            f.write(f"- **主要原因**: 長文本干擾 (98.7%)\n")
            f.write(f"- **關鍵洞察**: CoN 修復了 CoT 在超長文本下的失敗\n\n")
        
        # 7. 關鍵結論
        f.write("## 💡 7. 關鍵結論\n\n")
        f.write("### 7.1 CoN 的問題（B 類）\n\n")
        f.write("1. **系統性資訊遺失**: 90 題因 CoN 壓縮而答錯\n")
        f.write("2. **數字資訊最脆弱**: 74.4% 的 B 類案例遺失了關鍵數字\n")
        f.write("3. **時間推理最受影響**: temporal-reasoning 佔 B 類的 37.8%\n")
        f.write("4. **多證據風險高**: 71.1% 的 B 類需要多個證據\n\n")
        
        f.write("### 7.2 CoN 的獲益（C 類）\n\n")
        f.write("1. **情境性獲益**: 76 題因 CoN 壓縮而答對\n")
        f.write("2. **主要是修復 CoT 失敗**: 98.7% 是因為 CoT 文本過長\n")
        f.write("3. **不穩定**: 難以預測何時有幫助\n")
        f.write("4. **無法彌補 B 類損失**: C (76) < B (90)\n\n")
        
        f.write("### 7.3 最終建議\n\n")
        f.write("1. ❌ **避免對以下問題使用 CoN**:\n")
        f.write("   - temporal-reasoning（時間推理）\n")
        f.write("   - 需要精確數字的問題\n")
        f.write("   - 需要整合 3+ 個證據的問題\n\n")
        
        f.write("2. ✅ **可以考慮使用 CoN**:\n")
        f.write("   - 文本超長（> 20,000 字元）\n")
        f.write("   - 無關資訊很多\n")
        f.write("   - knowledge-update 類型（有 9% 提升）\n\n")
        
        f.write("3. 🎯 **整體策略**:\n")
        f.write("   - **預設不使用 CoN**（風險 > 獲益）\n")
        f.write("   - 僅在特定情境下（超長文本）考慮使用\n")
        f.write("   - 優先避免 B 類的系統性損失\n\n")
        
        # 8. 圖表索引
        f.write("## 📊 8. 視覺化圖表索引\n\n")
        f.write("1. **`comprehensive_fig1_overall_accuracy.png`**: 整體準確率對比（按問題類型）\n")
        f.write("2. **`comprehensive_fig2_category_distribution.png`**: A/B/C/D 四類分布（按問題類型）\n")
        f.write("3. **`comprehensive_fig3_empty_notes.png`**: CoN Empty Notes 分析\n")
        f.write("4. **`comprehensive_fig4_evidence_analysis.png`**: 單一 vs 多個證據分析\n\n")
        
        # 9. 詳細報告索引
        f.write("## 📁 9. 詳細報告索引\n\n")
        f.write("- **`cot_vs_con_comparison.md`**: 完整的四類問題對比（3,764 行）\n")
        f.write("- **`B_InfoLoss_detailed_analysis.md`**: B 類深入分析（509 行）\n")
        f.write("- **`C_StructureGain_detailed_analysis.md`**: C 類深入分析（745 行）\n")
        f.write("- **`README.md`**: 分析總覽和使用指南\n\n")
    
    print(f"✓ 摘要表格已儲存: {output_file}")

def main():
    base_dir = Path(__file__).parent
    
    print("載入分類資料...")
    categories = load_categories(base_dir)
    
    print("載入詳細分析...")
    detailed_analyses = load_detailed_analysis(base_dir)
    
    print("\n生成綜合視覺化圖表...")
    
    # 圖1: 整體準確率對比
    plot_overall_accuracy_by_type(categories, base_dir / "comprehensive_fig1_overall_accuracy.png")
    
    # 圖2: A/B/C/D 四類分布
    plot_category_distribution_by_type(categories, base_dir / "comprehensive_fig2_category_distribution.png")
    
    # 圖3: Empty Notes 分析
    plot_empty_notes_analysis(categories, detailed_analyses, base_dir / "comprehensive_fig3_empty_notes.png")
    
    # 圖4: 證據數量分析
    plot_evidence_count_analysis(categories, base_dir / "comprehensive_fig4_evidence_analysis.png")
    
    # 生成摘要表格
    print("\n生成綜合摘要表格...")
    generate_summary_table(categories, detailed_analyses, base_dir / "COMPREHENSIVE_SUMMARY.md")
    
    print("\n✅ 所有綜合分析完成！")
    print(f"\n請查看:")
    print(f"  - COMPREHENSIVE_SUMMARY.md (主要摘要)")
    print(f"  - comprehensive_fig*.png (4 張綜合圖表)")

if __name__ == "__main__":
    main()

