#!/usr/bin/env python3
"""
對每個問題類型，展示 RAG 各類的實際例子
包括：問題內容、CoT 和 CoN 的回答、評估結果
"""

import json
import sys
import re
from collections import defaultdict
from pathlib import Path

def load_categories(categories_dir):
    """載入四類問題"""
    categories = {}
    for cat in ['A_Easy', 'B_InfoLoss', 'C_StructureGain', 'D_Hard']:
        file_path = Path(categories_dir) / f"{cat}_questions.jsonl"
        if not file_path.exists():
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

def load_generation_log(gen_file):
    """載入生成日誌，提取 prompt 和 hypothesis"""
    results = {}
    with open(gen_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
                qid = entry['question_id']
                results[qid] = {
                    'prompt': entry.get('prompt', ''),
                    'hypothesis': entry.get('hypothesis', ''),
                    'prompt_tokens': entry.get('tokens', {}).get('prompt_token_count', 0)
                }
            except json.JSONDecodeError:
                continue
    return results

def extract_con_sessions(prompt):
    """從 CoN prompt 中提取每個 session 的壓縮結果"""
    sessions = []
    
    # 匹配 Session 模式（JSON 格式）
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
                'summary': session_content[:200] + '...' if len(session_content) > 200 else session_content,
                'is_empty': False
            })
    
    return sessions

def format_output(case, cot_gen, con_gen, output_file):
    """格式化輸出到文件"""
    qid = case['question_id']
    qtype = case.get('question_type', 'unknown')
    question = case.get('question', '')
    correct_answer = case.get('correct_answer', '')
    
    cot_correct = case.get('cot_correct', False)
    con_correct = case.get('con_correct', False)
    
    cot_output = case.get('cot_output', '')
    con_output = case.get('con_output', '')
    
    cot_prompt = cot_gen.get(qid, {}).get('prompt', '')
    con_prompt = con_gen.get(qid, {}).get('prompt', '')
    
    cot_tokens = cot_gen.get(qid, {}).get('prompt_tokens', 0)
    con_tokens = con_gen.get(qid, {}).get('prompt_tokens', 0)
    
    # 提取 CoN sessions
    con_sessions = extract_con_sessions(con_prompt) if con_prompt else []
    
    with open(output_file, 'a', encoding='utf-8') as f:
        f.write("="*80 + "\n")
        f.write(f"Question ID: {qid}\n")
        f.write(f"Question Type: {qtype}\n")
        f.write(f"Category: {case.get('category', 'unknown')}\n")
        f.write("="*80 + "\n\n")
        
        f.write(f"Question: {question}\n\n")
        f.write(f"Correct Answer: {correct_answer}\n\n")
        
        f.write("-"*80 + "\n")
        f.write("CoT Results:\n")
        f.write("-"*80 + "\n")
        f.write(f"Correct: {'✅' if cot_correct else '❌'}\n")
        f.write(f"Prompt Tokens: {cot_tokens}\n")
        f.write(f"Output: {cot_output[:500]}...\n\n" if len(cot_output) > 500 else f"Output: {cot_output}\n\n")
        
        f.write("-"*80 + "\n")
        f.write("CoN Results:\n")
        f.write("-"*80 + "\n")
        f.write(f"Correct: {'✅' if con_correct else '❌'}\n")
        f.write(f"Prompt Tokens: {con_tokens}\n")
        f.write(f"Token Reduction: {((cot_tokens - con_tokens) / cot_tokens * 100):.1f}%\n\n")
        
        if con_sessions:
            f.write("CoN Extracted Sessions:\n")
            for sess in con_sessions:
                f.write(f"  Session {sess['num']} ({sess['date']}):\n")
                if sess['is_empty']:
                    f.write("    [EMPTY]\n")
                else:
                    summary = sess['summary']
                    if len(summary) > 300:
                        summary = summary[:300] + "..."
                    f.write(f"    {summary}\n")
            f.write("\n")
        
        f.write(f"CoN Output: {con_output[:500]}...\n\n" if len(con_output) > 500 else f"CoN Output: {con_output}\n\n")
        f.write("\n\n")

def main():
    if len(sys.argv) < 4:
        print("用法: python3 show_rag_sample_questions.py <categories_dir> <cot_gen_file> <con_gen_file> [output_file]")
        print("\n範例:")
        print("  python3 show_rag_sample_questions.py \\")
        print("    analysis_RAG/rag_categories/ \\")
        print("    generation_logs/.../rag_uf_cot.jsonl \\")
        print("    generation_logs/.../rag_uf_con.jsonl \\")
        print("    analysis_RAG/rag_sample_questions.md")
        sys.exit(1)
    
    categories_dir = sys.argv[1]
    cot_gen_file = sys.argv[2]
    con_gen_file = sys.argv[3]
    output_file = sys.argv[4] if len(sys.argv) > 4 else 'analysis_RAG/rag_sample_questions.md'
    
    print("="*80)
    print("展示 RAG 樣本問題")
    print("="*80)
    
    # 載入數據
    print(f"\n載入分類結果 from {categories_dir}...")
    categories = load_categories(categories_dir)
    
    print(f"載入 CoT 生成日誌: {cot_gen_file}")
    cot_gen = load_generation_log(cot_gen_file)
    
    print(f"載入 CoN 生成日誌: {con_gen_file}")
    con_gen = load_generation_log(con_gen_file)
    
    # 按問題類型組織
    type_categories = defaultdict(lambda: defaultdict(list))
    
    for cat_name, cases in categories.items():
        for case in cases:
            qtype = case.get('question_type', 'unknown')
            case['category'] = cat_name
            type_categories[qtype][cat_name].append(case)
    
    # 生成輸出
    print(f"\n生成輸出文件: {output_file}")
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("# RAG+UF+CoT vs RAG+UF+CoN 樣本問題\n\n")
        f.write("本文件展示各類問題的實際例子。\n\n")
    
    # 對每個問題類型，每個類別展示一個例子
    for qtype in sorted(type_categories.keys()):
        with open(output_file, 'a', encoding='utf-8') as f:
            f.write(f"\n## {qtype}\n\n")
        
        for cat_name in ['A_Easy', 'B_InfoLoss', 'C_StructureGain', 'D_Hard']:
            cases = type_categories[qtype][cat_name]
            if not cases:
                continue
            
            # 展示第一個例子
            case = cases[0]
            format_output(case, cot_gen, con_gen, output_file)
            
            # 如果有更多例子，記錄數量
            if len(cases) > 1:
                with open(output_file, 'a', encoding='utf-8') as f:
                    f.write(f"*還有 {len(cases) - 1} 個 {cat_name} 的例子...*\n\n")
    
    print(f"\n✅ 完成！樣本問題已保存到 {output_file}")

if __name__ == '__main__':
    main()


