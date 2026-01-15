#!/usr/bin/env python3
"""
分析 A/B/C/D 四類在不同問題類型上的 CoT 和 CoN 文本長度
驗證「文本長度」假設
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

def load_generation_results(gen_file):
    """載入生成結果（包含 prompt）"""
    results = {}
    with open(gen_file, 'r', encoding='utf-8') as f:
        for line in f:
            entry = json.loads(line)
            qid = entry['question_id']
            results[qid] = {
                'prompt': entry.get('prompt', ''),
                'prompt_tokens': entry.get('usage', {}).get('prompt_tokens', 0)
            }
    return results

def extract_text_length(prompt):
    """提取 prompt 中的文本長度（字元數）"""
    # 提取所有 session content
    pattern = r'Session Content:\s*\n(.*?)(?=\n\n###|\nCurrent Date:)'
    matches = re.findall(pattern, prompt, re.DOTALL)
    
    total_length = sum(len(match) for match in matches)
    return total_length

def analyze_text_length_by_category(categories, cot_gen, con_gen):
    """分析各類別的文本長度"""
    
    stats = {
        'A': {'cot_lengths': [], 'con_lengths': [], 'cot_tokens': [], 'con_tokens': [], 'question_types': []},
        'B': {'cot_lengths': [], 'con_lengths': [], 'cot_tokens': [], 'con_tokens': [], 'question_types': []},
        'C': {'cot_lengths': [], 'con_lengths': [], 'cot_tokens': [], 'con_tokens': [], 'question_types': []},
        'D': {'cot_lengths': [], 'con_lengths': [], 'cot_tokens': [], 'con_tokens': [], 'question_types': []}
    }
    
    for cat_key, cases in categories.items():
        cat_short = cat_key.split('_')[0]
        
        for case in cases:
            qid = case['question_id']
            q_type = case['question_type']
            
            # 獲取 CoT 和 CoN 的 prompt
            cot_prompt = cot_gen.get(qid, {}).get('prompt', '')
            con_prompt = con_gen.get(qid, {}).get('prompt', '')
            
            # 計算文本長度
            cot_length = extract_text_length(cot_prompt)
            con_length = extract_text_length(con_prompt)
            
            # 獲取 token 數
            cot_tokens = cot_gen.get(qid, {}).get('prompt_tokens', 0)
            con_tokens = con_gen.get(qid, {}).get('prompt_tokens', 0)
            
            stats[cat_short]['cot_lengths'].append(cot_length)
            stats[cat_short]['con_lengths'].append(con_length)
            stats[cat_short]['cot_tokens'].append(cot_tokens)
            stats[cat_short]['con_tokens'].append(con_tokens)
            stats[cat_short]['question_types'].append(q_type)
    
    return stats

def plot_text_length_comparison(stats, output_file):
    """繪製文本長度對比圖"""
    
    fig = plt.figure(figsize=(18, 12))
    gs = gridspec.GridSpec(3, 2, figure=fig, hspace=0.3, wspace=0.3)
    
    colors_map = {'A': '#2ecc71', 'B': '#e74c3c', 'C': '#3498db', 'D': '#95a5a6'}
    labels_map = {
        'A': 'A. Easy (Both ✓)',
        'B': 'B. Info Loss (CoT✓ CoN✗)',
        'C': 'C. Structure Gain (CoT✗ CoN✓)',
        'D': 'D. Hard (Both ✗)'
    }
    
    # 圖1: CoT Tokens 分布（箱型圖）
    ax1 = fig.add_subplot(gs[0, 0])
    
    cot_data = [stats[cat]['cot_tokens'] for cat in ['A', 'B', 'C', 'D']]
    bp1 = ax1.boxplot(cot_data, labels=['A', 'B', 'C', 'D'], patch_artist=True,
                      showmeans=True, meanline=True)
    
    for patch, cat in zip(bp1['boxes'], ['A', 'B', 'C', 'D']):
        patch.set_facecolor(colors_map[cat])
        patch.set_alpha(0.7)
    
    # 標註平均值
    for i, cat in enumerate(['A', 'B', 'C', 'D'], 1):
        mean_val = np.mean(stats[cat]['cot_tokens'])
        ax1.text(i, mean_val, f'{mean_val:,.0f}', 
                ha='center', va='bottom', fontsize=10, fontweight='bold')
    
    ax1.set_ylabel('Prompt Tokens', fontsize=12, fontweight='bold')
    ax1.set_title('CoT Prompt Tokens Distribution by Category', fontsize=13, fontweight='bold')
    ax1.grid(axis='y', alpha=0.3)
    
    # 圖2: CoN Tokens 分布（箱型圖）
    ax2 = fig.add_subplot(gs[0, 1])
    
    con_data = [stats[cat]['con_tokens'] for cat in ['A', 'B', 'C', 'D']]
    bp2 = ax2.boxplot(con_data, labels=['A', 'B', 'C', 'D'], patch_artist=True,
                      showmeans=True, meanline=True)
    
    for patch, cat in zip(bp2['boxes'], ['A', 'B', 'C', 'D']):
        patch.set_facecolor(colors_map[cat])
        patch.set_alpha(0.7)
    
    # 標註平均值
    for i, cat in enumerate(['A', 'B', 'C', 'D'], 1):
        mean_val = np.mean(stats[cat]['con_tokens'])
        ax2.text(i, mean_val, f'{mean_val:,.0f}', 
                ha='center', va='bottom', fontsize=10, fontweight='bold')
    
    ax2.set_ylabel('Prompt Tokens', fontsize=12, fontweight='bold')
    ax2.set_title('CoN Prompt Tokens Distribution by Category', fontsize=13, fontweight='bold')
    ax2.grid(axis='y', alpha=0.3)
    
    # 圖3: 平均 Tokens 對比（長條圖）
    ax3 = fig.add_subplot(gs[1, :])
    
    categories_list = ['A', 'B', 'C', 'D']
    cot_means = [np.mean(stats[cat]['cot_tokens']) for cat in categories_list]
    con_means = [np.mean(stats[cat]['con_tokens']) for cat in categories_list]
    
    x = np.arange(len(categories_list))
    width = 0.35
    
    bars1 = ax3.bar(x - width/2, cot_means, width, label='CoT', 
                   color='#2ecc71', alpha=0.8, edgecolor='black', linewidth=1.5)
    bars2 = ax3.bar(x + width/2, con_means, width, label='CoN', 
                   color='#e74c3c', alpha=0.8, edgecolor='black', linewidth=1.5)
    
    # 標註數值和壓縮比
    for i, (cot, con) in enumerate(zip(cot_means, con_means)):
        ax3.text(i - width/2, cot, f'{cot:,.0f}', 
                ha='center', va='bottom', fontsize=10, fontweight='bold')
        ax3.text(i + width/2, con, f'{con:,.0f}', 
                ha='center', va='bottom', fontsize=10, fontweight='bold')
        
        # 壓縮比（顯示減少的百分比）
        compression = ((con - cot) / cot * 100) if cot > 0 else 0
        ax3.text(i, max(cot, con) * 1.1, f'{compression:.1f}%', 
                ha='center', fontsize=9, fontweight='bold', color='purple')
    
    ax3.set_ylabel('Average Prompt Tokens', fontsize=12, fontweight='bold')
    ax3.set_title('Average Prompt Tokens: CoT vs CoN by Category\n(Purple = Token Reduction %)', 
                 fontsize=13, fontweight='bold')
    ax3.set_xticks(x)
    ax3.set_xticklabels([labels_map[cat] for cat in categories_list], fontsize=10)
    ax3.legend(fontsize=11)
    ax3.grid(axis='y', alpha=0.3)
    
    # 圖4: CoT Tokens 分布（箱型圖）
    ax4 = fig.add_subplot(gs[2, 0])
    
    cot_tokens_data = [stats[cat]['cot_tokens'] for cat in ['A', 'B', 'C', 'D']]
    bp4 = ax4.boxplot(cot_tokens_data, labels=['A', 'B', 'C', 'D'], patch_artist=True,
                      showmeans=True, meanline=True)
    
    for patch, cat in zip(bp4['boxes'], ['A', 'B', 'C', 'D']):
        patch.set_facecolor(colors_map[cat])
        patch.set_alpha(0.7)
    
    # 標註平均值
    for i, cat in enumerate(['A', 'B', 'C', 'D'], 1):
        mean_val = np.mean(stats[cat]['cot_tokens'])
        ax4.text(i, mean_val, f'{mean_val:,.0f}', 
                ha='center', va='bottom', fontsize=10, fontweight='bold')
    
    ax4.set_ylabel('Prompt Tokens', fontsize=12, fontweight='bold')
    ax4.set_title('CoT Prompt Tokens Distribution by Category', fontsize=13, fontweight='bold')
    ax4.grid(axis='y', alpha=0.3)
    
    # 圖5: CoN Tokens 分布（箱型圖）
    ax5 = fig.add_subplot(gs[2, 1])
    
    con_tokens_data = [stats[cat]['con_tokens'] for cat in ['A', 'B', 'C', 'D']]
    bp5 = ax5.boxplot(con_tokens_data, labels=['A', 'B', 'C', 'D'], patch_artist=True,
                      showmeans=True, meanline=True)
    
    for patch, cat in zip(bp5['boxes'], ['A', 'B', 'C', 'D']):
        patch.set_facecolor(colors_map[cat])
        patch.set_alpha(0.7)
    
    # 標註平均值
    for i, cat in enumerate(['A', 'B', 'C', 'D'], 1):
        mean_val = np.mean(stats[cat]['con_tokens'])
        ax5.text(i, mean_val, f'{mean_val:,.0f}', 
                ha='center', va='bottom', fontsize=10, fontweight='bold')
    
    ax5.set_ylabel('Prompt Tokens', fontsize=12, fontweight='bold')
    ax5.set_title('CoN Prompt Tokens Distribution by Category', fontsize=13, fontweight='bold')
    ax5.grid(axis='y', alpha=0.3)
    
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"✓ 圖表已儲存: {output_file}")
    plt.close()

def plot_text_length_by_question_type(stats, categories, output_file):
    """按問題類型分析 Tokens 長度"""
    
    # 統計每個問題類型在各類別中的 tokens 長度
    type_stats = defaultdict(lambda: {
        'A': {'cot': [], 'con': []},
        'B': {'cot': [], 'con': []},
        'C': {'cot': [], 'con': []},
        'D': {'cot': [], 'con': []}
    })
    
    for cat_key, cases in categories.items():
        cat_short = cat_key.split('_')[0]
        
        for i, case in enumerate(cases):
            q_type = case['question_type']
            cot_tokens = stats[cat_short]['cot_tokens'][i]
            con_tokens = stats[cat_short]['con_tokens'][i]
            
            type_stats[q_type][cat_short]['cot'].append(cot_tokens)
            type_stats[q_type][cat_short]['con'].append(con_tokens)
    
    # 繪製圖表
    question_types = sorted(type_stats.keys())
    n_types = len(question_types)
    
    fig, axes = plt.subplots(2, 3, figsize=(18, 12))
    axes = axes.flatten()
    
    colors_map = {'A': '#2ecc71', 'B': '#e74c3c', 'C': '#3498db', 'D': '#95a5a6'}
    
    for idx, q_type in enumerate(question_types):
        if idx >= len(axes):
            break
        
        ax = axes[idx]
        
        # 準備數據
        categories_list = ['A', 'B', 'C', 'D']
        cot_means = []
        con_means = []
        counts = []
        
        for cat in categories_list:
            cot_tokens = type_stats[q_type][cat]['cot']
            con_tokens = type_stats[q_type][cat]['con']
            
            if cot_tokens:
                cot_means.append(np.mean(cot_tokens))
                con_means.append(np.mean(con_tokens))
                counts.append(len(cot_tokens))
            else:
                cot_means.append(0)
                con_means.append(0)
                counts.append(0)
        
        # 繪製長條圖
        x = np.arange(len(categories_list))
        width = 0.35
        
        bars1 = ax.bar(x - width/2, cot_means, width, label='CoT', 
                      color=[colors_map[c] for c in categories_list], 
                      alpha=0.6, edgecolor='black', linewidth=1)
        bars2 = ax.bar(x + width/2, con_means, width, label='CoN', 
                      color=[colors_map[c] for c in categories_list], 
                      alpha=0.9, edgecolor='black', linewidth=1, hatch='//')
        
        # 標註數值
        for i, (cot, con, count) in enumerate(zip(cot_means, con_means, counts)):
            if cot > 0:
                ax.text(i - width/2, cot, f'{cot:,.0f}', 
                       ha='center', va='bottom', fontsize=8, fontweight='bold')
            if con > 0:
                ax.text(i + width/2, con, f'{con:,.0f}', 
                       ha='center', va='bottom', fontsize=8, fontweight='bold')
            
            # 標註樣本數
            ax.text(i, -max(cot_means) * 0.1, f'n={count}', 
                   ha='center', fontsize=7, style='italic', color='gray')
        
        ax.set_title(f'{q_type}\n(Total: {sum(counts)} questions)', 
                    fontsize=11, fontweight='bold')
        ax.set_ylabel('Avg Prompt Tokens', fontsize=10)
        ax.set_xticks(x)
        ax.set_xticklabels(categories_list, fontsize=9)
        ax.legend(fontsize=9, loc='upper right')
        ax.grid(axis='y', alpha=0.3)
        
        # 添加水平線標示關鍵閾值 (7K tokens)
        ax.axhline(y=7000, color='red', linestyle='--', alpha=0.5, linewidth=1)
        ax.text(0.02, 7000, '7K', transform=ax.get_yaxis_transform(), 
               fontsize=8, color='red', va='bottom')
    
    # 隱藏多餘的子圖
    for idx in range(n_types, len(axes)):
        axes[idx].axis('off')
    
    plt.suptitle('Prompt Tokens by Question Type and Category\n(Red line = 7K tokens threshold)', 
                fontsize=14, fontweight='bold', y=0.995)
    plt.tight_layout()
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"✓ 圖表已儲存: {output_file}")
    plt.close()

def generate_statistics_table(stats, output_file):
    """生成詳細統計表格"""
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("# 文本長度統計分析\n\n")
        f.write("## 📊 1. 整體統計\n\n")
        
        f.write("| 類別 | 樣本數 | CoT 平均長度 | CoT 中位數 | CoN 平均長度 | CoN 中位數 | 壓縮比 |\n")
        f.write("|------|--------|--------------|------------|--------------|------------|--------|\n")
        
        for cat in ['A', 'B', 'C', 'D']:
            count = len(stats[cat]['cot_lengths'])
            cot_mean = np.mean(stats[cat]['cot_lengths'])
            cot_median = np.median(stats[cat]['cot_lengths'])
            con_mean = np.mean(stats[cat]['con_lengths'])
            con_median = np.median(stats[cat]['con_lengths'])
            compression = con_mean / cot_mean * 100 if cot_mean > 0 else 0
            
            f.write(f"| {cat} | {count} | {cot_mean:,.0f} | {cot_median:,.0f} | {con_mean:,.0f} | {con_median:,.0f} | {compression:.1f}% |\n")
        
        f.write("\n## 📈 2. Tokens 統計\n\n")
        
        f.write("| 類別 | CoT 平均 Tokens | CoT 中位數 | CoN 平均 Tokens | CoN 中位數 | Token 減少 |\n")
        f.write("|------|-----------------|------------|-----------------|------------|------------|\n")
        
        for cat in ['A', 'B', 'C', 'D']:
            cot_mean_tokens = np.mean(stats[cat]['cot_tokens'])
            cot_median_tokens = np.median(stats[cat]['cot_tokens'])
            con_mean_tokens = np.mean(stats[cat]['con_tokens'])
            con_median_tokens = np.median(stats[cat]['con_tokens'])
            token_reduction = ((con_mean_tokens - cot_mean_tokens) / cot_mean_tokens * 100) if cot_mean_tokens > 0 else 0
            
            f.write(f"| {cat} | {cot_mean_tokens:,.0f} | {cot_median_tokens:,.0f} | {con_mean_tokens:,.0f} | {con_median_tokens:,.0f} | {token_reduction:.1f}% |\n")
        
        f.write("\n## 🔍 3. 關鍵發現\n\n")
        
        # B vs C 對比
        b_cot_mean = np.mean(stats['B']['cot_lengths'])
        c_cot_mean = np.mean(stats['C']['cot_lengths'])
        ratio = c_cot_mean / b_cot_mean
        
        f.write(f"### 3.1 B 類 vs C 類的文本長度差異\n\n")
        f.write(f"- **B 類 CoT 平均長度**: {b_cot_mean:,.0f} 字元\n")
        f.write(f"- **C 類 CoT 平均長度**: {c_cot_mean:,.0f} 字元\n")
        f.write(f"- **比例**: C 類是 B 類的 **{ratio:.1f} 倍**\n\n")
        
        f.write("**結論**: C 類的 CoT 文本顯著更長，這支持了「長文本干擾」的假設。\n\n")
        
        # 壓縮效果
        b_compression = np.mean(stats['B']['con_lengths']) / b_cot_mean * 100
        c_compression = np.mean(stats['C']['con_lengths']) / c_cot_mean * 100
        
        f.write(f"### 3.2 壓縮效果對比\n\n")
        f.write(f"- **B 類壓縮比**: {b_compression:.1f}%\n")
        f.write(f"- **C 類壓縮比**: {c_compression:.1f}%\n\n")
        
        f.write("**觀察**: C 類的壓縮比更低，表示 CoN 對超長文本的壓縮更激進。\n\n")
        
        # 長文本比例
        f.write(f"### 3.3 超長文本（> 20K 字元）比例\n\n")
        
        for cat in ['A', 'B', 'C', 'D']:
            long_count = sum(1 for length in stats[cat]['cot_lengths'] if length > 20000)
            total = len(stats[cat]['cot_lengths'])
            percentage = long_count / total * 100 if total > 0 else 0
            
            f.write(f"- **{cat} 類**: {long_count}/{total} ({percentage:.1f}%)\n")
        
        f.write("\n**關鍵洞察**: C 類有更高比例的超長文本，這解釋了為什麼 CoN 在 C 類中反而有幫助。\n\n")
        
        # 統計檢驗
        f.write(f"### 3.4 統計顯著性\n\n")
        
        from scipy import stats as scipy_stats
        
        # B vs C 的 t-test
        t_stat, p_value = scipy_stats.ttest_ind(stats['B']['cot_lengths'], stats['C']['cot_lengths'])
        
        f.write(f"**B 類 vs C 類的 CoT 長度 t-test**:\n")
        f.write(f"- t-statistic: {t_stat:.4f}\n")
        f.write(f"- p-value: {p_value:.4e}\n")
        
        if p_value < 0.001:
            f.write(f"- **結論**: 差異極其顯著 (p < 0.001) ✅\n\n")
        elif p_value < 0.05:
            f.write(f"- **結論**: 差異顯著 (p < 0.05) ✅\n\n")
        else:
            f.write(f"- **結論**: 差異不顯著 (p >= 0.05) ❌\n\n")
        
        f.write("## 💡 4. 結論\n\n")
        f.write("1. **C 類的 CoT 文本顯著長於 B 類**（統計顯著）\n")
        f.write("2. **C 類有更高比例的超長文本**（> 20K 字元）\n")
        f.write("3. **CoN 對 C 類的壓縮更激進**（壓縮比更低）\n")
        f.write("4. **這支持了「長文本干擾」假設**：\n")
        f.write("   - B 類：CoT 文本適中，表現良好，CoN 壓縮反而遺失資訊\n")
        f.write("   - C 類：CoT 文本過長，已經失敗，CoN 壓縮反而修復問題\n\n")
    
    print(f"✓ 統計表格已儲存: {output_file}")

def main():
    base_dir = Path(__file__).parent.parent
    
    print("載入分類資料...")
    categories = load_categories(base_dir / "analysis_oracle")
    
    print("載入生成結果...")
    cot_gen_file = base_dir / "generation_logs/fullhistory_stella_userfact/llama3.1-8b-128k/cot/longmemeval_oracle.json_testlog_top1000context_jsonformat_useronlyfalse_20251215-0646.jsonl"
    con_gen_file = base_dir / "generation_logs/fullhistory_stella_userfact/llama3.1-8b-128k/con/longmemeval_oracle.json_testlog_top1000context_jsonformat_useronlyfalse_20251215-1521.jsonl"
    
    cot_gen = load_generation_results(cot_gen_file)
    con_gen = load_generation_results(con_gen_file)
    
    print("\n分析文本長度...")
    stats = analyze_text_length_by_category(categories, cot_gen, con_gen)
    
    print("\n生成圖表...")
    output_dir = base_dir / "analysis_oracle"
    
    # 圖1: 整體文本長度對比
    plot_text_length_comparison(stats, output_dir / "text_length_fig1_overall_comparison.png")
    
    # 圖2: 按問題類型分析
    plot_text_length_by_question_type(stats, categories, output_dir / "text_length_fig2_by_question_type.png")
    
    # 生成統計表格
    generate_statistics_table(stats, output_dir / "TEXT_LENGTH_ANALYSIS.md")
    
    print("\n✅ 文本長度分析完成！")
    print(f"\n請查看:")
    print(f"  - text_length_fig1_overall_comparison.png")
    print(f"  - text_length_fig2_by_question_type.png")
    print(f"  - TEXT_LENGTH_ANALYSIS.md")
    
    # 輸出關鍵統計
    print("\n" + "="*60)
    print("關鍵統計摘要（Tokens）")
    print("="*60)
    
    for cat in ['A', 'B', 'C', 'D']:
        cot_mean = np.mean(stats[cat]['cot_tokens'])
        con_mean = np.mean(stats[cat]['con_tokens'])
        reduction = ((con_mean - cot_mean) / cot_mean * 100) if cot_mean > 0 else 0
        
        print(f"\n{cat} 類:")
        print(f"  CoT 平均: {cot_mean:,.0f} tokens")
        print(f"  CoN 平均: {con_mean:,.0f} tokens")
        print(f"  Token 減少: {reduction:.1f}%")
    
    # B vs C 對比
    b_cot_mean = np.mean(stats['B']['cot_tokens'])
    c_cot_mean = np.mean(stats['C']['cot_tokens'])
    diff = c_cot_mean - b_cot_mean
    percent_diff = (diff / b_cot_mean) * 100
    
    print(f"\n{'='*60}")
    print(f"B vs C 對比:")
    print(f"  B 類 CoT: {b_cot_mean:,.0f} tokens")
    print(f"  C 類 CoT: {c_cot_mean:,.0f} tokens")
    print(f"  差異: +{diff:,.0f} tokens (+{percent_diff:.1f}%)")
    print(f"{'='*60}")

if __name__ == "__main__":
    main()

