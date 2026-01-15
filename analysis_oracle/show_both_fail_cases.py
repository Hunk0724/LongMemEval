#!/usr/bin/env python3
"""
找出 multi-session、single-session-assistant、temporal-reasoning 三種問題類型中
CoT 和 CoN 都失敗的案例，分析為什麼即使給了 evidence 還是答錯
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
                'answer': entry.get('answer', ''),
                'answer_session_ids': entry.get('answer_session_ids', [])
            }
    return qtype_map, questions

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
                
                results[qid] = {
                    'is_correct': is_correct,
                    'llm_output': entry.get('hypothesis', entry.get('llm_output', '')),
                    'eval_reasoning': entry.get('eval_reasoning', entry.get('reasoning', ''))
                }
            except json.JSONDecodeError as e:
                print(f"Warning: Failed to parse line in {eval_file}: {e}", file=sys.stderr)
                continue
    return results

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
                results[qid] = {
                    'prompt': entry.get('prompt', ''),
                    'hypothesis': entry.get('hypothesis', ''),
                    'prompt_tokens': entry.get('tokens', {}).get('prompt_token_count', 
                                 entry.get('usage', {}).get('prompt_tokens', 0))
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

def main():
    if len(sys.argv) < 5:
        print("用法: python3 show_both_fail_cases.py <data_file> <cot_eval_file> <con_eval_file> <cot_gen_file> <con_gen_file> [output_file]")
        print("\n範例:")
        print("  python3 show_both_fail_cases.py \\")
        print("    data/longmemeval_oracle.json \\")
        print("    generation_logs/.../cot/...eval-results-gpt-4o-mini \\")
        print("    generation_logs/.../con/...eval-results-gpt-4o-mini \\")
        print("    generation_logs/.../cot/...jsonl \\")
        print("    generation_logs/.../con/...jsonl \\")
        print("    both_fail_cases_analysis.md")
        sys.exit(1)
    
    data_file = sys.argv[1]
    cot_eval_file = sys.argv[2]
    con_eval_file = sys.argv[3]
    cot_gen_file = sys.argv[4]
    con_gen_file = sys.argv[5]
    output_file = sys.argv[6] if len(sys.argv) > 6 else 'both_fail_cases_analysis.md'
    
    # 目標問題類型
    target_types = ['multi-session', 'single-session-preference', 'temporal-reasoning']
    
    # 載入數據
    print("載入數據...")
    qtype_map, questions = load_question_types(data_file)
    print("載入 CoT 評估結果...")
    cot_results = load_eval_results(cot_eval_file)
    print("載入 CoN 評估結果...")
    con_results = load_eval_results(con_eval_file)
    print("載入 CoT 生成日誌...")
    cot_logs = load_generation_log(cot_gen_file)
    print("載入 CoN 生成日誌...")
    con_logs = load_generation_log(con_gen_file)
    
    # 找出 CoT 和 CoN 都失敗的題目
    both_fail = []
    for qid in cot_results:
        if qid not in con_results:
            continue
        
        cot_correct = cot_results[qid]['is_correct']
        con_correct = con_results[qid]['is_correct']
        qtype = qtype_map.get(qid, 'unknown')
        
        # 只保留目標類型且兩者都失敗的
        if not cot_correct and not con_correct and qtype in target_types:
            both_fail.append(qid)
    
    print(f"\n找到 {len(both_fail)} 題 CoT 和 CoN 都失敗的案例")
    
    # 計算每個問題類型的總題數（在評估結果中出現的）
    total_by_type = defaultdict(int)
    for qid in cot_results:
        if qid in con_results and qid in qtype_map:
            qtype = qtype_map[qid]
            if qtype in target_types:
                total_by_type[qtype] += 1
    
    # 按問題類型分組
    by_type = defaultdict(list)
    for qid in both_fail:
        qtype = qtype_map.get(qid, 'unknown')
        by_type[qtype].append(qid)
    
    # 生成報告
    output_lines = []
    output_lines.append("# CoT 和 CoN 都失敗的案例分析")
    output_lines.append("")
    output_lines.append("## 目標問題類型統計")
    output_lines.append("")
    output_lines.append("| 問題類型 | 都失敗題數 | 該類型總題數 | 失敗比例 |")
    output_lines.append("|---------|-----------|-------------|---------|")
    
    total_fail = 0
    total_all = 0
    
    for qtype in target_types:
        fail_count = len(by_type.get(qtype, []))
        total_count = total_by_type.get(qtype, 0)
        total_fail += fail_count
        total_all += total_count
        
        if total_count > 0:
            percentage = (fail_count / total_count) * 100
            output_lines.append(f"| **{qtype}** | {fail_count} | {total_count} | {percentage:.1f}% |")
        else:
            output_lines.append(f"| **{qtype}** | {fail_count} | 0 | N/A |")
    
    output_lines.append("")
    if total_all > 0:
        overall_percentage = (total_fail / total_all) * 100
        output_lines.append(f"**總計**: {total_fail} / {total_all} 題 ({overall_percentage:.1f}%)")
    else:
        output_lines.append(f"**總計**: {total_fail} 題")
    output_lines.append("")
    output_lines.append("---")
    output_lines.append("")
    
    # 對每個問題類型，展示所有案例
    for qtype in target_types:
        qids = by_type.get(qtype, [])
        if not qids:
            output_lines.append(f"## {qtype}")
            output_lines.append("")
            output_lines.append("*（無案例）*")
            output_lines.append("")
            continue
        
        output_lines.append(f"## {qtype} ({len(qids)} 題)")
        output_lines.append("")
        
        for idx, qid in enumerate(qids, 1):
            question_info = questions[qid]
            cot_result = cot_results[qid]
            con_result = con_results[qid]
            
            output_lines.append(f"### 案例 {idx}: {qid}")
            output_lines.append("")
            
            # 問題內容
            output_lines.append("#### 問題內容")
            output_lines.append("")
            output_lines.append(f"{question_info['question']}")
            output_lines.append("")
            
            # 正確答案
            output_lines.append("#### 正確答案")
            output_lines.append("")
            answer = question_info.get('answer', 'N/A')
            if isinstance(answer, (list, dict)):
                output_lines.append("```json")
                output_lines.append(json.dumps(answer, indent=2, ensure_ascii=False))
                output_lines.append("```")
            else:
                output_lines.append(f"**{str(answer)}**")
            output_lines.append("")
            
            # 證據 session IDs
            answer_sessions = question_info.get('answer_session_ids', [])
            if answer_sessions:
                output_lines.append("#### 證據 Session IDs")
                output_lines.append("")
                output_lines.append(f"{', '.join(answer_sessions)}")
                output_lines.append("")
            
            # CoT 結果
            output_lines.append("#### CoT 結果")
            output_lines.append("")
            output_lines.append("**狀態**: ❌ 錯誤")
            output_lines.append("")
            output_lines.append("**模型輸出**:")
            output_lines.append("```")
            cot_output = cot_result.get('llm_output', '')
            if len(cot_output) > 1000:
                output_lines.append(cot_output[:1000] + "\n...（已截斷）")
            else:
                output_lines.append(cot_output)
            output_lines.append("```")
            output_lines.append("")
            
            if cot_result.get('eval_reasoning'):
                output_lines.append("**評估理由**:")
                output_lines.append("")
                output_lines.append(cot_result['eval_reasoning'])
                output_lines.append("")
            
            # CoT Prompt 信息
            if qid in cot_logs:
                cot_prompt = cot_logs[qid]['prompt']
                cot_sessions = extract_cot_sessions(cot_prompt)
                cot_tokens = cot_logs[qid].get('prompt_tokens', 0)
                
                output_lines.append("**CoT Prompt 信息**:")
                output_lines.append("")
                output_lines.append(f"- Sessions 數: {len(cot_sessions)}")
                output_lines.append(f"- Prompt Tokens: {cot_tokens:,} (包含 system prompt + 完整文本)")
                output_lines.append("")
            
            # CoN 結果
            output_lines.append("#### CoN 結果")
            output_lines.append("")
            output_lines.append("**狀態**: ❌ 錯誤")
            output_lines.append("")
            output_lines.append("**模型輸出**:")
            output_lines.append("```")
            con_output = con_result.get('llm_output', '')
            if len(con_output) > 1000:
                output_lines.append(con_output[:1000] + "\n...（已截斷）")
            else:
                output_lines.append(con_output)
            output_lines.append("```")
            output_lines.append("")
            
            if con_result.get('eval_reasoning'):
                output_lines.append("**評估理由**:")
                output_lines.append("")
                output_lines.append(con_result['eval_reasoning'])
                output_lines.append("")
            
            # CoN Prompt 信息
            if qid in con_logs:
                con_prompt = con_logs[qid]['prompt']
                con_sessions = extract_con_sessions(con_prompt)
                con_tokens = con_logs[qid].get('prompt_tokens', 0)
                
                output_lines.append("**CoN Prompt 信息**:")
                output_lines.append("")
                output_lines.append(f"- Sessions 數: {len(con_sessions)}")
                output_lines.append(f"- Prompt Tokens: {con_tokens:,}")
                output_lines.append("")
                
                # 顯示所有 session 的壓縮結果
                if con_sessions:
                    output_lines.append("**CoN 壓縮後的 Sessions**:")
                    output_lines.append("")
                    for sess in con_sessions:
                        if sess['is_empty']:
                            output_lines.append(f"**Session {sess['num']}** ({sess['date']}): *empty*")
                        else:
                            output_lines.append(f"**Session {sess['num']}** ({sess['date']}):")
                            output_lines.append("")
                            output_lines.append(f"{sess['summary']}")
                        output_lines.append("")
            
            # 初步分析
            output_lines.append("#### 初步分析")
            output_lines.append("")
            output_lines.append("**可能的失敗原因**:")
            output_lines.append("")
            output_lines.append("- [ ] 證據不足或證據模糊")
            output_lines.append("- [ ] 需要複雜的多跳推理")
            output_lines.append("- [ ] 時間順序推理困難")
            output_lines.append("- [ ] 模型理解錯誤")
            output_lines.append("- [ ] 其他原因（請標註）")
            output_lines.append("")
            
            output_lines.append("---")
            output_lines.append("")
    
    # 寫入文件
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write('\n'.join(output_lines))
    
    print(f"\n✅ 分析報告已保存: {output_file}")
    print(f"\n統計:")
    for qtype in target_types:
        fail_count = len(by_type.get(qtype, []))
        total_count = total_by_type.get(qtype, 0)
        if total_count > 0:
            percentage = (fail_count / total_count) * 100
            print(f"  {qtype}: {fail_count} / {total_count} 題 ({percentage:.1f}%)")
        else:
            print(f"  {qtype}: {fail_count} 題 (總題數: 0)")

if __name__ == '__main__':
    main()

