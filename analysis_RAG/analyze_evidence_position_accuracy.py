#!/usr/bin/env python3
"""
分析 RAG 中 evidence 位置與準確率表現之間的關係

分析三個維度：
1. Retrieval Rank vs Accuracy: 檢索器的品質
2. Date Position vs Accuracy: 位置效應（Lost in the Middle）
3. Interaction Heatmap: Rank 與 Position 的交互作用

可以精確診斷模型到底是因為「檢索不準」還是因為「位置不好」而答錯。
"""

import json
import sys
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
from collections import defaultdict
from datetime import datetime

# 設定中文字體
plt.rcParams['font.sans-serif'] = ['DejaVu Sans', 'Arial Unicode MS', 'SimHei']
plt.rcParams['axes.unicode_minus'] = False

def parse_date(date_str):
    """解析日期字符串為 datetime 對象用於排序"""
    try:
        # 格式: "2023/05/20 (Sat) 02:21"
        date_part = date_str.split(' (')[0]
        return datetime.strptime(date_part, "%Y/%m/%d")
    except:
        return datetime.min

def load_data_file(data_file):
    """載入原始數據文件，獲取答案相關的 session/turn 信息"""
    qid2gold = {}
    with open(data_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
        for entry in data:
            qid = entry['question_id']
            # 獲取答案相關的 session IDs
            answer_session_ids = entry.get('answer_session_ids', [])
            # 如果沒有 answer_session_ids，嘗試從 haystack_session_ids 推斷
            if not answer_session_ids:
                # 對於某些數據集，可能需要其他方式識別 gold chunk
                pass
            qid2gold[qid] = {
                'answer_session_ids': answer_session_ids,
                'question_type': entry.get('question_type', 'unknown')
            }
    return qid2gold

def analyze_position_bias(retrieval_file, eval_file, data_file, top_k=50):
    """
    分析位置偏差
    
    Args:
        retrieval_file: retrieval log 文件（.jsonl 格式）
        eval_file: evaluation log 文件（.eval-results-* 格式）
        data_file: 原始數據文件（用於獲取 gold chunk 信息）
        top_k: Top-K 檢索數量（預設 50）
    """
    
    # 1. 讀取 Evaluation 結果
    print("載入評估結果...")
    qid2correct = {}
    with open(eval_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
                qid = entry['question_id']
                # 支持多種格式
                is_correct = False
                if 'is_correct' in entry:
                    is_correct = entry['is_correct']
                elif 'autoeval_label' in entry:
                    is_correct = entry['autoeval_label'].get('label', False)
                qid2correct[qid] = is_correct
            except (json.JSONDecodeError, KeyError):
                continue
    
    # 2. 載入原始數據，獲取 gold chunk 信息
    print("載入原始數據...")
    qid2gold = load_data_file(data_file)
    
    # 3. 處理 Retrieval Log
    print("處理檢索結果...")
    data = []
    stats = {'total': 0, 'no_eval': 0, 'no_gold': 0, 'no_data': 0, 'success': 0}
    
    with open(retrieval_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            
            qid = entry['question_id']
            stats['total'] += 1
            
            if qid not in qid2correct:
                stats['no_eval'] += 1
                continue
            if qid not in qid2gold:
                stats['no_data'] += 1
                continue
            
            is_correct = qid2correct[qid]
            answer_session_ids = set(qid2gold[qid]['answer_session_ids'])
            
            # 獲取 Top-K 檢索結果
            ranked_items = entry.get('retrieval_results', {}).get('ranked_items', [])[:top_k]
            
            if not ranked_items:
                continue
            
            # 建立 corpus_id 到日期的映射
            corpusid2date = {}
            haystack_dates = entry.get('haystack_dates', [])
            haystack_session_ids = entry.get('haystack_session_ids', [])
            
            for session_date, session_id in zip(haystack_dates, haystack_session_ids):
                corpusid2date[session_id] = session_date
                # 對於 turn 級別，還需要處理 turn ID
                # 格式: session_id + '_' + turn_number
                # 這裡我們先建立 session_id 的映射，turn 的日期與 session 相同
            
            # 找出 "黃金證據" (Gold Chunk)
            # 關鍵：Recall All@50 = 1 意味著所有答案 session 都在 Top-50 中
            # 但檢索是 turn 級別的，一個 session 可能有多個 turn chunks
            # 所以我們應該分析：每個答案 session 的最佳 rank（更合理）
            
            # 建立 session_id 到最佳 rank 的映射
            session_best_rank = {}  # {session_id: (best_rank, best_item)}
            
            for i, item in enumerate(ranked_items):
                corpus_id = item.get('corpus_id', '')
                # 移除 'noans_' 前綴（如果有的話），轉換為 'answer_'
                converted_corpus_id = corpus_id.replace('noans_', 'answer_')
                
                # 提取 session_id
                parts = converted_corpus_id.split('_')
                if len(parts) >= 2:
                    if len(parts) > 2:
                        session_id = '_'.join(parts[1:-1])  # 去掉 'answer_' 和最後的 turn_number
                    else:
                        session_id = parts[1] if len(parts) > 1 else converted_corpus_id
                    
                    # 檢查是否在答案 session 列表中
                    session_id_with_answer = f'answer_{session_id}'
                    answer_session_ids_clean = {sid.replace('answer_', '') if sid.startswith('answer_') else sid 
                                               for sid in answer_session_ids}
                    
                    if (session_id in answer_session_ids or 
                        session_id_with_answer in answer_session_ids or
                        session_id in answer_session_ids_clean):
                        # 記錄每個 session 的最佳 rank
                        rank = i + 1
                        if session_id not in session_best_rank or rank < session_best_rank[session_id][0]:
                            session_best_rank[session_id] = (rank, item)
            
            if not session_best_rank:
                # Top-K 沒抓到任何答案 session，屬於 Retrieval Failure
                stats['no_gold'] += 1
                continue
            
            # 對於多 session 問題，我們分析所有 session 的最佳 chunks
            # 但為了與單 session 問題一致，我們主要分析「所有 session 中排名最高的」
            best_rank = min(rank for rank, _ in session_best_rank.values())
            best_session_id = None
            best_gold_item = None
            for sid, (rank, item) in session_best_rank.items():
                if rank == best_rank:
                    best_session_id = sid
                    best_gold_item = item
                    break
            
            evidence_count = len(answer_session_ids)
            found_session_count = len(session_best_rank)
            
            # --- 變數 A: Retrieval Rank (檢索排名) ---
            # 使用所有 session 中排名最高的（與 Recall All@50 的邏輯一致）
            retrieval_rank = best_rank
            
            # 對於多 session，也記錄最差的 rank 和平均 rank
            worst_session_rank = max(rank for rank, _ in session_best_rank.values())
            avg_session_rank = sum(rank for rank, _ in session_best_rank.values()) / len(session_best_rank)
            
            # --- 變數 B: Date Position (Prompt 中的實際位置) ---
            # 模擬 run_generation.py 的邏輯：將 Top-K 按 Timestamp 排序
            # 優先使用 item 中的 timestamp，如果沒有則從 corpus_id 推斷日期
            items_with_dates = []
            for item in ranked_items:
                corpus_id = item.get('corpus_id', '')
                timestamp = item.get('timestamp', '')
                
                # 優先使用 timestamp（retrieval log 中通常有）
                if timestamp:
                    date_str = timestamp
                else:
                    # 從 corpus_id 推斷日期（備用方案）
                    converted_corpus_id = corpus_id.replace('noans_', 'answer_')
                    parts = converted_corpus_id.split('_')
                    if len(parts) > 2:
                        session_id = '_'.join(parts[1:-1])  # 去掉 'answer_' 和 turn_number
                    else:
                        session_id = parts[1] if len(parts) > 1 else converted_corpus_id
                    date_str = corpusid2date.get(session_id, '')
                
                if date_str:
                    items_with_dates.append((date_str, item))
            
            # 按日期排序（模擬 run_generation.py 第 244 行）
            # 這會改變原始的 rank 順序
            sorted_items = sorted(items_with_dates, key=lambda x: parse_date(x[0]))
            
            # 找出該證據在排序後的位置
            date_sorted_idx = None
            for i, (date_str, item) in enumerate(sorted_items):
                if item['corpus_id'] == best_gold_item['corpus_id']:
                    date_sorted_idx = i
                    break
            
            if date_sorted_idx is None:
                continue
            
            # 正規化位置 (0.0 = Prompt最上面/最早, 1.0 = Prompt最下面/最近)
            if len(sorted_items) > 1:
                date_position_norm = date_sorted_idx / (len(sorted_items) - 1)
            else:
                date_position_norm = 0.0
            
            data.append({
                'question_id': qid,
                'question_type': qid2gold[qid]['question_type'],
                'retrieval_rank': retrieval_rank,  # 排名最高的 evidence
                'worst_retrieval_rank': worst_gold_rank,  # 排名最低的 evidence（多 evidence 時）
                'avg_retrieval_rank': avg_gold_rank,  # 平均 rank（多 evidence 時）
                'date_position': date_position_norm,
                'evidence_count': evidence_count,  # 總 evidence 數量
                'found_evidence_count': len(gold_indices),  # Top-K 中找到的 evidence 數量
                'is_correct': 1 if is_correct else 0
            })
            stats['success'] += 1
    
    # 打印統計信息
    print(f"\n處理統計:")
    print(f"  總問題數: {stats['total']}")
    print(f"  無評估結果: {stats['no_eval']}")
    print(f"  無數據文件: {stats['no_data']}")
    print(f"  無 Gold Chunk (Retrieval Failure): {stats['no_gold']}")
    print(f"  成功分析: {stats['success']}")
    
    df = pd.DataFrame(data)
    return df

def plot_analysis(df, output_dir='analysis_RAG'):
    """生成三張關鍵圖表"""
    
    if len(df) == 0:
        print("⚠️  沒有數據可分析")
        return
    
    # 準備分桶 (Binning)
    # 將日期位置分為 5 等份
    df['date_pos_bin'] = pd.cut(df['date_position'], bins=5, 
                                labels=['Top (Oldest)', '20-40%', 'Middle', '60-80%', 'Bottom (Newest)'])
    
    # 將檢索排名分組
    df['rank_bin'] = pd.cut(df['retrieval_rank'], bins=[0, 1, 5, 10, 20, 50], 
                            labels=['Rank 1', 'Rank 2-5', 'Rank 6-10', 'Rank 11-20', 'Rank 21-50'],
                            include_lowest=True)
    
    # 區分單 evidence vs 多 evidence
    df['evidence_type'] = df['evidence_count'].apply(lambda x: 'Single Evidence' if x == 1 else 'Multi Evidence')
    
    # 設定繪圖風格
    sns.set_style("whitegrid")
    
    # --- 圖表 1: 位置效應 (Date Position vs Accuracy) ---
    plt.figure(figsize=(10, 6))
    pos_acc = df.groupby('date_pos_bin')['is_correct'].mean()
    pos_count = df.groupby('date_pos_bin')['is_correct'].count()
    
    bars = plt.bar(range(len(pos_acc)), pos_acc.values, color='#3498db', alpha=0.8)
    plt.xticks(range(len(pos_acc)), pos_acc.index, rotation=45, ha='right')
    plt.ylabel('Accuracy', fontsize=12)
    plt.xlabel('Position in Prompt (Oldest → Newest)', fontsize=12)
    plt.title('Impact of Evidence Position in Prompt (Sorted by Date)', fontsize=14, fontweight='bold')
    plt.ylim(0, 1.1)
    plt.grid(axis='y', alpha=0.3)
    
    # 添加數量標籤
    for i, (bar, count) in enumerate(zip(bars, pos_count.values)):
        height = bar.get_height()
        plt.text(bar.get_x() + bar.get_width()/2., height + 0.02,
                f'{height:.2f}\n(n={count})',
                ha='center', va='bottom', fontsize=9)
    
    plt.tight_layout()
    output_file1 = f'{output_dir}/evidence_position_vs_accuracy.png'
    plt.savefig(output_file1, dpi=300, bbox_inches='tight')
    print(f"✓ 圖表 1 已保存: {output_file1}")
    plt.close()
    
    print("\n解讀: 如果呈現 U 型 (中間低兩邊高)，代表發生 Lost in the Middle。")
    print("      如果右邊特別高，代表 Recency Bias。")
    
    # --- 圖表 2: 檢索品質效應 (Rank vs Accuracy) ---
    plt.figure(figsize=(10, 6))
    rank_acc = df.groupby('rank_bin')['is_correct'].mean()
    rank_count = df.groupby('rank_bin')['is_correct'].count()
    
    bars = plt.bar(range(len(rank_acc)), rank_acc.values, color='#e74c3c', alpha=0.8)
    plt.xticks(range(len(rank_acc)), rank_acc.index, rotation=45, ha='right')
    plt.ylabel('Accuracy', fontsize=12)
    plt.xlabel('Retrieval Rank', fontsize=12)
    plt.title('Impact of Retrieval Rank', fontsize=14, fontweight='bold')
    plt.ylim(0, 1.1)
    plt.grid(axis='y', alpha=0.3)
    
    # 添加數量標籤
    for i, (bar, count) in enumerate(zip(bars, rank_count.values)):
        height = bar.get_height()
        plt.text(bar.get_x() + bar.get_width()/2., height + 0.02,
                f'{height:.2f}\n(n={count})',
                ha='center', va='bottom', fontsize=9)
    
    plt.tight_layout()
    output_file2 = f'{output_dir}/retrieval_rank_vs_accuracy.png'
    plt.savefig(output_file2, dpi=300, bbox_inches='tight')
    print(f"✓ 圖表 2 已保存: {output_file2}")
    plt.close()
    
    # --- 圖表 3: 交互作用熱力圖 (Heatmap) ---
    # 觀察：當 Rank 很高 (Rank 1) 但位置不好 (Middle) 時，表現如何？
    pivot_table = df.pivot_table(index='rank_bin', columns='date_pos_bin', 
                                 values='is_correct', aggfunc='mean')
    
    plt.figure(figsize=(12, 8))
    sns.heatmap(pivot_table, annot=True, fmt=".2f", cmap="RdYlGn", vmin=0, vmax=1,
                cbar_kws={'label': 'Accuracy'}, linewidths=0.5)
    plt.title('Accuracy Heatmap: Retrieval Rank vs. Date Position', fontsize=14, fontweight='bold')
    plt.ylabel('Retrieval Rank', fontsize=12)
    plt.xlabel('Date Position in Prompt', fontsize=12)
    plt.tight_layout()
    output_file3 = f'{output_dir}/rank_position_interaction_heatmap.png'
    plt.savefig(output_file3, dpi=300, bbox_inches='tight')
    print(f"✓ 圖表 3 已保存: {output_file3}")
    plt.close()
    
    print("\n解讀: 尋找左下角或中下角的格子。")
    print("      如果是紅色 (低分)，代表『明明檢索很準 (Rank 1)，但因為被埋在中間/上面而答錯』。")
    print("      這是你需要 Re-ranking 的鐵證。")
    
    # 打印統計摘要
    print("\n" + "="*80)
    print("統計摘要")
    print("="*80)
    print(f"\n總樣本數: {len(df)}")
    print(f"整體準確率: {df['is_correct'].mean():.2%}")
    
    print(f"\n按位置分組的準確率:")
    for pos, acc in pos_acc.items():
        count = pos_count[pos]
        print(f"  {pos}: {acc:.2%} (n={count})")
    
    print(f"\n按 Rank 分組的準確率:")
    for rank, acc in rank_acc.items():
        count = rank_count[rank]
        print(f"  {rank}: {acc:.2%} (n={count})")

def main():
    if len(sys.argv) < 4:
        print("用法: python3 analyze_evidence_position_accuracy.py <retrieval_file> <eval_file> <data_file> [top_k] [output_dir]")
        print("\n範例:")
        print("  python3 analysis_RAG/analyze_evidence_position_accuracy.py \\")
        print("    retrieval_logs/flat-stella/turn/longmemeval_s_cleaned.json_retrievallog_turn_flat-stella \\")
        print("    generation_logs/.../rag_uf_cot.jsonl.eval-results-gpt-4o-mini \\")
        print("    data/longmemeval_s_cleaned.json \\")
        print("    50 \\")
        print("    analysis_RAG/")
        sys.exit(1)
    
    retrieval_file = sys.argv[1]
    eval_file = sys.argv[2]
    data_file = sys.argv[3]
    top_k = int(sys.argv[4]) if len(sys.argv) > 4 else 50
    output_dir = sys.argv[5] if len(sys.argv) > 5 else 'analysis_RAG'
    
    print("="*80)
    print("Evidence 位置與準確率關係分析")
    print("="*80)
    print(f"\n檢索文件: {retrieval_file}")
    print(f"評估文件: {eval_file}")
    print(f"數據文件: {data_file}")
    print(f"Top-K: {top_k}")
    print(f"輸出目錄: {output_dir}")
    
    # 分析
    df = analyze_position_bias(retrieval_file, eval_file, data_file, top_k)
    
    if len(df) == 0:
        print("\n⚠️  沒有找到有效的數據點")
        print("可能原因:")
        print("  1. Top-K 中沒有包含答案相關的 chunk (Retrieval Failure)")
        print("  2. 數據格式不匹配")
        sys.exit(1)
    
    print(f"\n✅ 成功分析 {len(df)} 個數據點")
    
    # 繪圖
    plot_analysis(df, output_dir)
    
    print("\n" + "="*80)
    print("✅ 分析完成！")

if __name__ == '__main__':
    main()

