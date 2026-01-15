#!/usr/bin/env python3
"""
生成分類分布圖（類似 Oracle 的 fig1_category_distribution.png）

分類標準：
A. Easy: 兩者都對
B. Info Loss: 第一個對，第二個錯
C. Structure Gain: 第一個錯，第二個對
D. Hard: 兩者都錯

支持：
1. Oracle CoT vs CoN
2. RAG Turn vs Session
"""

import json
import sys
import os
from collections import defaultdict
import matplotlib.pyplot as plt
import numpy as np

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
                qid = entry['question_id']
                # 檢查多種可能的正確性標記方式
                is_correct = False
                if 'autoeval_label' in entry:
                    is_correct = entry['autoeval_label'].get('label', False)
                elif 'is_correct' in entry:
                    is_correct = entry['is_correct']
                elif 'eval_result' in entry:
                    is_correct = entry['eval_result'].get('is_correct', False)
                
                results[qid] = is_correct
            except json.JSONDecodeError:
                continue
    return results

def categorize_questions(results1, results2):
    """將問題分成四類"""
    categories = {
        'A_Easy': [],           # 兩者都對
        'B_InfoLoss': [],       # 第一個對，第二個錯
        'C_StructureGain': [],  # 第一個錯，第二個對
        'D_Hard': []            # 兩者都錯
    }
    
    all_qids = set(results1.keys()) & set(results2.keys())
    
    for qid in all_qids:
        correct1 = results1[qid]
        correct2 = results2[qid]
        
        if correct1 and correct2:
            categories['A_Easy'].append(qid)
        elif correct1 and not correct2:
            categories['B_InfoLoss'].append(qid)
        elif not correct1 and correct2:
            categories['C_StructureGain'].append(qid)
        else:
            categories['D_Hard'].append(qid)
    
    return categories

def plot_category_distribution(categories, output_file, title_prefix="", config1_name="Config 1", config2_name="Config 2"):
    """繪製四類問題的分布"""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
    
    # 左圖：餅圖
    labels = ['A. Easy\n(Both Correct)', f'B. Info Loss\n({config1_name}✓ {config2_name}✗)', 
              f'C. Structure Gain\n({config1_name}✗ {config2_name}✓)', 'D. Hard\n(Both Wrong)']
    sizes = [len(categories['A_Easy']), len(categories['B_InfoLoss']),
             len(categories['C_StructureGain']), len(categories['D_Hard'])]
    colors = ['#2ecc71', '#e74c3c', '#3498db', '#95a5a6']
    explode = (0, 0.1, 0, 0)  # 突出 B 類
    
    total = sum(sizes)
    percentages = [s/total*100 for s in sizes]
    
    ax1.pie(sizes, explode=explode, labels=labels, colors=colors, autopct='%1.1f%%',
            shadow=True, startangle=90, textprops={'fontsize': 10})
    ax1.set_title(f'{title_prefix}Question Distribution by Category\n(Total: {total} questions)', 
                  fontsize=14, fontweight='bold')
    
    # 右圖：長條圖
    cat_names = ['A. Easy', 'B. Info Loss', 'C. Structure\nGain', 'D. Hard']
    bars = ax2.bar(cat_names, sizes, color=colors, alpha=0.7, edgecolor='black')
    
    # 在長條上標註數量和百分比
    for bar, size, pct in zip(bars, sizes, percentages):
        height = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width()/2., height,
                f'{size}\n({pct:.1f}%)',
                ha='center', va='bottom', fontsize=11, fontweight='bold')
    
    ax2.set_ylabel('Number of Questions', fontsize=12)
    ax2.set_title('Question Count by Category', fontsize=14, fontweight='bold')
    ax2.set_ylim(0, max(sizes) * 1.25)
    ax2.grid(axis='y', alpha=0.3)
    
    plt.tight_layout()
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"✓ 圖表已儲存: {output_file}")
    plt.close()
    
    # 打印統計
    print(f"\n分類統計:")
    print(f"  A. Easy (兩者都對): {len(categories['A_Easy'])} ({percentages[0]:.1f}%)")
    print(f"  B. Info Loss ({config1_name}對 {config2_name}錯): {len(categories['B_InfoLoss'])} ({percentages[1]:.1f}%)")
    print(f"  C. Structure Gain ({config1_name}錯 {config2_name}對): {len(categories['C_StructureGain'])} ({percentages[2]:.1f}%)")
    print(f"  D. Hard (兩者都錯): {len(categories['D_Hard'])} ({percentages[3]:.1f}%)")
    
    net_effect = len(categories['C_StructureGain']) - len(categories['B_InfoLoss'])
    print(f"\n淨效果: {net_effect:+d} 題")
    if net_effect > 0:
        print(f"  → {config2_name} 帶來淨收益")
    elif net_effect < 0:
        print(f"  → {config2_name} 造成淨損失")
    else:
        print(f"  → 影響持平")

def main():
    if len(sys.argv) < 5:
        print("用法: python3 create_category_distribution.py <eval_file_1> <eval_file_2> <config1_name> <config2_name> <output_file>")
        print("\n範例 (Oracle):")
        print("  python3 create_category_distribution.py \\")
        print("    generation_logs/.../oracle_cot.eval-results \\")
        print("    generation_logs/.../oracle_con.eval-results \\")
        print("    Oracle\\ CoT Oracle\\ CoN \\")
        print("    analysis_oracle/fig1_category_distribution.png")
        print("\n範例 (RAG):")
        print("  python3 create_category_distribution.py \\")
        print("    generation_logs/.../rag_con_turn.eval-results \\")
        print("    generation_logs/.../rag_con_session.eval-results \\")
        print("    RAG+UF+CoN\\ Turn RAG+UF+CoN\\ Session \\")
        print("    analysis_RAG/rag_category_distribution.png")
        sys.exit(1)
    
    eval_file_1 = sys.argv[1]
    eval_file_2 = sys.argv[2]
    config1_name = sys.argv[3]
    config2_name = sys.argv[4]
    output_file = sys.argv[5]
    
    print(f"載入 {config1_name} 評估結果...")
    results1 = load_eval_results(eval_file_1)
    print(f"  找到 {len(results1)} 題")
    
    print(f"載入 {config2_name} 評估結果...")
    results2 = load_eval_results(eval_file_2)
    print(f"  找到 {len(results2)} 題")
    
    print("\n分類問題...")
    categories = categorize_questions(results1, results2)
    
    print("\n生成圖表...")
    plot_category_distribution(categories, output_file, 
                              title_prefix="", 
                              config1_name=config1_name, 
                              config2_name=config2_name)

if __name__ == '__main__':
    main()

