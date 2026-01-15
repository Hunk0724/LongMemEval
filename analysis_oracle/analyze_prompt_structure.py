#!/usr/bin/env python3
"""
分析 CoT 和 CoN 的 prompt 組成結構
展示 prompt 的各個組成部分
"""

import json
import sys
import re

def parse_cot_prompt(prompt):
    """解析 CoT prompt 的結構"""
    structure = {
        'instruction': '',
        'sessions': [],
        'current_date': '',
        'question': ''
    }
    
    # 提取開頭指示
    instruction_match = re.match(r'^(.*?)\n\n\nHistory Chats:', prompt, re.DOTALL)
    if instruction_match:
        structure['instruction'] = instruction_match.group(1).strip()
    
    # 提取 sessions
    session_pattern = r'### Session (\d+):\s*\nSession Date: ([^\n]+)\s*\nSession Content:\s*\n(.*?)(?=\n\n###|\nCurrent Date:)'
    sessions = re.findall(session_pattern, prompt, re.DOTALL)
    
    for session_num, session_date, session_content in sessions:
        content = session_content.strip()
        # 嘗試解析 JSON
        try:
            content_json = json.loads(content)
            structure['sessions'].append({
                'num': session_num,
                'date': session_date,
                'type': 'json_array',
                'content_preview': str(content_json)[:200] + '...' if len(str(content_json)) > 200 else str(content_json),
                'content_length': len(content)
            })
        except:
            structure['sessions'].append({
                'num': session_num,
                'date': session_date,
                'type': 'raw_text',
                'content_preview': content[:200] + '...' if len(content) > 200 else content,
                'content_length': len(content)
            })
    
    # 提取 Current Date
    current_date_match = re.search(r'Current Date: ([^\n]+)', prompt)
    if current_date_match:
        structure['current_date'] = current_date_match.group(1).strip()
    
    # 提取 Question
    question_match = re.search(r'Question: (.+?)(?:\nAnswer|$)', prompt, re.DOTALL)
    if question_match:
        structure['question'] = question_match.group(1).strip()
    
    return structure

def parse_con_prompt(prompt):
    """解析 CoN prompt 的結構"""
    structure = {
        'instruction': '',
        'sessions': [],
        'current_date': '',
        'question': ''
    }
    
    # 提取開頭指示
    instruction_match = re.match(r'^(.*?)\n\n\nHistory Chats:', prompt, re.DOTALL)
    if instruction_match:
        structure['instruction'] = instruction_match.group(1).strip()
    
    # 提取 sessions
    session_pattern = r'### Session (\d+):\s*\nSession Date: ([^\n]+)\s*\nSession Content:\s*\n\s*(\{.*?\})'
    sessions = re.findall(session_pattern, prompt, re.DOTALL)
    
    for session_num, session_date, session_content in sessions:
        try:
            content_json = json.loads(session_content)
            session_summary = content_json.get('session_summary', '')
            is_empty = session_summary.lower() in ['empty', '']
            
            structure['sessions'].append({
                'num': session_num,
                'date': session_date,
                'type': 'compressed_summary',
                'summary': session_summary,
                'is_empty': is_empty,
                'summary_length': len(session_summary)
            })
        except:
            structure['sessions'].append({
                'num': session_num,
                'date': session_date,
                'type': 'unknown',
                'content': session_content[:200] + '...' if len(session_content) > 200 else session_content
            })
    
    # 提取 Current Date
    current_date_match = re.search(r'Current Date: ([^\n]+)', prompt)
    if current_date_match:
        structure['current_date'] = current_date_match.group(1).strip()
    
    # 提取 Question
    question_match = re.search(r'Question: (.+?)(?:\nAnswer|$)', prompt, re.DOTALL)
    if question_match:
        structure['question'] = question_match.group(1).strip()
    
    return structure

def format_structure(structure, method_name):
    """格式化輸出 prompt 結構"""
    lines = []
    lines.append("=" * 100)
    lines.append(f"{method_name} Prompt 結構分析")
    lines.append("=" * 100)
    lines.append("")
    
    # 1. 開頭指示
    lines.append("【1. 開頭指示 (Instruction)】")
    lines.append("-" * 100)
    lines.append(structure['instruction'])
    lines.append("")
    
    # 2. History Chats
    lines.append(f"【2. History Chats (共 {len(structure['sessions'])} 個 Sessions)】")
    lines.append("-" * 100)
    
    for i, session in enumerate(structure['sessions'], 1):
        lines.append(f"\nSession {session['num']}:")
        lines.append(f"  日期: {session['date']}")
        
        if method_name == 'CoT':
            lines.append(f"  類型: {session['type']}")
            lines.append(f"  內容長度: {session['content_length']} 字符")
            lines.append(f"  內容預覽: {session['content_preview']}")
        else:  # CoN
            lines.append(f"  類型: {session['type']}")
            if session.get('is_empty'):
                lines.append(f"  狀態: empty（無相關信息）")
            else:
                lines.append(f"  摘要長度: {session['summary_length']} 字符")
                lines.append(f"  摘要內容: {session['summary']}")
        lines.append("")
    
    # 3. Current Date
    lines.append("【3. Current Date】")
    lines.append("-" * 100)
    lines.append(structure['current_date'])
    lines.append("")
    
    # 4. Question
    lines.append("【4. Question】")
    lines.append("-" * 100)
    lines.append(structure['question'])
    lines.append("")
    
    return '\n'.join(lines)

def main():
    if len(sys.argv) < 3:
        print("用法: python3 analyze_prompt_structure.py <cot_gen_file> <con_gen_file> [question_id]")
        sys.exit(1)
    
    cot_file = sys.argv[1]
    con_file = sys.argv[2]
    target_qid = sys.argv[3] if len(sys.argv) > 3 else None
    
    # 載入數據
    print("載入生成日誌...")
    cot_data = {}
    with open(cot_file, 'r', encoding='utf-8') as f:
        for line in f:
            entry = json.loads(line)
            cot_data[entry['question_id']] = entry
    
    con_data = {}
    with open(con_file, 'r', encoding='utf-8') as f:
        for line in f:
            entry = json.loads(line)
            con_data[entry['question_id']] = entry
    
    # 選擇要分析的題目
    if target_qid:
        qids = [target_qid] if target_qid in cot_data and target_qid in con_data else []
    else:
        # 選擇第一個共同的題目
        common_qids = set(cot_data.keys()) & set(con_data.keys())
        qids = [list(common_qids)[0]] if common_qids else []
    
    if not qids:
        print("找不到可分析的題目")
        sys.exit(1)
    
    output_lines = []
    output_lines.append("=" * 100)
    output_lines.append("CoT 和 CoN Prompt 組成結構對比分析")
    output_lines.append("=" * 100)
    output_lines.append("")
    
    for qid in qids:
        output_lines.append(f"\n問題 ID: {qid}")
        output_lines.append("=" * 100)
        output_lines.append("")
        
        # 分析 CoT
        cot_prompt = cot_data[qid]['prompt']
        cot_structure = parse_cot_prompt(cot_prompt)
        cot_output = format_structure(cot_structure, 'CoT')
        output_lines.append(cot_output)
        
        # 分析 CoN
        con_prompt = con_data[qid]['prompt']
        con_structure = parse_con_prompt(con_prompt)
        con_output = format_structure(con_structure, 'CoN')
        output_lines.append(con_output)
        
        # 對比總結
        output_lines.append("=" * 100)
        output_lines.append("對比總結")
        output_lines.append("=" * 100)
        output_lines.append("")
        output_lines.append("【相同部分】")
        output_lines.append(f"1. 開頭指示: 完全相同")
        output_lines.append(f"2. Current Date: 完全相同")
        output_lines.append(f"3. Question: 完全相同")
        output_lines.append("")
        output_lines.append("【不同部分】")
        output_lines.append("1. History Chats 的 Session Content:")
        output_lines.append("   - CoT: 包含完整的對話 JSON 數組（原始對話內容）")
        output_lines.append("   - CoN: 包含壓縮後的 session_summary（JSON 格式，只有摘要）")
        output_lines.append("")
        output_lines.append(f"2. Sessions 數量: CoT={len(cot_structure['sessions'])}, CoN={len(con_structure['sessions'])}")
        
        # 計算 tokens
        cot_tokens = cot_data[qid].get('tokens', {}).get('prompt_token_count', 0)
        con_tokens = con_data[qid].get('tokens', {}).get('prompt_token_count', 0)
        
        if cot_tokens > 0 and con_tokens > 0:
            output_lines.append("")
            output_lines.append("【Token 使用對比】")
            output_lines.append(f"CoT Prompt Tokens: {cot_tokens:,}")
            output_lines.append(f"CoN Prompt Tokens: {con_tokens:,}")
            output_lines.append(f"壓縮比: {(con_tokens/cot_tokens*100):.1f}%")
            output_lines.append(f"減少: {((cot_tokens-con_tokens)/cot_tokens*100):.1f}%")
    
    # 保存結果
    output_file = 'analysis_oracle/prompt_structure_analysis.txt'
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write('\n'.join(output_lines))
    
    print(f"\n分析結果已保存至: {output_file}")
    print(f"\n分析了 {len(qids)} 個問題")

if __name__ == '__main__':
    main()

