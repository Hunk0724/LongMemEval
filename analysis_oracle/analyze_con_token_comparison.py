#!/usr/bin/env python3
"""
比較不同 CoN 版本的 token 使用情況
驗證不同 CoN prompt 是否真的產生了不同長度的壓縮文本
"""

import json
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path
from collections import defaultdict
import sys
import argparse

# 設定字體
import matplotlib
matplotlib.rcParams['font.sans-serif'] = ['DejaVu Sans', 'Arial Unicode MS']
matplotlib.rcParams['axes.unicode_minus'] = False

def load_bc_question_ids(bc_testset_file):
    """載入 B+C 測試集的問題 ID 和 question_type"""
    bc_questions = {}
    with open(bc_testset_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
        for entry in data:
            bc_questions[entry['question_id']] = {
                'question_type': entry.get('question_type', 'unknown')
            }
    return bc_questions

def identify_bc_categories(cot_results, con_origin_results):
    """根據 CoT 和 CoN_origin 的結果識別 B 和 C 類"""
    b_category = set()  # CoT 對，CoN 錯
    c_category = set()  # CoT 錯，CoN 對
    
    for qid in cot_results.keys():
        if qid not in con_origin_results:
            continue
        
        cot_correct = cot_results[qid]['is_correct']
        con_correct = con_origin_results[qid]['is_correct']
        
        if cot_correct and not con_correct:
            b_category.add(qid)
        elif not cot_correct and con_correct:
            c_category.add(qid)
    
    return b_category, c_category

def load_eval_results(eval_file, bc_question_ids=None):
    """載入評估結果"""
    results = {}
    with open(eval_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            entry = json.loads(line)
            question_id = entry['question_id']
            
            # 如果指定了 bc_question_ids，只保留 B+C 類的問題
            if bc_question_ids is not None and question_id not in bc_question_ids:
                continue
            
            results[question_id] = {
                'is_correct': entry['autoeval_label']['label'],
                'question_type': bc_question_ids.get(question_id, {}).get('question_type', 'unknown') if bc_question_ids else entry.get('question_type', 'unknown')
            }
    return results

def load_generation_results(gen_file, bc_question_ids=None):
    """載入生成結果（包含 token 資訊）"""
    results = {}
    with open(gen_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            entry = json.loads(line)
            qid = entry['question_id']
            
            # 如果指定了 bc_question_ids，只保留 B+C 類的問題
            if bc_question_ids is not None and qid not in bc_question_ids:
                continue
            
            # 優先使用 prompt_token_count，其次使用 prompt_tokens
            prompt_tokens = entry.get('tokens', {}).get('prompt_token_count', 
                                entry.get('usage', {}).get('prompt_tokens', 0))
            
            results[qid] = {
                'prompt_tokens': prompt_tokens,
                'question_type': bc_question_ids.get(qid, {}).get('question_type', 'unknown') if bc_question_ids else entry.get('question_type', 'unknown')
            }
    return results

def calculate_token_stats(gen_results, category_qids, bc_questions):
    """計算某一類別的 token 統計"""
    tokens = []
    by_qtype = defaultdict(list)
    
    for qid in category_qids:
        if qid in gen_results:
            token_count = gen_results[qid]['prompt_tokens']
            tokens.append(token_count)
            
            qtype = bc_questions.get(qid, {}).get('question_type', 'unknown')
            by_qtype[qtype].append(token_count)
    
    if not tokens:
        return None
    
    stats = {
        'mean': np.mean(tokens),
        'median': np.median(tokens),
        'min': np.min(tokens),
        'max': np.max(tokens),
        'std': np.std(tokens),
        'by_qtype': {}
    }
    
    for qtype, qtype_tokens in by_qtype.items():
        stats['by_qtype'][qtype] = {
            'mean': np.mean(qtype_tokens),
            'count': len(qtype_tokens)
        }
    
    return stats

def plot_token_comparison(versions_data, b_category, c_category, bc_questions, output_dir):
    """繪製 token 使用情況比較圖"""
    output_dir = Path(output_dir)
    output_dir.mkdir(exist_ok=True)
    
    # 準備數據
    version_names = []
    b_means = []
    c_means = []
    b_stds = []
    c_stds = []
    
    for version_name in sorted(versions_data.keys()):
        gen_results = versions_data[version_name]
        
        # 計算 B 類統計
        b_stats = calculate_token_stats(gen_results, b_category, bc_questions)
        if b_stats:
            version_names.append(version_name)
            b_means.append(b_stats['mean'])
            b_stds.append(b_stats['std'])
            
            # 計算 C 類統計
            c_stats = calculate_token_stats(gen_results, c_category, bc_questions)
            if c_stats:
                c_means.append(c_stats['mean'])
                c_stds.append(c_stats['std'])
            else:
                c_means.append(0)
                c_stds.append(0)
    
    # 繪製總體比較圖
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))
    
    x = np.arange(len(version_names))
    width = 0.35
    
    # B 類
    ax1.bar(x, b_means, width, yerr=b_stds, capsize=5, alpha=0.8, 
            color='#e74c3c', label='B Class (CoT ✓, CoN ✗)')
    ax1.set_xlabel('Version', fontsize=12)
    ax1.set_ylabel('Average Prompt Tokens', fontsize=12)
    ax1.set_title('B Class: Token Usage Comparison', fontsize=14, fontweight='bold')
    ax1.set_xticks(x)
    ax1.set_xticklabels(version_names, rotation=45, ha='right')
    ax1.legend()
    ax1.grid(axis='y', alpha=0.3)
    
    # 添加數值標籤
    for i, (mean, std) in enumerate(zip(b_means, b_stds)):
        ax1.text(i, mean + std + 50, f'{int(mean)}±{int(std)}', 
                ha='center', va='bottom', fontsize=9)
    
    # C 類
    ax2.bar(x, c_means, width, yerr=c_stds, capsize=5, alpha=0.8,
            color='#3498db', label='C Class (CoT ✗, CoN ✓)')
    ax2.set_xlabel('Version', fontsize=12)
    ax2.set_ylabel('Average Prompt Tokens', fontsize=12)
    ax2.set_title('C Class: Token Usage Comparison', fontsize=14, fontweight='bold')
    ax2.set_xticks(x)
    ax2.set_xticklabels(version_names, rotation=45, ha='right')
    ax2.legend()
    ax2.grid(axis='y', alpha=0.3)
    
    # 添加數值標籤
    for i, (mean, std) in enumerate(zip(c_means, c_stds)):
        ax2.text(i, mean + std + 50, f'{int(mean)}±{int(std)}', 
                ha='center', va='bottom', fontsize=9)
    
    plt.tight_layout()
    plt.savefig(output_dir / 'con_token_comparison_bc.png', dpi=300, bbox_inches='tight')
    print(f"✅ 已生成: {output_dir / 'con_token_comparison_bc.png'}")
    plt.close()
    
    # 繪製按問題類型分組的比較圖
    plot_by_question_type(versions_data, b_category, c_category, bc_questions, output_dir)

def plot_by_question_type(versions_data, b_category, c_category, bc_questions, output_dir):
    """按問題類型繪製比較圖"""
    # 收集所有問題類型
    all_qtypes = set()
    for qid in list(b_category) + list(c_category):
        qtype = bc_questions.get(qid, {}).get('question_type', 'unknown')
        all_qtypes.add(qtype)
    
    all_qtypes = sorted(all_qtypes)
    
    # 準備數據
    versions = sorted(versions_data.keys())
    
    for category_name, category_qids in [('B', b_category), ('C', c_category)]:
        fig, axes = plt.subplots(2, 3, figsize=(18, 10))
        axes = axes.flatten()
        
        for idx, qtype in enumerate(all_qtypes):
            if idx >= len(axes):
                break
            
            ax = axes[idx]
            version_names = []
            means = []
            stds = []
            
            for version in versions:
                gen_results = versions_data[version]
                
                # 收集該問題類型的 tokens
                tokens = []
                for qid in category_qids:
                    if qid in gen_results:
                        if bc_questions.get(qid, {}).get('question_type') == qtype:
                            tokens.append(gen_results[qid]['prompt_tokens'])
                
                if tokens:
                    version_names.append(version)
                    means.append(np.mean(tokens))
                    stds.append(np.std(tokens))
            
            if means:
                x = np.arange(len(version_names))
                color = '#e74c3c' if category_name == 'B' else '#3498db'
                ax.bar(x, means, yerr=stds, capsize=5, alpha=0.8, color=color)
                ax.set_title(f'{qtype} (n={len(tokens)})', fontsize=11, fontweight='bold')
                ax.set_ylabel('Tokens', fontsize=10)
                ax.set_xticks(x)
                ax.set_xticklabels(version_names, rotation=45, ha='right', fontsize=9)
                ax.grid(axis='y', alpha=0.3)
                
                # 添加數值標籤
                for i, mean in enumerate(means):
                    ax.text(i, mean + stds[i] + 50, f'{int(mean)}', 
                           ha='center', va='bottom', fontsize=8)
        
        # 隱藏多餘的子圖
        for idx in range(len(all_qtypes), len(axes)):
            axes[idx].axis('off')
        
        plt.suptitle(f'{category_name} Class: Token Usage by Question Type', 
                    fontsize=14, fontweight='bold', y=0.995)
        plt.tight_layout()
        plt.savefig(output_dir / f'con_token_comparison_{category_name}_by_qtype.png', 
                   dpi=300, bbox_inches='tight')
        print(f"✅ 已生成: {output_dir / f'con_token_comparison_{category_name}_by_qtype.png'}")
        plt.close()

def print_token_statistics(versions_data, b_category, c_category, bc_questions):
    """打印詳細的 token 統計"""
    print("\n" + "="*80)
    print("TOKEN USAGE STATISTICS")
    print("="*80)
    
    for version_name in sorted(versions_data.keys()):
        print(f"\n📊 {version_name}")
        print("-" * 80)
        
        gen_results = versions_data[version_name]
        
        # B 類統計
        b_stats = calculate_token_stats(gen_results, b_category, bc_questions)
        if b_stats:
            print(f"\n  B Class (CoT ✓, CoN ✗) - {len(b_category)} questions:")
            print(f"    Mean: {b_stats['mean']:.0f} tokens")
            print(f"    Median: {b_stats['median']:.0f} tokens")
            print(f"    Std: {b_stats['std']:.0f} tokens")
            print(f"    Range: [{b_stats['min']:.0f}, {b_stats['max']:.0f}]")
            
            if b_stats['by_qtype']:
                print(f"\n    By Question Type:")
                for qtype in sorted(b_stats['by_qtype'].keys()):
                    qtype_data = b_stats['by_qtype'][qtype]
                    print(f"      {qtype:30s}: {qtype_data['mean']:6.0f} tokens (n={qtype_data['count']})")
        
        # C 類統計
        c_stats = calculate_token_stats(gen_results, c_category, bc_questions)
        if c_stats:
            print(f"\n  C Class (CoT ✗, CoN ✓) - {len(c_category)} questions:")
            print(f"    Mean: {c_stats['mean']:.0f} tokens")
            print(f"    Median: {c_stats['median']:.0f} tokens")
            print(f"    Std: {c_stats['std']:.0f} tokens")
            print(f"    Range: [{c_stats['min']:.0f}, {c_stats['max']:.0f}]")
            
            if c_stats['by_qtype']:
                print(f"\n    By Question Type:")
                for qtype in sorted(c_stats['by_qtype'].keys()):
                    qtype_data = c_stats['by_qtype'][qtype]
                    print(f"      {qtype:30s}: {qtype_data['mean']:6.0f} tokens (n={qtype_data['count']})")

def main():
    parser = argparse.ArgumentParser(description='比較不同 CoN 版本的 token 使用情況')
    parser.add_argument('--bc-testset', type=str, 
                       default='data/longmemeval_oracle_bc_only.json',
                       help='B+C 測試集檔案')
    parser.add_argument('--cot-gen', type=str, required=True,
                       help='CoT 生成結果檔案')
    parser.add_argument('--cot-eval', type=str, required=True,
                       help='CoT 評估結果檔案')
    parser.add_argument('--con-origin-gen', type=str, required=True,
                       help='CoN origin 生成結果檔案')
    parser.add_argument('--con-origin-eval', type=str, required=True,
                       help='CoN origin 評估結果檔案')
    parser.add_argument('--con-versions', type=str, nargs='+',
                       help='新 CoN 版本的生成結果檔案 (格式: name:gen_file)')
    parser.add_argument('--output-dir', type=str, 
                       default='analysis_oracle',
                       help='輸出目錄')
    
    args = parser.parse_args()
    
    # 載入 B+C 測試集
    print("📂 載入 B+C 測試集...")
    bc_questions = load_bc_question_ids(args.bc_testset)
    print(f"   找到 {len(bc_questions)} 個問題")
    
    # 載入 CoT 和 CoN_origin 評估結果（用於識別 B/C 類）
    print("\n📂 載入 CoT 和 CoN_origin 評估結果...")
    cot_eval_results = load_eval_results(args.cot_eval)
    con_origin_eval_results = load_eval_results(args.con_origin_eval)
    
    # 識別 B 和 C 類
    print("\n🔍 識別 B 和 C 類別...")
    b_category, c_category = identify_bc_categories(cot_eval_results, con_origin_eval_results)
    print(f"   B 類 (CoT ✓, CoN ✗): {len(b_category)} 題")
    print(f"   C 類 (CoT ✗, CoN ✓): {len(c_category)} 題")
    
    # 載入各版本的生成結果（token 資訊）
    print("\n📂 載入各版本的生成結果...")
    versions_data = {}
    
    # CoT
    print("   載入 CoT...")
    versions_data['CoT'] = load_generation_results(args.cot_gen, bc_questions)
    
    # CoN_origin
    print("   載入 CoN_origin...")
    versions_data['CoN_origin'] = load_generation_results(args.con_origin_gen, bc_questions)
    
    # 新 CoN 版本
    if args.con_versions:
        for version_spec in args.con_versions:
            if ':' in version_spec:
                name, gen_file = version_spec.split(':', 1)
                print(f"   載入 {name}...")
                versions_data[name] = load_generation_results(gen_file, bc_questions)
            else:
                print(f"   ⚠️  跳過格式錯誤的版本: {version_spec}")
    
    # 打印統計
    print_token_statistics(versions_data, b_category, c_category, bc_questions)
    
    # 繪製圖表
    print("\n📊 生成圖表...")
    plot_token_comparison(versions_data, b_category, c_category, bc_questions, args.output_dir)
    
    print("\n✅ 完成！")

if __name__ == '__main__':
    main()


