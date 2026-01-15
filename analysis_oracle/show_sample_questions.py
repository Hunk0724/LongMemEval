#!/usr/bin/env python3
"""
對每個問題類型，展示一題 CoT 和 CoN 都答對的題目詳細內容
包括：問題內容、CoT prompt、CoN prompt（每個 session 的壓縮結果）
"""

import json
import sys
import re
from collections import defaultdict

def load_question_types(data_file):
    """從原始數據集載入問題類型、問題內容和正確答案"""
    qtype_map = {}
    questions = {}
    with open(data_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
        for entry in data:
            qid = entry['question_id']
            qtype = entry.get('question_type', 'unknown')
            qtype_map[qid] = qtype
            questions[qid] = {
                'question': entry.get('question', ''),
                'question_type': qtype,
                'answer': entry.get('answer', '')
            }
    return qtype_map, questions

def load_eval_results(eval_file):
    """載入評估結果，返回答對的題目 ID"""
    correct_qids = set()
    with open(eval_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
                qid = entry['question_id']
                is_correct = entry.get('autoeval_label', {}).get('label', False)
                if is_correct:
                    correct_qids.add(qid)
            except json.JSONDecodeError:
                continue
    return correct_qids

def load_generation_log(gen_file):
    """載入生成日誌"""
    results = {}
    with open(gen_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
                qid = entry['question_id']
                # 提取 tokens 信息
                tokens_info = entry.get('tokens', {})
                prompt_tokens = tokens_info.get('prompt_token_count', 0)
                if prompt_tokens == 0:
                    # 嘗試從 usage 中獲取
                    usage = entry.get('usage', {})
                    prompt_tokens = usage.get('prompt_tokens', 0)
                
                results[qid] = {
                    'prompt': entry.get('prompt', ''),
                    'hypothesis': entry.get('hypothesis', ''),
                    'prompt_tokens': prompt_tokens
                }
            except json.JSONDecodeError:
                continue
    return results

def extract_con_sessions(prompt):
    """從 CoN prompt 中提取每個 session 的壓縮結果"""
    sessions = []
    
    # 匹配 Session 模式
    pattern = r'### Session (\d+):\s*\nSession Date: ([^\n]+)\s*\nSession Content:\s*\n\s*(\{.*?\})'
    matches = re.findall(pattern, prompt, re.DOTALL)
    
    for match in matches:
        session_num = match[0]
        session_date = match[1]
        session_content = match[2]
        
        # 解析 JSON
        try:
            content_json = json.loads(session_content)
            session_summary = content_json.get('session_summary', '')
            sessions.append({
                'num': session_num,
                'date': session_date,
                'summary': session_summary,
                'is_empty': session_summary.lower() in ['empty', '']
            })
        except json.JSONDecodeError:
            sessions.append({
                'num': session_num,
                'date': session_date,
                'summary': session_content,
                'is_empty': False
            })
    
    return sessions

def extract_cot_sessions(prompt):
    """從 CoT prompt 中提取每個 session 的原始內容（截取前 500 字符）"""
    sessions = []
    
    # 匹配 Session 模式
    pattern = r'### Session (\d+):\s*\nSession Date: ([^\n]+)\s*\nSession Content:\s*\n(.*?)(?=\n\n###|\nCurrent Date:)'
    matches = re.findall(pattern, prompt, re.DOTALL)
    
    for match in matches:
        session_num = match[0]
        session_date = match[1]
        session_content = match[2].strip()
        
        # 截取前 500 字符作為預覽
        preview = session_content[:500]
        if len(session_content) > 500:
            preview += "..."
        
        sessions.append({
            'num': session_num,
            'date': session_date,
            'content': session_content,
            'preview': preview,
            'length': len(session_content)
        })
    
    return sessions

def format_text(text, max_width=100):
    """格式化文本，添加換行以便閱讀"""
    words = text.split()
    lines = []
    current_line = []
    current_length = 0
    
    for word in words:
        if current_length + len(word) + 1 > max_width:
            lines.append(' '.join(current_line))
            current_line = [word]
            current_length = len(word)
        else:
            current_line.append(word)
            current_length += len(word) + 1
    
    if current_line:
        lines.append(' '.join(current_line))
    
    return '\n'.join(lines)

def main():
    if len(sys.argv) < 4:
        print("用法: python3 show_sample_questions.py <data_file> <cot_eval_file> <con_eval_file> <cot_gen_file> <con_gen_file>")
        sys.exit(1)
    
    data_file = sys.argv[1]
    cot_eval_file = sys.argv[2]
    con_eval_file = sys.argv[3]
    cot_gen_file = sys.argv[4]
    con_gen_file = sys.argv[5]
    
    # 載入數據
    print("載入數據...")
    qtype_map, questions = load_question_types(data_file)
    cot_correct = load_eval_results(cot_eval_file)
    con_correct = load_eval_results(con_eval_file)
    cot_logs = load_generation_log(cot_gen_file)
    con_logs = load_generation_log(con_gen_file)
    
    # 找出每個問題類型中 CoT 和 CoN 都答對的題目
    both_correct_by_type = defaultdict(list)
    for qid in cot_correct & con_correct:
        qtype = qtype_map.get(qid, 'unknown')
        both_correct_by_type[qtype].append(qid)
    
    # 對每個問題類型，選擇第一題進行詳細展示
    output_lines = []
    output_lines.append("# 每個問題類型的樣本題目詳細分析")
    output_lines.append("")
    output_lines.append("（選擇 CoT 和 CoN 都答對的題目）")
    output_lines.append("")
    
    for qtype in sorted(both_correct_by_type.keys()):
        qids = both_correct_by_type[qtype]
        if not qids:
            continue
        
        # 選擇第二題
        sample_qid = qids[1]
        question_info = questions[sample_qid]
        
        output_lines.append("")
        output_lines.append(f"## {qtype}")
        output_lines.append("")
        output_lines.append(f"**問題 ID**: `{sample_qid}`")
        output_lines.append("")
        output_lines.append(f"*（該類型共有 {len(qids)} 題 CoT 和 CoN 都答對）*")
        output_lines.append("")
        
        # 問題內容
        output_lines.append("### 問題內容")
        output_lines.append("")
        output_lines.append(str(question_info['question']))
        output_lines.append("")
        
        # 正確答案
        output_lines.append("### 正確答案 (Answer)")
        output_lines.append("")
        answer = question_info.get('answer', 'N/A')
        if answer:
            # 如果答案是列表或字典，格式化顯示
            if isinstance(answer, (list, dict)):
                output_lines.append("```json")
                output_lines.append(json.dumps(answer, indent=2, ensure_ascii=False))
                output_lines.append("```")
            else:
                output_lines.append(f"**{str(answer)}**")
        else:
            output_lines.append("*（未提供正確答案）*")
        output_lines.append("")
        
        # CoT 的 prompt
        if sample_qid in cot_logs:
            cot_prompt = cot_logs[sample_qid]['prompt']
            cot_sessions = extract_cot_sessions(cot_prompt)
            
            output_lines.append("### CoT Prompt - 原始 Sessions")
            output_lines.append("")
            # 計算總 tokens
            cot_tokens = 0
            if sample_qid in cot_logs:
                cot_tokens = cot_logs[sample_qid].get('prompt_tokens', 0)
            output_lines.append(f"- 總 Sessions 數: {len(cot_sessions)}")
            output_lines.append(f"- CoT Prompt 總 tokens: **{cot_tokens:,}**")
            output_lines.append("")
        
        # CoN 的 prompt
        if sample_qid in con_logs:
            con_prompt = con_logs[sample_qid]['prompt']
            con_sessions = extract_con_sessions(con_prompt)
            
            output_lines.append("### CoN Prompt - 壓縮後的 Sessions")
            output_lines.append("")
            output_lines.append(f"- 總 Sessions 數: {len(con_sessions)}")
            output_lines.append("")
            
            for session in con_sessions:
                output_lines.append(f"#### Session {session['num']}")
                output_lines.append("")
                output_lines.append(f"- **日期**: {session['date']}")
                if session['is_empty']:
                    output_lines.append("- **狀態**: empty（無相關信息）")
                else:
                    output_lines.append("- **壓縮後摘要**:")
                    output_lines.append("")
                    output_lines.append("```")
                    output_lines.append(str(session['summary']))
                    output_lines.append("```")
                output_lines.append("")
            
            # 計算總 tokens
            con_tokens = 0
            if sample_qid in con_logs:
                con_tokens = con_logs[sample_qid].get('prompt_tokens', 0)
            output_lines.append(f"- CoN Prompt 總 tokens: **{con_tokens:,}**")
            output_lines.append("")
            
            # 壓縮比
            if cot_tokens > 0 and con_tokens > 0:
                compression_ratio = (con_tokens / cot_tokens) * 100
                reduction = ((cot_tokens - con_tokens) / cot_tokens) * 100
                output_lines.append(f"- **壓縮比**: {compression_ratio:.1f}% (保留 {compression_ratio:.1f}% 的信息)")
                output_lines.append(f"- **減少**: {reduction:.1f}% (減少 {reduction:.1f}% 的 tokens)")
                output_lines.append("")
        
        # CoT 和 CoN 的回答
        output_lines.append("### 模型回答")
        output_lines.append("")
        
        # 顯示正確答案作為參考
        answer = question_info.get('answer', '')
        if answer:
            output_lines.append(f"**正確答案**: {str(answer)}")
            output_lines.append("")
        
        if sample_qid in cot_logs:
            output_lines.append("#### CoT 回答")
            output_lines.append("")
            cot_hypothesis = cot_logs[sample_qid]['hypothesis']
            # 顯示完整回答
            output_lines.append(cot_hypothesis)
            output_lines.append("")
        
        if sample_qid in con_logs:
            output_lines.append("#### CoN 回答")
            output_lines.append("")
            con_hypothesis = con_logs[sample_qid]['hypothesis']
            # 顯示完整回答
            output_lines.append(con_hypothesis)
            output_lines.append("")
    
    # 輸出到文件
    output_file = 'analysis_oracle/sample_questions_detailed.md'
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write('\n'.join(output_lines))
    
    print(f"\n詳細分析已保存至: {output_file}")
    print(f"\n共分析了 {len(both_correct_by_type)} 個問題類型")
    for qtype, qids in sorted(both_correct_by_type.items()):
        print(f"  {qtype}: {len(qids)} 題都答對")

if __name__ == '__main__':
    main()

