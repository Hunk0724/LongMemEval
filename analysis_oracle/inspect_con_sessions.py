#!/usr/bin/env python3
"""
檢查單個 session 的 CoN 壓縮情況
"""

import json
import sys
import re

def count_tokens_rough(text):
    """粗略估計 token 數（實際可能略有差異）"""
    # 簡單估計：英文單詞 + 標點符號
    return len(text.split())

def analyze_con_prompt(prompt):
    """分析 CoN 生成的 prompt，提取每個 session_summary"""
    sessions = []
    
    # 提取所有 session_summary
    pattern = r'### Session \d+:.*?Session Content:\s*\n\s*\{"session_summary":\s*"(.*?)"\}'
    matches = re.findall(pattern, prompt, re.DOTALL)
    
    for i, summary in enumerate(matches, 1):
        # 移除轉義字符
        summary_clean = summary.replace('\\"', '"').replace('\\n', '\n')
        tokens = count_tokens_rough(summary_clean)
        sessions.append({
            'session_num': i,
            'summary': summary_clean[:200] + '...' if len(summary_clean) > 200 else summary_clean,
            'tokens': tokens,
            'chars': len(summary_clean)
        })
    
    return sessions

def analyze_cot_prompt(prompt):
    """分析 CoT 的 prompt，提取每個 session 的原始長度"""
    sessions = []
    
    # 提取所有 session content
    pattern = r'### Session \d+:.*?Session Content:\s*\n(.*?)(?=\n\n###|\nCurrent Date:)'
    matches = re.findall(pattern, prompt, re.DOTALL)
    
    for i, content in enumerate(matches, 1):
        tokens = count_tokens_rough(content)
        sessions.append({
            'session_num': i,
            'tokens': tokens,
            'chars': len(content),
            'preview': content[:200].replace('\n', ' ')
        })
    
    return sessions

def main():
    if len(sys.argv) < 3:
        print("用法: python3 inspect_con_sessions.py <cot_gen_file> <con_gen_file> [num_samples]")
        sys.exit(1)
    
    cot_file = sys.argv[1]
    con_file = sys.argv[2]
    num_samples = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    
    # 載入 CoT 結果
    print(f"📂 載入 CoT 結果: {cot_file}")
    cot_data = {}
    with open(cot_file, 'r', encoding='utf-8') as f:
        for line in f:
            entry = json.loads(line)
            cot_data[entry['question_id']] = entry
    
    # 載入 CoN 結果
    print(f"📂 載入 CoN 結果: {con_file}")
    con_data = {}
    with open(con_file, 'r', encoding='utf-8') as f:
        for line in f:
            entry = json.loads(line)
            con_data[entry['question_id']] = entry
    
    # 找到共同的問題
    common_qids = set(cot_data.keys()) & set(con_data.keys())
    sample_qids = list(common_qids)[:num_samples]
    
    print(f"\n🔍 隨機抽樣 {len(sample_qids)} 個問題進行分析\n")
    print("=" * 100)
    
    for idx, qid in enumerate(sample_qids, 1):
        print(f"\n📋 問題 {idx}: {qid}")
        print("-" * 100)
        
        cot_entry = cot_data[qid]
        con_entry = con_data[qid]
        
        # 分析 CoT
        print(f"\n🔵 CoT (原始 sessions):")
        cot_sessions = analyze_cot_prompt(cot_entry['prompt'])
        cot_total = sum(s['tokens'] for s in cot_sessions)
        
        for session in cot_sessions:
            print(f"   Session {session['session_num']}: {session['tokens']:4d} tokens, {session['chars']:5d} chars")
        print(f"   {'總計':>10s}: {cot_total:4d} tokens")
        print(f"   實際 prompt_tokens: {cot_entry.get('tokens', {}).get('prompt_token_count', 'N/A')}")
        
        # 分析 CoN
        print(f"\n🟢 CoN (壓縮後 session_summaries):")
        con_sessions = analyze_con_prompt(con_entry['prompt'])
        con_total = sum(s['tokens'] for s in con_sessions)
        
        for session in con_sessions:
            print(f"   Session {session['session_num']}: {session['tokens']:4d} tokens, {session['chars']:5d} chars")
            print(f"      Preview: {session['summary'][:100]}...")
        print(f"   {'總計':>10s}: {con_total:4d} tokens (估計)")
        print(f"   實際 prompt_tokens: {con_entry.get('tokens', {}).get('prompt_token_count', 'N/A')}")
        
        # 計算壓縮比
        if cot_sessions and con_sessions:
            avg_cot = cot_total / len(cot_sessions)
            avg_con = con_total / len(con_sessions)
            compression_ratio = (avg_con / avg_cot * 100) if avg_cot > 0 else 0
            
            print(f"\n📊 壓縮分析:")
            print(f"   Sessions 數量: {len(cot_sessions)}")
            print(f"   每個 session 平均 (CoT): {avg_cot:.0f} tokens")
            print(f"   每個 session 平均 (CoN): {avg_con:.0f} tokens")
            print(f"   單 session 壓縮比: {compression_ratio:.1f}%")
            print(f"   總體壓縮比: {(con_total/cot_total*100):.1f}%")
        
        print("\n" + "=" * 100)
    
    # 統計所有問題的壓縮情況
    print(f"\n\n📊 整體統計 (所有 {len(common_qids)} 個問題)")
    print("=" * 100)
    
    all_session_counts = []
    all_cot_tokens = []
    all_con_tokens = []
    all_compression_ratios = []
    
    for qid in common_qids:
        cot_sessions = analyze_cot_prompt(cot_data[qid]['prompt'])
        con_sessions = analyze_con_prompt(con_data[qid]['prompt'])
        
        if cot_sessions and con_sessions:
            cot_total = sum(s['tokens'] for s in cot_sessions)
            con_total = sum(s['tokens'] for s in con_sessions)
            
            all_session_counts.append(len(cot_sessions))
            all_cot_tokens.append(cot_total)
            all_con_tokens.append(con_total)
            
            if cot_total > 0:
                all_compression_ratios.append(con_total / cot_total * 100)
    
    import numpy as np
    
    print(f"\nSessions 數量:")
    print(f"   平均: {np.mean(all_session_counts):.1f}")
    print(f"   中位數: {np.median(all_session_counts):.0f}")
    print(f"   範圍: [{min(all_session_counts)}, {max(all_session_counts)}]")
    
    print(f"\nCoT 總 tokens:")
    print(f"   平均: {np.mean(all_cot_tokens):.0f}")
    print(f"   中位數: {np.median(all_cot_tokens):.0f}")
    print(f"   範圍: [{min(all_cot_tokens)}, {max(all_cot_tokens)}]")
    
    print(f"\nCoN 總 tokens:")
    print(f"   平均: {np.mean(all_con_tokens):.0f}")
    print(f"   中位數: {np.median(all_con_tokens):.0f}")
    print(f"   範圍: [{min(all_con_tokens)}, {max(all_con_tokens)}]")
    
    print(f"\n壓縮比:")
    print(f"   平均: {np.mean(all_compression_ratios):.1f}%")
    print(f"   中位數: {np.median(all_compression_ratios):.1f}%")
    print(f"   範圍: [{min(all_compression_ratios):.1f}%, {max(all_compression_ratios):.1f}%]")
    
    print("\n" + "=" * 100)

if __name__ == '__main__':
    main()


