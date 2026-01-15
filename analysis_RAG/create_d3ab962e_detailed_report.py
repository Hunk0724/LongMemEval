#!/usr/bin/env python3
"""
為 d3ab962e 生成詳細報告，格式類似 turn_fail_session_success_three_cases_detailed.md
"""

import json
import re
from collections import defaultdict

qid = 'd3ab962e'

# 讀取所有必要文件
print("載入文件...")
with open('data/d3ab962e_single.json', 'r', encoding='utf-8') as f:
    question_info = json.load(f)[0]

turn_gen_file = 'generation_logs/rag_stella_userfact_turn/llama3.1-8b-128k/con/d3ab962e_single.json_retrievallog_turn_flat-stella_testlog_top50context_jsonformat_useronlyfalse_conorigin_20251223-1711.jsonl'
with open(turn_gen_file, 'r', encoding='utf-8') as f:
    turn_gen = json.loads(f.readline())

session_gen_file = 'generation_logs/rag_stella_userfact_session/llama3.1-8b-128k/con/d3ab962e_single.json_retrievallog_session_flat-stella_testlog_top50context_jsonformat_useronlyfalse_conorigin_20251223-1713.jsonl'
with open(session_gen_file, 'r', encoding='utf-8') as f:
    session_gen = json.loads(f.readline())

turn_retrieval_file = 'retrieval_logs/flat-stella_expansion_w_turn-userfact/llama-3.1-8b-instruct/joinmodemerge/d3ab962e_single.json_retrievallog_turn_flat-stella'
with open(turn_retrieval_file, 'r', encoding='utf-8') as f:
    turn_retrieval = json.loads(f.readline())

session_retrieval_file = 'retrieval_logs/flat-stella_expansion_w_session-userfact/llama-3.1-8b-instruct/joinmodemerge/d3ab962e_single.json_retrievallog_session_flat-stella'
with open(session_retrieval_file, 'r', encoding='utf-8') as f:
    session_retrieval = json.loads(f.readline())

turn_eval_file = 'generation_logs/rag_stella_userfact_turn/llama3.1-8b-128k/con/d3ab962e_single.json_retrievallog_turn_flat-stella_testlog_top50context_jsonformat_useronlyfalse_conorigin_20251223-1711.jsonl.eval-results-gpt-4o-mini'
with open(turn_eval_file, 'r', encoding='utf-8') as f:
    turn_eval = json.loads(f.readline())

session_eval_file = 'generation_logs/rag_stella_userfact_session/llama3.1-8b-128k/con/d3ab962e_single.json_retrievallog_session_flat-stella_testlog_top50context_jsonformat_useronlyfalse_conorigin_20251223-1713.jsonl.eval-results-gpt-4o-mini'
with open(session_eval_file, 'r', encoding='utf-8') as f:
    session_eval = json.loads(f.readline())

print("✓ 所有文件已讀取")

# 提取問題信息
question = question_info.get('question', '')
answer = question_info.get('answer', '')
answer_session_ids = question_info.get('answer_session_ids', [])
question_type = question_info.get('question_type', 'unknown')

# 提取 Turn prompt 中的 sessions
def extract_sessions_from_prompt(prompt):
    sessions = []
    session_pattern = r'### Session (\d+):\s*Session Date: ([^\n]+)\s*Session Content:\s*(.*?)(?=### Session|\n\nCurrent Date:)'
    for match in re.finditer(session_pattern, prompt, re.DOTALL):
        session_num = int(match.group(1))
        session_date = match.group(2).strip()
        session_content = match.group(3).strip()
        try:
            content_json = json.loads(session_content)
            session_summary = content_json.get('session_summary', '')
        except:
            session_summary = session_content
        sessions.append((session_num, session_date, session_summary))
    return sessions

turn_sessions = extract_sessions_from_prompt(turn_gen.get('prompt', ''))
session_sessions = extract_sessions_from_prompt(session_gen.get('prompt', ''))

# 處理 Turn 檢索結果
# 檢索結果按時間戳排序後，與 prompt 中的 sessions 順序一致
turn_ranked_items = turn_retrieval.get('retrieval_results', {}).get('ranked_items', [])[:50]
turn_ranked_items_sorted = sorted(turn_ranked_items, key=lambda x: x.get('timestamp', ''))

# 建立原始排名映射（按檢索分數排序的原始排名）
turn_original_rank = {}
for rank, item in enumerate(turn_ranked_items, 1):
    corpus_id = item.get('corpus_id', '')
    turn_original_rank[corpus_id] = rank

# 處理 Session 檢索結果
# 檢索結果按時間戳排序後，與 prompt 中的 sessions 順序一致
session_ranked_items = session_retrieval.get('retrieval_results', {}).get('ranked_items', [])[:50]
session_ranked_items_sorted = sorted(session_ranked_items, key=lambda x: x.get('timestamp', ''))

# 建立原始排名映射（按檢索分數排序的原始排名）
session_original_rank = {}
for rank, item in enumerate(session_ranked_items, 1):
    corpus_id = item.get('corpus_id', '')
    session_original_rank[corpus_id] = rank

# 檢查 evidence
def is_evidence_turn(corpus_id, answer_session_ids):
    """檢查 turn 是否為 evidence"""
    return corpus_id.startswith('answer_')

def is_evidence_session(corpus_id, answer_session_ids):
    """檢查 session 是否為 evidence"""
    # 移除可能的 turn 編號後綴
    base_id = '_'.join(corpus_id.split('_')[:-1]) if '_' in corpus_id and corpus_id.split('_')[-1].isdigit() else corpus_id
    return any(sid in corpus_id or base_id in sid for sid in answer_session_ids)

# 生成 Markdown 報告
output_lines = []

output_lines.append("# multi-session 案例: d3ab962e")
output_lines.append("")
output_lines.append("### 問題內容")
output_lines.append("")
output_lines.append(question)
output_lines.append("")
output_lines.append("### 正確答案")
output_lines.append("")
output_lines.append(f"**{answer}**")
output_lines.append("")
output_lines.append("### 證據 Session IDs")
output_lines.append("")
output_lines.append(", ".join(answer_session_ids))
output_lines.append("")
output_lines.append("### RAG+UF+CoN Turn 配置")
output_lines.append("")
output_lines.append(f"**Prompt Tokens**: {turn_gen.get('tokens', {}).get('prompt_tokens', 'N/A'):,}")
output_lines.append(f"**Sessions 數**: {len(turn_sessions)}")
output_lines.append("")
output_lines.append("#### Turn 配置：每個 Session 的 CoN 壓縮結果（已標示對應的檢索 Rank 和 Evidence）")
output_lines.append("")
output_lines.append("**說明**：以下 Sessions 按 prompt 中的順序排列（已按時間戳排序）。")
output_lines.append("每個 Session 旁邊標示對應的檢索 Rank（原始排名）和 Evidence 狀態。")
output_lines.append("")

# Turn sessions（按順序匹配，因為檢索結果按時間戳排序後與 prompt 中的 sessions 順序一致）
for i, (session_num, session_date, session_summary) in enumerate(turn_sessions):
    output_lines.append(f"##### Session {session_num} (日期: {session_date})")
    output_lines.append("")
    
    # 按順序匹配（排序後的檢索結果與 prompt 中的 sessions 順序一致）
    if i < len(turn_ranked_items_sorted):
        item = turn_ranked_items_sorted[i]
        corpus_id = item.get('corpus_id', '')
        original_rank = turn_original_rank.get(corpus_id, 'N/A')
        is_evidence = is_evidence_turn(corpus_id, answer_session_ids)
        evidence_marker = "✅ Evidence" if is_evidence else ""
        output_lines.append(f"**檢索 Rank {original_rank}** | `{corpus_id}` | {evidence_marker}")
    else:
        output_lines.append("**檢索 Rank N/A** | 未找到對應檢索結果")
    
    output_lines.append("")
    output_lines.append("**CoN 壓縮結果**:")
    if session_summary.lower() == 'empty' or not session_summary.strip():
        output_lines.append("```")
        output_lines.append("empty")
        output_lines.append("```")
    else:
        output_lines.append("```")
        output_lines.append(session_summary)
        output_lines.append("```")
    output_lines.append("")

# Turn Top-50 檢索結果表格
output_lines.append("#### Turn 配置：Top-50 檢索結果（按檢索分數排序）")
output_lines.append("")
output_lines.append("| Rank | Corpus ID | Timestamp | Evidence |")
output_lines.append("|------|-----------|-----------|----------|")
for rank, item in enumerate(turn_ranked_items, 1):
    corpus_id = item.get('corpus_id', '')
    timestamp = item.get('timestamp', '')
    is_evidence = is_evidence_turn(corpus_id, answer_session_ids)
    evidence_marker = "✅ Evidence" if is_evidence else ""
    output_lines.append(f"| {rank} | `{corpus_id}` | {timestamp} | {evidence_marker} |")

evidence_count = sum(1 for item in turn_ranked_items if is_evidence_turn(item.get('corpus_id', ''), answer_session_ids))
output_lines.append("")
output_lines.append(f"**統計**: Top-50 中有 {evidence_count} 個 evidence turns")
output_lines.append("")

# Turn 模型輸出
output_lines.append("#### Turn 模型輸出")
output_lines.append("")
turn_is_correct = turn_eval.get('autoeval_label', {}).get('label', False)
output_lines.append(f"**狀態**: {'✅ 正確' if turn_is_correct else '❌ 錯誤'}")
output_lines.append("```")
output_lines.append(turn_gen.get('hypothesis', ''))
output_lines.append("```")
output_lines.append("")

# Session 配置
output_lines.append("### RAG+UF+CoN Session 配置")
output_lines.append("")
output_lines.append(f"**Prompt Tokens**: {session_gen.get('tokens', {}).get('prompt_tokens', 'N/A'):,}")
output_lines.append(f"**Sessions 數**: {len(session_sessions)}")
output_lines.append("")
output_lines.append("#### Session 配置：每個 Session 的 CoN 壓縮結果（已標示對應的檢索 Rank 和 Evidence）")
output_lines.append("")
output_lines.append("**說明**：以下 Sessions 按 prompt 中的順序排列（已按時間戳排序）。")
output_lines.append("每個 Session 旁邊標示對應的檢索 Rank（原始排名）和 Evidence 狀態。")
output_lines.append("")

# Session sessions（按順序匹配，因為檢索結果按時間戳排序後與 prompt 中的 sessions 順序一致）
for i, (session_num, session_date, session_summary) in enumerate(session_sessions):
    output_lines.append(f"##### Session {session_num} (日期: {session_date})")
    output_lines.append("")
    
    # 按順序匹配（排序後的檢索結果與 prompt 中的 sessions 順序一致）
    if i < len(session_ranked_items_sorted):
        item = session_ranked_items_sorted[i]
        corpus_id = item.get('corpus_id', '')
        original_rank = session_original_rank.get(corpus_id, 'N/A')
        is_evidence = is_evidence_session(corpus_id, answer_session_ids)
        evidence_marker = "✅ Evidence" if is_evidence else ""
        output_lines.append(f"**檢索 Rank {original_rank}** | `{corpus_id}` | {evidence_marker}")
    else:
        output_lines.append("**檢索 Rank N/A** | 未找到對應檢索結果")
    
    output_lines.append("")
    output_lines.append("**CoN 壓縮結果**:")
    if session_summary.lower() == 'empty' or not session_summary.strip():
        output_lines.append("```")
        output_lines.append("empty")
        output_lines.append("```")
    else:
        output_lines.append("```")
        output_lines.append(session_summary)
        output_lines.append("```")
    output_lines.append("")

# Session Top-50 檢索結果表格
output_lines.append("#### Session 配置：Top-50 檢索結果（按檢索分數排序）")
output_lines.append("")
output_lines.append("| Rank | Corpus ID | Timestamp | Evidence |")
output_lines.append("|------|-----------|-----------|----------|")
for rank, item in enumerate(session_ranked_items, 1):
    corpus_id = item.get('corpus_id', '')
    timestamp = item.get('timestamp', '')
    is_evidence = is_evidence_session(corpus_id, answer_session_ids)
    evidence_marker = "✅ Evidence" if is_evidence else ""
    output_lines.append(f"| {rank} | `{corpus_id}` | {timestamp} | {evidence_marker} |")

session_evidence_count = sum(1 for item in session_ranked_items if is_evidence_session(item.get('corpus_id', ''), answer_session_ids))
output_lines.append("")
output_lines.append(f"**統計**: Top-50 中有 {session_evidence_count} 個 evidence sessions")
output_lines.append("")

# Session 模型輸出
output_lines.append("#### Session 模型輸出")
output_lines.append("")
session_is_correct = session_eval.get('autoeval_label', {}).get('label', False)
output_lines.append(f"**狀態**: {'✅ 正確' if session_is_correct else '❌ 錯誤'}")
output_lines.append("```")
output_lines.append(session_gen.get('hypothesis', ''))
output_lines.append("```")
output_lines.append("")

# 寫入文件
output_file = 'analysis_RAG/d3ab962e_detailed_report.md'
with open(output_file, 'w', encoding='utf-8') as f:
    f.write('\n'.join(output_lines))

print(f"✓ 報告已生成: {output_file}")
print(f"  Turn 狀態: {'✅ 正確' if turn_is_correct else '❌ 錯誤'}")
print(f"  Session 狀態: {'✅ 正確' if session_is_correct else '❌ 錯誤'}")

