#!/usr/bin/env python3
"""
深入分析 C 類（結構獲益區）：CoT 錯，CoN 對
探討 CoN 壓縮為何反而帶來好處
"""

import json
from pathlib import Path
from collections import defaultdict
import re

def load_generation_results(gen_file):
    """載入生成結果（包含 prompt）"""
    results = {}
    with open(gen_file, 'r', encoding='utf-8') as f:
        for line in f:
            entry = json.loads(line)
            qid = entry['question_id']
            results[qid] = {
                'hypothesis': entry.get('hypothesis', ''),
                'prompt': entry.get('prompt', '')
            }
    return results

def extract_con_notes(prompt):
    """從 CoN 的 prompt 中提取所有的 session_summary"""
    notes = []
    pattern = r'"session_summary":\s*"([^"]*(?:\\.[^"]*)*)"'
    matches = re.findall(pattern, prompt)
    
    for match in matches:
        note = match.replace('\\n', '\n').replace('\\"', '"')
        if note.strip() and note.strip().lower() != 'empty':
            notes.append(note.strip())
    
    return notes

def count_tokens_approx(text):
    """粗略估計 token 數量"""
    return len(text.split())

def analyze_noise_reduction(cot_prompt, con_notes, question, correct_answer):
    """分析 CoN 是否透過降噪幫助了答題"""
    
    # 提取 CoT 的完整對話文本
    cot_sessions = re.findall(r'Session Content:\s*\n(.*?)(?=\n\n###|\nCurrent Date:)', 
                               cot_prompt, re.DOTALL)
    
    # 計算文本長度
    cot_total_length = sum(len(session) for session in cot_sessions)
    con_total_length = sum(len(note) for note in con_notes)
    
    compression_ratio = con_total_length / cot_total_length if cot_total_length > 0 else 0
    
    # 檢查是否包含答案關鍵詞
    answer_lower = str(correct_answer).lower()
    answer_keywords = set(re.findall(r'\w+', answer_lower))
    
    # CoT 中的關鍵詞密度
    cot_text = ' '.join(cot_sessions).lower()
    cot_keyword_count = sum(1 for kw in answer_keywords if kw in cot_text)
    cot_keyword_density = cot_keyword_count / len(answer_keywords) if answer_keywords else 0
    
    # CoN notes 中的關鍵詞密度
    con_text = ' '.join(con_notes).lower()
    con_keyword_count = sum(1 for kw in answer_keywords if kw in con_text)
    con_keyword_density = con_keyword_count / len(answer_keywords) if answer_keywords else 0
    
    # 分析無關資訊比例（粗略估計）
    # 如果 CoT 很長但關鍵詞密度低，可能有很多無關資訊
    noise_level = 'high' if cot_total_length > 5000 and cot_keyword_density < 0.5 else 'low'
    
    return {
        'compression_ratio': compression_ratio,
        'cot_length': cot_total_length,
        'con_length': con_total_length,
        'cot_keyword_density': cot_keyword_density,
        'con_keyword_density': con_keyword_density,
        'noise_level': noise_level,
        'keyword_preserved': con_keyword_density >= cot_keyword_density
    }

def categorize_gain_reason(case, analysis):
    """推測 CoN 獲益的原因"""
    reasons = []
    
    # 1. 降噪效果
    if analysis['noise_level'] == 'high' and analysis['compression_ratio'] < 0.3:
        reasons.append('noise_reduction')
    
    # 2. 關鍵資訊濃縮
    if analysis['con_keyword_density'] > analysis['cot_keyword_density']:
        reasons.append('keyword_concentration')
    
    # 3. 結構化整理
    if analysis['compression_ratio'] < 0.2 and analysis['keyword_preserved']:
        reasons.append('structure_organization')
    
    # 4. 多證據問題（可能是 CoN 幫忙整合）
    if case['evidence_count'] >= 3:
        reasons.append('multi_evidence_integration')
    
    # 5. CoT 可能被長文本干擾
    if analysis['cot_length'] > 8000:
        reasons.append('long_context_confusion')
    
    # 6. 如果沒有明顯原因，可能是偶然
    if not reasons:
        reasons.append('possibly_random')
    
    return reasons

def analyze_structure_gain_cases(gain_file, cot_gen_file, con_gen_file, output_dir):
    """分析結構獲益區的案例"""
    
    # 載入 C 類案例
    gain_cases = []
    with open(gain_file, 'r', encoding='utf-8') as f:
        for line in f:
            gain_cases.append(json.loads(line))
    
    print(f"載入 {len(gain_cases)} 個結構獲益區案例")
    
    # 載入生成結果
    print("載入 CoT 和 CoN 的生成結果...")
    cot_gen = load_generation_results(cot_gen_file)
    con_gen = load_generation_results(con_gen_file)
    
    # 統計分析
    stats = {
        'by_question_type': defaultdict(int),
        'by_evidence_count': defaultdict(int),
        'by_gain_reason': defaultdict(int),
        'compression_ratios': [],
        'cot_lengths': [],
        'con_lengths': []
    }
    
    # 詳細案例分析
    detailed_analysis = []
    
    for case in gain_cases:
        qid = case['question_id']
        q_type = case['question_type']
        question = case['question']
        correct_answer = case['correct_answer']
        evidence_count = case['evidence_count']
        
        # 統計問題類型
        stats['by_question_type'][q_type] += 1
        
        # 統計證據數量
        if evidence_count == 1:
            stats['by_evidence_count']['Single'] += 1
        else:
            stats['by_evidence_count'][f'{evidence_count} Evidence'] += 1
        
        # 提取 prompt 和 notes
        cot_prompt = cot_gen.get(qid, {}).get('prompt', '')
        con_prompt = con_gen.get(qid, {}).get('prompt', '')
        con_notes = extract_con_notes(con_prompt)
        
        # 分析降噪效果
        noise_analysis = analyze_noise_reduction(cot_prompt, con_notes, question, correct_answer)
        
        # 推測獲益原因
        gain_reasons = categorize_gain_reason(case, noise_analysis)
        
        # 統計原因
        for reason in gain_reasons:
            stats['by_gain_reason'][reason] += 1
        
        # 記錄統計數據
        stats['compression_ratios'].append(noise_analysis['compression_ratio'])
        stats['cot_lengths'].append(noise_analysis['cot_length'])
        stats['con_lengths'].append(noise_analysis['con_length'])
        
        # 記錄詳細分析
        analysis = {
            'question_id': qid,
            'question_type': q_type,
            'question': question,
            'correct_answer': correct_answer,
            'evidence_count': evidence_count,
            'total_notes': len(con_notes),
            'notes': con_notes,
            'gain_reasons': gain_reasons,
            'compression_ratio': noise_analysis['compression_ratio'],
            'cot_length': noise_analysis['cot_length'],
            'con_length': noise_analysis['con_length'],
            'cot_keyword_density': noise_analysis['cot_keyword_density'],
            'con_keyword_density': noise_analysis['con_keyword_density'],
            'noise_level': noise_analysis['noise_level'],
            'cot_output': case['cot']['llm_output'][:300],
            'con_output': case['con']['llm_output'][:300]
        }
        detailed_analysis.append(analysis)
    
    return stats, detailed_analysis

def generate_analysis_report(stats, detailed_analysis, output_file):
    """生成分析報告"""
    
    total_cases = sum(stats['by_question_type'].values())
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("# C 類深入分析：CoN 結構獲益\n\n")
        f.write(f"**總案例數**: {total_cases}\n\n")
        f.write("**核心問題**: 為什麼 CoT 答錯，但 CoN 反而答對？\n\n")
        
        f.write("---\n\n")
        
        # 1. 按問題類型統計
        f.write("## 📊 1. 按問題類型統計\n\n")
        f.write("### 結構獲益最常出現的問題類型\n\n")
        f.write("| 問題類型 | 數量 | 佔 C 類比例 |\n")
        f.write("|----------|------|-------------|\n")
        
        sorted_types = sorted(stats['by_question_type'].items(), key=lambda x: x[1], reverse=True)
        for q_type, count in sorted_types:
            percentage = count / total_cases * 100
            f.write(f"| `{q_type}` | {count} | {percentage:.1f}% |\n")
        
        f.write("\n")
        
        # 2. 按證據數量統計
        f.write("## 🔍 2. 按證據數量統計\n\n")
        f.write("| 證據數量 | 數量 | 佔 C 類比例 |\n")
        f.write("|----------|------|-------------|\n")
        
        def sort_key(x):
            if x == 'Single':
                return (0, 0)
            else:
                num = int(x.split()[0])
                return (1, num)
        
        sorted_evidence = sorted(stats['by_evidence_count'].items(), key=lambda x: sort_key(x[0]))
        for ev_type, count in sorted_evidence:
            percentage = count / total_cases * 100
            f.write(f"| {ev_type} | {count} | {percentage:.1f}% |\n")
        
        f.write("\n")
        
        # 3. CoN 獲益原因分析
        f.write("## 💡 3. CoN 獲益原因分析\n\n")
        f.write("### 3.1 推測的獲益原因\n\n")
        f.write("| 原因 | 數量 | 佔比 | 說明 |\n")
        f.write("|------|------|------|------|\n")
        
        reason_labels = {
            'noise_reduction': ('降噪效果', 'CoN 過濾了無關資訊，讓 LLM 更專注'),
            'keyword_concentration': ('關鍵詞濃縮', 'CoN 提高了答案關鍵詞的密度'),
            'structure_organization': ('結構化整理', 'CoN 重新組織了資訊結構'),
            'multi_evidence_integration': ('多證據整合', 'CoN 幫忙整合了多個證據'),
            'long_context_confusion': ('長文本干擾', 'CoT 被過長的文本干擾，CoN 壓縮後反而清晰'),
            'possibly_random': ('可能偶然', '沒有明顯原因，可能是隨機猜對')
        }
        
        sorted_reasons = sorted(stats['by_gain_reason'].items(), key=lambda x: x[1], reverse=True)
        for reason, count in sorted_reasons:
            label, desc = reason_labels.get(reason, (reason, ''))
            percentage = count / total_cases * 100
            f.write(f"| {label} | {count} | {percentage:.1f}% | {desc} |\n")
        
        f.write("\n")
        f.write("**注意**: 一個案例可能有多個原因。\n\n")
        
        # 4. 壓縮效果統計
        f.write("### 3.2 壓縮效果統計\n\n")
        
        avg_compression = sum(stats['compression_ratios']) / len(stats['compression_ratios'])
        avg_cot_length = sum(stats['cot_lengths']) / len(stats['cot_lengths'])
        avg_con_length = sum(stats['con_lengths']) / len(stats['con_lengths'])
        
        f.write(f"- **平均壓縮比**: {avg_compression:.1%} (CoN 長度 / CoT 長度)\n")
        f.write(f"- **CoT 平均長度**: {avg_cot_length:.0f} 字元\n")
        f.write(f"- **CoN 平均長度**: {avg_con_length:.0f} 字元\n")
        f.write(f"- **平均壓縮**: {avg_cot_length - avg_con_length:.0f} 字元 ({(1-avg_compression)*100:.1f}%)\n\n")
        
        # 5. 典型案例展示
        f.write("## 🎯 4. 典型案例展示\n\n")
        
        # 按獲益原因分組展示
        reason_cases = defaultdict(list)
        for analysis in detailed_analysis:
            for reason in analysis['gain_reasons']:
                reason_cases[reason].append(analysis)
        
        # 展示每種原因的典型案例
        for i, (reason, count) in enumerate(sorted_reasons[:4], 1):  # 展示前 4 種原因
            label, desc = reason_labels.get(reason, (reason, ''))
            cases = reason_cases[reason]
            
            f.write(f"### 4.{i} {label} ({count} 題)\n\n")
            f.write(f"**說明**: {desc}\n\n")
            
            # 展示 2-3 個典型案例
            for j, case in enumerate(cases[:3], 1):
                f.write(f"#### 案例 {j}: `{case['question_id']}`\n\n")
                f.write(f"**問題**: {case['question']}\n\n")
                f.write(f"**正確答案**: {case['correct_answer']}\n\n")
                f.write(f"**問題類型**: `{case['question_type']}`\n\n")
                f.write(f"**證據數量**: {case['evidence_count']}\n\n")
                
                f.write(f"**壓縮效果**:\n")
                f.write(f"- CoT 長度: {case['cot_length']:,} 字元\n")
                f.write(f"- CoN 長度: {case['con_length']:,} 字元\n")
                f.write(f"- 壓縮比: {case['compression_ratio']:.1%}\n")
                f.write(f"- 關鍵詞密度: CoT {case['cot_keyword_density']:.1%} → CoN {case['con_keyword_density']:.1%}\n\n")
                
                f.write(f"**CoN 提取的 Notes** ({case['total_notes']} 個):\n\n")
                for k, note in enumerate(case['notes'][:3], 1):  # 最多顯示 3 個 notes
                    f.write(f"{k}. {note[:200]}")
                    if len(note) > 200:
                        f.write("...")
                    f.write("\n\n")
                
                if len(case['notes']) > 3:
                    f.write(f"*（還有 {len(case['notes']) - 3} 個 notes，已省略）*\n\n")
                
                f.write(f"**CoT 輸出** (錯誤):\n```\n{case['cot_output']}...\n```\n\n")
                f.write(f"**CoN 輸出** (正確):\n```\n{case['con_output']}...\n```\n\n")
                
                f.write("**分析**:\n")
                if 'noise_reduction' in case['gain_reasons']:
                    f.write(f"- ✅ CoN 將 {case['cot_length']:,} 字元壓縮到 {case['con_length']:,} 字元，過濾了無關資訊\n")
                if 'keyword_concentration' in case['gain_reasons']:
                    f.write(f"- ✅ 關鍵詞密度提升: {case['cot_keyword_density']:.1%} → {case['con_keyword_density']:.1%}\n")
                if 'long_context_confusion' in case['gain_reasons']:
                    f.write(f"- ✅ CoT 的文本過長 ({case['cot_length']:,} 字元)，可能干擾了 LLM\n")
                if 'multi_evidence_integration' in case['gain_reasons']:
                    f.write(f"- ✅ CoN 幫忙整合了 {case['evidence_count']} 個證據\n")
                if 'possibly_random' in case['gain_reasons']:
                    f.write(f"- ⚠️ 沒有明顯的獲益原因，可能是偶然猜對\n")
                
                f.write("\n---\n\n")
        
        # 6. 關鍵發現與討論
        f.write("## 💡 5. 關鍵發現與討論\n\n")
        
        f.write("### 5.1 關鍵發現\n\n")
        
        # 找出最常見的獲益原因
        top_reason = sorted_reasons[0]
        top_label, top_desc = reason_labels.get(top_reason[0], (top_reason[0], ''))
        f.write(f"1. **最常見的獲益原因**: {top_label} ({top_reason[1]} 題，佔 {top_reason[1]/total_cases*100:.1f}%)\n")
        
        # 壓縮效果
        f.write(f"2. **顯著的壓縮效果**: CoN 平均壓縮到 {avg_compression:.1%}，大幅減少文本長度\n")
        
        # 長文本問題
        long_context_count = stats['by_gain_reason'].get('long_context_confusion', 0)
        f.write(f"3. **長文本干擾**: {long_context_count} 題 ({long_context_count/total_cases*100:.1f}%) 可能是 CoT 被過長文本干擾\n")
        
        # 偶然性
        random_count = stats['by_gain_reason'].get('possibly_random', 0)
        f.write(f"4. **偶然性**: {random_count} 題 ({random_count/total_cases*100:.1f}%) 沒有明顯原因，可能是偶然\n")
        
        f.write("\n")
        
        f.write("### 5.2 CoN 何時有幫助？\n\n")
        f.write("根據分析，CoN 在以下情況下可能帶來好處：\n\n")
        f.write("1. **文本過長**: 當 CoT 的文本超過 8,000 字元時，CoN 的壓縮可能幫助 LLM 更專注\n")
        f.write("2. **無關資訊多**: 當對話中有很多無關資訊時，CoN 的過濾效果可能有幫助\n")
        f.write("3. **關鍵詞稀疏**: 當答案關鍵詞在原文中密度很低時，CoN 的濃縮可能有幫助\n")
        f.write("4. **多證據整合**: 對於某些需要整合多個證據的問題，CoN 可能幫忙整理\n\n")
        
        f.write("### 5.3 注意事項\n\n")
        f.write("1. **偶然性高**: C 類中可能有相當比例是偶然猜對，而非真正的結構獲益\n")
        f.write("2. **不穩定**: CoN 的獲益不如 B 類的損失穩定，難以預測何時有幫助\n")
        f.write("3. **淨效果**: C 類 (76 題) < B 類 (90 題)，整體而言 CoN 仍是淨損失\n\n")
        
        f.write("### 5.4 與 B 類對比\n\n")
        f.write("| 指標 | B 類（資訊遺失） | C 類（結構獲益） | 對比 |\n")
        f.write("|------|------------------|------------------|------|\n")
        f.write(f"| 數量 | 90 題 | 76 題 | B > C |\n")
        f.write(f"| 主要問題類型 | temporal-reasoning (37.8%) | {sorted_types[0][0]} ({sorted_types[0][1]/total_cases*100:.1f}%) | 不同 |\n")
        f.write(f"| 主要原因 | 數字遺失 (74.4%) | {top_label} ({top_reason[1]/total_cases*100:.1f}%) | 不同 |\n")
        f.write(f"| 可預測性 | 高（明確的遺失模式） | 低（原因多樣，偶然性高） | B 更穩定 |\n")
        f.write("\n")
        
        f.write("**結論**: \n")
        f.write("- B 類的損失是**系統性的、可預測的**（數字遺失、時間推理失敗）\n")
        f.write("- C 類的獲益是**偶然性的、難以預測的**（降噪、長文本干擾等）\n")
        f.write("- 因此，**不建議依賴 CoN 的偶然獲益**，而應該避免 B 類的系統性損失\n\n")

def export_detailed_jsonl(detailed_analysis, output_file):
    """匯出詳細分析的 JSONL"""
    with open(output_file, 'w', encoding='utf-8') as f:
        for analysis in detailed_analysis:
            f.write(json.dumps(analysis, ensure_ascii=False) + '\n')

def main():
    base_dir = Path(__file__).parent.parent
    
    # 輸入檔案
    gain_file = base_dir / "analysis_oracle/C_StructureGain_questions.jsonl"
    cot_gen_file = base_dir / "generation_logs/fullhistory_stella_userfact/llama3.1-8b-128k/cot/longmemeval_oracle.json_testlog_top1000context_jsonformat_useronlyfalse_20251215-0646.jsonl"
    con_gen_file = base_dir / "generation_logs/fullhistory_stella_userfact/llama3.1-8b-128k/con/longmemeval_oracle.json_testlog_top1000context_jsonformat_useronlyfalse_20251215-1521.jsonl"
    
    # 輸出目錄
    output_dir = base_dir / "analysis_oracle"
    
    print("開始分析 C 類（結構獲益區）...")
    stats, detailed_analysis = analyze_structure_gain_cases(
        gain_file, cot_gen_file, con_gen_file, output_dir
    )
    
    print("\n生成分析報告...")
    report_file = output_dir / "C_StructureGain_detailed_analysis.md"
    generate_analysis_report(stats, detailed_analysis, report_file)
    print(f"✓ 報告已儲存: {report_file}")
    
    print("\n匯出詳細分析 JSONL...")
    detailed_jsonl = output_dir / "C_StructureGain_detailed_analysis.jsonl"
    export_detailed_jsonl(detailed_analysis, detailed_jsonl)
    print(f"✓ 詳細分析已儲存: {detailed_jsonl}")
    
    print("\n✅ 分析完成！")
    print(f"\n請查看: {report_file}")
    
    # 輸出關鍵統計
    print("\n" + "="*60)
    print("關鍵統計摘要")
    print("="*60)
    print(f"總案例數: {sum(stats['by_question_type'].values())}")
    print("\n最常見的問題類型:")
    for q_type, count in sorted(stats['by_question_type'].items(), key=lambda x: x[1], reverse=True)[:3]:
        print(f"  - {q_type}: {count} 題")
    print("\n最常見的獲益原因:")
    for reason, count in sorted(stats['by_gain_reason'].items(), key=lambda x: x[1], reverse=True)[:3]:
        print(f"  - {reason}: {count} 題")
    
    avg_compression = sum(stats['compression_ratios']) / len(stats['compression_ratios'])
    print(f"\n平均壓縮比: {avg_compression:.1%}")

if __name__ == "__main__":
    main()

