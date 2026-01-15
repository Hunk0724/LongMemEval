#!/usr/bin/env python3
"""
生成 RAG Turn vs Session 案例分析報告
只包含兩者都檢索到 evidence 的案例（Recall Any@50 > 0 或 Recall All@50 > 0）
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

def load_retrieval_log(retrieval_file, granularity):
    """載入檢索日誌，檢查是否檢索到 evidence
    
    Args:
        retrieval_file: 檢索日誌文件路徑
        granularity: 'turn' 或 'session'，用於確定檢查哪個 metrics
    """
    results = {}
    with open(retrieval_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
                qid = entry['question_id']
                
                # metrics 在 retrieval_results.metrics 中
                retrieval_results = entry.get('retrieval_results', {})
                metrics = retrieval_results.get('metrics', {})
                
                # 根據粒度選擇對應的 metrics
                if granularity == 'turn':
                    granularity_metrics = metrics.get('turn', {})
                elif granularity == 'session':
                    granularity_metrics = metrics.get('session', {})
                else:
                    granularity_metrics = {}
                
                # 從對應粒度的 metrics 中獲取 recall_any@50 和 recall_all@50
                recall_any_50 = granularity_metrics.get('recall_any@50', 0.0)
                recall_all_50 = granularity_metrics.get('recall_all@50', 0.0)
                
                # 判斷是否有檢索到 evidence：recall_all@50 必須為 1.0（所有相關文檔都在 Top-50 中）
                has_evidence = recall_all_50 == 1.0
                
                results[qid] = {
                    'recall_any_50': recall_any_50,
                    'recall_all_50': recall_all_50,
                    'has_evidence': has_evidence
                }
            except json.JSONDecodeError:
                continue
    return results

def extract_con_sessions(prompt):
    """從 CoN prompt 中提取每個 session 的壓縮結果"""
    sessions = []
    pattern = r'### Session (\d+):\s*\nSession Date: ([^\n]+)\s*\nSession Content:\s*\n\s*(\{.*?\})'
    matches = re.findall(pattern, prompt, re.DOTALL)
    
    for match in matches:
        session_num = match[0]
        session_date = match[1]
        session_content = match[2]
        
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

def generate_report(output_lines, title, description, cases_by_qtype, total_by_type, total_all, is_info_loss=True):
    """生成報告內容"""
    output_lines.append(f"# {title}")
    output_lines.append("")
    output_lines.append(description)
    output_lines.append("")
    output_lines.append("**重要前提**：本報告只包含 Turn 和 Session 兩種配置**都檢索到 evidence** 的案例（Recall All@50 = 1.0，即所有相關文檔都在 Top-50 中），以排除檢索失敗造成的錯誤。")
    output_lines.append("")
    output_lines.append("## 統計摘要")
    output_lines.append("")
    
    if is_info_loss:
        output_lines.append("| 問題類型 | Turn✓Session✗題數 | 該類型總題數（兩者都檢索到 evidence） | 失敗比例 |")
    else:
        output_lines.append("| 問題類型 | Turn✗Session✓題數 | 該類型總題數（兩者都檢索到 evidence） | 成功比例 |")
    output_lines.append("|---------|-----------------|--------------------------------|---------|")
    
    total_cases = 0
    for qtype in sorted(cases_by_qtype.keys()):
        qids = cases_by_qtype[qtype]
        total = total_by_type.get(qtype, len(qids))
        percentage = (len(qids) / total * 100) if total > 0 else 0
        output_lines.append(f"| **{qtype}** | {len(qids)} | {total} | {percentage:.1f}% |")
        total_cases += len(qids)
    
    percentage = (total_cases / total_all * 100) if total_all > 0 else 0
    output_lines.append("")
    output_lines.append(f"**總計**: {total_cases} / {total_all} 題 ({percentage:.1f}%)")
    output_lines.append("")
    output_lines.append("---")
    output_lines.append("")
    output_lines.append("## 分析說明")
    output_lines.append("")
    
    if is_info_loss:
        output_lines.append("**Info Loss (Turn✓ Session✗)**：Turn 粒度答對但 Session 粒度答錯")
        output_lines.append("")
        output_lines.append("**可能原因**：")
        output_lines.append("- Session 粒度檢索時丟失了關鍵的 turn-level 細節")
        output_lines.append("- Session 粒度在生成時無法利用細粒度的上下文")
        output_lines.append("- 檢索粒度不匹配：問題需要 turn-level 的特定信息，但 Session 粒度無法精確定位")
    else:
        output_lines.append("**Structure Gain (Turn✗ Session✓)**：Turn 粒度答錯但 Session 粒度答對")
        output_lines.append("")
        output_lines.append("**可能原因**：")
        output_lines.append("- Session 粒度提供了更好的結構化上下文，有助於理解整體語境")
        output_lines.append("- Session 粒度避免了 turn-level 的噪音，提供了更清晰的整體視圖")
        output_lines.append("- 語義完整性：Session 粒度保持了對話的語義完整性，有助於正確理解")
    
    output_lines.append("")
    output_lines.append("---")
    output_lines.append("")
    
    return total_cases

def generate_case_details(output_lines, qtype, qids, questions, turn_results, session_results, 
                          turn_logs, session_logs, turn_retrieval, session_retrieval, 
                          extract_con_sessions, is_info_loss=True):
    """生成詳細案例"""
    output_lines.append(f"## {qtype} ({len(qids)} 題)")
    output_lines.append("")
    
    for idx, qid in enumerate(qids, 1):
        question_info = questions[qid]
        turn_result = turn_results[qid]
        session_result = session_results[qid]
        
        output_lines.append(f"### 案例 {idx}: {qid}")
        output_lines.append("")
        
        # 問題內容
        output_lines.append("#### 問題內容")
        output_lines.append("")
        output_lines.append(question_info['question'])
        output_lines.append("")
        
        # 正確答案
        output_lines.append("#### 正確答案")
        output_lines.append("")
        answer = question_info.get('answer', '')
        if isinstance(answer, (list, dict)):
            output_lines.append("```json")
            output_lines.append(json.dumps(answer, indent=2, ensure_ascii=False))
            output_lines.append("```")
        else:
            output_lines.append(f"**{str(answer)}**")
        output_lines.append("")
        
        # 證據 Session IDs
        answer_session_ids = question_info.get('answer_session_ids', [])
        if answer_session_ids:
            output_lines.append("#### 證據 Session IDs")
            output_lines.append("")
            output_lines.append(", ".join(answer_session_ids))
            output_lines.append("")
        
        # 檢索信息
        turn_ret_info = turn_retrieval.get(qid, {})
        session_ret_info = session_retrieval.get(qid, {})
        output_lines.append("#### 檢索信息")
        output_lines.append("")
        turn_recall_any = turn_ret_info.get('recall_any_50', 0.0)
        turn_recall_all = turn_ret_info.get('recall_all_50', 0.0)
        turn_has_ev = turn_ret_info.get('has_evidence', False)
        output_lines.append(f"- **Turn 檢索**: Recall Any@50 = {turn_recall_any:.2f}, Recall All@50 = {turn_recall_all:.2f} {'✅ 有檢索到 evidence' if turn_has_ev else '❌ 未檢索到 evidence'}")
        
        session_recall_any = session_ret_info.get('recall_any_50', 0.0)
        session_recall_all = session_ret_info.get('recall_all_50', 0.0)
        session_has_ev = session_ret_info.get('has_evidence', False)
        output_lines.append(f"- **Session 檢索**: Recall Any@50 = {session_recall_any:.2f}, Recall All@50 = {session_recall_all:.2f} {'✅ 有檢索到 evidence' if session_has_ev else '❌ 未檢索到 evidence'}")
        output_lines.append("")
        
        # Turn 結果
        output_lines.append("#### RAG+UF+CoN Turn 結果")
        output_lines.append("")
        if is_info_loss:
            output_lines.append("**狀態**: ✅ 正確")
        else:
            output_lines.append("**狀態**: ❌ 錯誤")
        output_lines.append("")
        output_lines.append("**模型輸出**:")
        output_lines.append("```")
        turn_output = turn_result.get('llm_output', '')
        output_lines.append(turn_output)  # 完整輸出，不截斷
        output_lines.append("```")
        output_lines.append("")
        
        # Turn Prompt 信息
        if qid in turn_logs:
            turn_sessions = extract_con_sessions(turn_logs[qid]['prompt'])
            turn_tokens = turn_logs[qid].get('prompt_tokens', 0)
            output_lines.append("**Turn Prompt 信息**:")
            output_lines.append("")
            output_lines.append(f"- Sessions 數: {len(turn_sessions)}")
            output_lines.append(f"- Prompt Tokens: {turn_tokens:,}")
            output_lines.append("")
        
        # Session 結果
        output_lines.append("#### RAG+UF+CoN Session 結果")
        output_lines.append("")
        if is_info_loss:
            output_lines.append("**狀態**: ❌ 錯誤")
        else:
            output_lines.append("**狀態**: ✅ 正確")
        output_lines.append("")
        output_lines.append("**模型輸出**:")
        output_lines.append("```")
        session_output = session_result.get('llm_output', '')
        output_lines.append(session_output)  # 完整輸出，不截斷
        output_lines.append("```")
        output_lines.append("")
        
        # Session Prompt 信息
        if qid in session_logs:
            session_sessions = extract_con_sessions(session_logs[qid]['prompt'])
            session_tokens = session_logs[qid].get('prompt_tokens', 0)
            output_lines.append("**Session Prompt 信息**:")
            output_lines.append("")
            output_lines.append(f"- Sessions 數: {len(session_sessions)}")
            output_lines.append(f"- Prompt Tokens: {session_tokens:,}")
            output_lines.append("")
        
        # 分析
        if is_info_loss:
            output_lines.append("#### 分析：Info Loss")
            output_lines.append("")
            output_lines.append("**可能的失敗原因**（與 Session 粒度相關）:")
            output_lines.append("")
            output_lines.append("- [ ] 細粒度信息丟失：Session 粒度檢索時丟失了關鍵的 turn-level 細節")
            output_lines.append("- [ ] 上下文不完整：Session 粒度無法提供足夠的細粒度上下文")
            output_lines.append("- [ ] 檢索粒度不匹配：問題需要 turn-level 的特定信息，但 Session 粒度無法精確定位")
        else:
            output_lines.append("#### 分析：Structure Gain")
            output_lines.append("")
            output_lines.append("**可能的成功原因**（與 Session 粒度相關）:")
            output_lines.append("")
            output_lines.append("- [ ] 結構化上下文：Session 粒度提供了更好的結構化上下文，有助於理解整體語境")
            output_lines.append("- [ ] 噪音過濾：Session 粒度避免了 turn-level 的噪音，提供了更清晰的整體視圖")
            output_lines.append("- [ ] 語義完整性：Session 粒度保持了對話的語義完整性，有助於正確理解")
        
        output_lines.append("- [ ] 其他原因（請標註）")
        output_lines.append("")
        output_lines.append("---")
        output_lines.append("")

if __name__ == '__main__':
    # 文件路徑
    data_file = 'data/longmemeval_s_cleaned.json'
    turn_eval_file = 'generation_logs/rag_stella_userfact_turn/llama3.1-8b-128k/con/longmemeval_s_cleaned.json_retrievallog_turn_flat-stella_testlog_top50context_jsonformat_useronlyfalse_20251215-1518.jsonl.eval-results-gpt-4o-mini'
    session_eval_file = 'generation_logs/rag_stella_userfact_session/llama3.1-8b-128k/con/longmemeval_s_cleaned.json_retrievallog_session_flat-stella_testlog_top50context_jsonformat_useronlyfalse_conorigin_20251220-0801.jsonl.eval-results-gpt-4o-mini'
    turn_gen_file = 'generation_logs/rag_stella_userfact_turn/llama3.1-8b-128k/con/longmemeval_s_cleaned.json_retrievallog_turn_flat-stella_testlog_top50context_jsonformat_useronlyfalse_20251215-1518.jsonl'
    session_gen_file = 'generation_logs/rag_stella_userfact_session/llama3.1-8b-128k/con/longmemeval_s_cleaned.json_retrievallog_session_flat-stella_testlog_top50context_jsonformat_useronlyfalse_conorigin_20251220-0801.jsonl'
    
    # 檢索日誌路徑
    turn_retrieval_file = 'retrieval_logs/flat-stella_expansion_w_turn-userfact/llama-3.1-8b-instruct/joinmodemerge/longmemeval_s_cleaned.json_retrievallog_turn_flat-stella'
    session_retrieval_file = 'retrieval_logs/flat-stella_expansion_w_session-userfact/llama-3.1-8b-instruct/joinmodemerge/longmemeval_s_cleaned.json_retrievallog_session_flat-stella'
    
    # 載入數據
    print("載入數據...")
    qtype_map, questions = load_question_types(data_file)
    print("載入 RAG Turn 評估結果...")
    turn_results = load_eval_results(turn_eval_file)
    print("載入 RAG Session 評估結果...")
    session_results = load_eval_results(session_eval_file)
    print("載入 RAG Turn 生成日誌...")
    turn_logs = load_generation_log(turn_gen_file)
    print("載入 RAG Session 生成日誌...")
    session_logs = load_generation_log(session_gen_file)
    print("載入 RAG Turn 檢索日誌...")
    turn_retrieval = load_retrieval_log(turn_retrieval_file, granularity='turn')
    print("載入 RAG Session 檢索日誌...")
    session_retrieval = load_retrieval_log(session_retrieval_file, granularity='session')
    
    # 找出兩種類型的案例，但只保留兩者都檢索到 evidence 的
    turn_success_session_fail = []  # B 類：Info Loss
    turn_fail_session_success = []  # C 類：Structure Gain
    
    for qid in turn_results:
        if qid not in session_results:
            continue
        
        # 檢查是否兩者都檢索到 evidence（recall_all@50 = 1.0，即所有相關文檔都在 Top-50 中）
        turn_has_evidence = turn_retrieval.get(qid, {}).get('has_evidence', False)
        session_has_evidence = session_retrieval.get(qid, {}).get('has_evidence', False)
        
        if not turn_has_evidence or not session_has_evidence:
            continue  # 跳過沒有檢索到 evidence 的案例
        
        turn_correct = turn_results[qid]['is_correct']
        session_correct = session_results[qid]['is_correct']
        
        if turn_correct and not session_correct:
            turn_success_session_fail.append(qid)
        elif not turn_correct and session_correct:
            turn_fail_session_success.append(qid)
    
    print(f"\n找到 {len(turn_success_session_fail)} 題 RAG Turn 答對但 RAG Session 答錯（Info Loss，且兩者都檢索到 evidence，Recall All@50 = 1.0）")
    print(f"找到 {len(turn_fail_session_success)} 題 RAG Turn 答錯但 RAG Session 答對（Structure Gain，且兩者都檢索到 evidence，Recall All@50 = 1.0）")
    
    # 按問題類型分類
    b_by_qtype = defaultdict(list)
    c_by_qtype = defaultdict(list)
    
    for qid in turn_success_session_fail:
        qtype = qtype_map.get(qid, 'unknown')
        b_by_qtype[qtype].append(qid)
    
    for qid in turn_fail_session_success:
        qtype = qtype_map.get(qid, 'unknown')
        c_by_qtype[qtype].append(qid)
    
    # 計算每個問題類型的總題數（只計算兩者都檢索到 evidence 的）
    total_by_type = defaultdict(int)
    for qid in turn_results:
        if qid in session_results:
            turn_has_evidence = turn_retrieval.get(qid, {}).get('has_evidence', False)
            session_has_evidence = session_retrieval.get(qid, {}).get('has_evidence', False)
            if turn_has_evidence and session_has_evidence and qid in qtype_map:
                qtype = qtype_map[qid]
                total_by_type[qtype] += 1
    
    total_all = sum(total_by_type.values())
    
    # 生成 B 類報告（Turn 答對 & Session 答錯）
    b_output_lines = []
    generate_report(
        b_output_lines,
        "RAG Turn vs Session 案例分析：Info Loss (Turn✓ Session✗)",
        "本報告包含所有 **RAG+UF+CoN Turn 答對但 RAG+UF+CoN Session 答錯** 的案例。",
        b_by_qtype, total_by_type, total_all, is_info_loss=True
    )
    
    for qtype in sorted(b_by_qtype.keys()):
        generate_case_details(
            b_output_lines, qtype, b_by_qtype[qtype], questions, turn_results, session_results,
            turn_logs, session_logs, turn_retrieval, session_retrieval, extract_con_sessions,
            is_info_loss=True
        )
    
    # 生成 C 類報告（Turn 答錯 & Session 答對）
    c_output_lines = []
    generate_report(
        c_output_lines,
        "RAG Turn vs Session 案例分析：Structure Gain (Turn✗ Session✓)",
        "本報告包含所有 **RAG+UF+CoN Turn 答錯但 RAG+UF+CoN Session 答對** 的案例。",
        c_by_qtype, total_by_type, total_all, is_info_loss=False
    )
    
    for qtype in sorted(c_by_qtype.keys()):
        generate_case_details(
            c_output_lines, qtype, c_by_qtype[qtype], questions, turn_results, session_results,
            turn_logs, session_logs, turn_retrieval, session_retrieval, extract_con_sessions,
            is_info_loss=False
        )
    
    # 寫入文件
    b_file = 'analysis_RAG/rag_turn_success_session_fail_cases.md'
    c_file = 'analysis_RAG/rag_turn_fail_session_success_cases.md'
    
    with open(b_file, 'w', encoding='utf-8') as f:
        f.write('\n'.join(b_output_lines))
    
    with open(c_file, 'w', encoding='utf-8') as f:
        f.write('\n'.join(c_output_lines))
    
    print(f"\n詳細分析已保存至:")
    print(f"1. {b_file} ({len(b_output_lines)} 行)")
    print(f"2. {c_file} ({len(c_output_lines)} 行)")

