#!/usr/bin/env python3
"""
視覺化 RAG+UF+CoT vs RAG+UF+CoN 的分析結果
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
        if not file_path.exists():
            print(f"Warning: {file_path} not found")
            categories[cat] = []
            continue
        cases = []
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    cases.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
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
    total = sum(sizes)
    ax1.set_title(f'Question Distribution by Category\n(Total: {total} questions)', 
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
    ax2.set_ylim(0, max(sizes) * 1.15 if sizes else 100)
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
            q_type = case.get('question_type', 'unknown')
            type_stats[q_type][cat_short] += 1
    
    # 準備數據
    question_types = sorted(type_stats.keys())
    a_counts = [type_stats[qt]['A'] for qt in question_types]
    b_counts = [type_stats[qt]['B'] for qt in question_types]
    c_counts = [type_stats[qt]['C'] for qt in question_types]
    d_counts = [type_stats[qt]['D'] for qt in question_types]
    
    # 創建堆疊長條圖
    fig, ax = plt.subplots(figsize=(14, 8))
    
    x = range(len(question_types))
    width = 0.6
    
    p1 = ax.bar(x, a_counts, width, label='A. Easy', color='#2ecc71', alpha=0.8)
    p2 = ax.bar(x, b_counts, width, bottom=a_counts, label='B. Info Loss', color='#e74c3c', alpha=0.8)
    p3 = ax.bar(x, c_counts, width, 
                bottom=[a+b for a, b in zip(a_counts, b_counts)], 
                label='C. Structure Gain', color='#3498db', alpha=0.8)
    p4 = ax.bar(x, d_counts, width,
                bottom=[a+b+c for a, b, c in zip(a_counts, b_counts, c_counts)],
                label='D. Hard', color='#95a5a6', alpha=0.8)
    
    ax.set_xlabel('Question Type', fontsize=12)
    ax.set_ylabel('Number of Questions', fontsize=12)
    ax.set_title('Question Distribution by Type and Category', fontsize=14, fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels(question_types, rotation=45, ha='right')
    ax.legend(loc='upper left')
    ax.grid(axis='y', alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"✓ 圖表已儲存: {output_file}")
    plt.close()

def main():
    import sys
    
    if len(sys.argv) < 2:
        print("用法: python3 visualize_rag_categories.py <categories_dir> [output_dir]")
        print("\n範例:")
        print("  python3 visualize_rag_categories.py analysis_RAG/rag_categories/ analysis_RAG/")
        sys.exit(1)
    
    categories_dir = Path(sys.argv[1])
    output_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else categories_dir
    
    print("="*80)
    print("視覺化 RAG 分類結果")
    print("="*80)
    
    # 載入分類結果
    print(f"\n載入分類結果 from {categories_dir}...")
    categories = load_categories(categories_dir)
    
    total = sum(len(cases) for cases in categories.values())
    print(f"總問題數: {total}")
    for cat_name, cases in categories.items():
        print(f"  {cat_name}: {len(cases)} 題")
    
    # 生成圖表
    print(f"\n生成圖表...")
    plot_category_distribution(categories, output_dir / 'rag_fig1_category_distribution.png')
    plot_question_type_analysis(categories, output_dir / 'rag_fig2_by_question_type.png')
    
    print("\n✅ 視覺化完成！")

if __name__ == '__main__':
    main()


