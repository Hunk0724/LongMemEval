#!/usr/bin/env python3
"""
Time-Aware Query Expansion - 只針對 temporal-reasoning 問題
節省 API 成本，只對需要時間推理的問題應用時間過濾
"""

import sys
import os
import json
import numpy as np
from tqdm import tqdm
import openai
import backoff
from src.retrieval.eval_utils import evaluate_retrieval
from datetime import datetime, timedelta

# 從環境變數讀取 API 設定
openai.api_key = os.getenv("OPENAI_API_KEY", "YOUR_API_KEY")
if os.getenv("OPENAI_ORGANIZATION"):
    openai.organization = os.getenv("OPENAI_ORGANIZATION")

model = 'gpt-4o'

def increment_date(date_str, x):
    """增加日期 x 天"""
    date_obj = datetime.strptime(date_str, "%Y/%m/%d")
    new_date = date_obj + timedelta(days=x)
    return new_date.strftime("%Y/%m/%d")

@backoff.on_exception(backoff.constant, (openai.error.RateLimitError,), 
                      interval=5)
def chat_completions_with_backoff(**kwargs):
    return openai.ChatCompletion.create(**kwargs)

def infer_time_range(query, query_date):
    """推斷問題的時間範圍"""
    system_prompt = "You will be given a question from a human user asking about some prvious events, as well as the time the question is asked. Infer a potential time range such that the events happening in this range is likely to help to answer the question (a start date and an end date). Write a json dict two fields: \"start\" and \"end\". Write date in the form YYYY/MM/DD. If the question does not have any temporal referencea, do not attempt to guess a time range. Instead, just say N/A."

    user_prompt = "Question date: {}\nQuestion:\n{}\n\nRelevant Date Range(dict in json format; do not generate anything else):"

    examples = [
        ({'date': '2023/07/01 (Sat) 23:13', 'question': 'What was the date on which I attended the first BBQ event in June?'}, json.dumps({'start': "2023/06/01", "end": "2023/06/30"})),
        ({'date': '2023/04/10 (Mon) 08:05', 'question': 'Where did I attend the religious activity last week?'}, json.dumps({"start": "2023/04/03", "end": "2023/04/09"})),
        ({'date': '2023/04/01 (Sat) 20:22', 'question': 'What did I do with Rachel on the Wednesday two months ago?'}, json.dumps({"start": "2023/01/25", "end": "2023/02/05"})),
        ({'date': '2023/05/30 (Tue) 01:50', 'question': 'Which pair of shoes did I clean last month?'}, json.dumps({'start': "2023/04/01", "end": "2023/04/30"})),
        ({'date': '2023/04/18 (Tue) 02:06', 'question': 'Who did I meet with during the lunch last Tuesday?'}, json.dumps({"start": "2023/04/10", "end": "2023/04/12"})),
        ({'date': '2023/05/27 (Sat) 01:55', 'question': 'How many months ago did I book the Airbnb in San Francisco?'}, 'N/A'),
        ({'date': '2023/09/04 (Mon) 17:07', 'question': 'How long have I been using my Fitbit Charge 3?'}, 'N/A'),
        ({'date': '2023/10/27 (Fri) 13:00', 'question': 'How many bikes do I currently own?'}, 'N/A'),
        ({'date': '2023/12/18 (Mon) 04:17', 'question': 'What was the amount I was pre-approved for when I got my mortgage from Wells Fargo?'}, 'N/A'),
        ({'date': '2023/11/10 (Fri) 04:20', 'question': 'How many engineers do I lead when I just started my new role as Senior Software Engineer? How many engineers do I lead now?'}, 'N/A'),        
    ]
    
    messages = [{"role": "system", "content": system_prompt}]
    for example_input, example_output in examples:
        messages += [
            {"role": "user", "content": user_prompt.format(example_input['date'], example_input['question'])},
            {"role": "assistant", "content": example_output}
        ]
    messages += [{"role": "user", "content": user_prompt.format(query_date, query)}]

    kwargs = {
        'model': model, 
        'messages': messages,
        'n': 1,
        'temperature': 0,
        'max_tokens': 2000
    }
    completion = chat_completions_with_backoff(**kwargs)
    try:
        out_string = completion.choices[0].message['content'].strip()
        out_string = out_string.replace('```json', '')
        out_string = out_string.replace('```', '').strip()
        out_data = json.loads(out_string.strip())
        # hack
        if out_data['start'] in query_date:
            return {}
        return out_data
    except:
        return {}

def load_question_types(data_file):
    """載入問題類型映射"""
    qid_to_qtype = {}
    with open(data_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
        for entry in data:
            qid = entry.get('question_id')
            qtype = entry.get('question_type', 'unknown')
            qid_to_qtype[qid] = qtype
    return qid_to_qtype


if __name__ == '__main__':
    if len(sys.argv) < 4:
        print("Usage: python temp_query_search_pruning_temporal_only.py TIMESTAMP_EVENT_FILE RETRIEVAL_LOG GRANULARITY [DATA_FILE]")
        print("  TIMESTAMP_EVENT_FILE: Path to timestamped events JSON file")
        print("  RETRIEVAL_LOG: Path to retrieval results JSONL file")
        print("  GRANULARITY: 'session' or 'turn'")
        print("  DATA_FILE: (optional) Path to data file to get question types. Default: ../../data/longmemeval_s_cleaned.json")
        sys.exit(1)
    
    in_data_with_timestamp = json.load(open(sys.argv[1]))
    in_retrieval_file = sys.argv[2]
    granularity = sys.argv[3]  # session turn
    data_file = sys.argv[4] if len(sys.argv) > 4 else '../../data/longmemeval_s_cleaned.json'
    
    # 載入問題類型
    print("載入問題類型...")
    qid_to_qtype = load_question_types(data_file)
    temporal_qids = set([qid for qid, qtype in qid_to_qtype.items() if qtype == 'temporal-reasoning'])
    print(f"找到 {len(temporal_qids)} 個 temporal-reasoning 問題")
    
    id2timestamp = {x['question_id']: x['timestamped_facts'] for x in in_data_with_timestamp}
    
    out_file = in_retrieval_file + '.timefiltered_temporal_only{}'.format(model if model == 'gpt-4o' else 'llama')
    in_retrieval_data = [json.loads(line) for line in open(in_retrieval_file).readlines()]

    out_data = []
    out_log = []

    metrics_before, metrics_after = [], []
    temporal_count = 0
    skipped_count = 0
    
    for entry in tqdm(in_retrieval_data):
        qid = entry.get('question_id')
        qtype = qid_to_qtype.get(qid, 'unknown')
        
        # 只處理 temporal-reasoning 問題
        if qtype != 'temporal-reasoning':
            # 非 temporal-reasoning 問題保持原樣
            out_data.append(entry)
            skipped_count += 1
            continue
        
        temporal_count += 1
        print(f'\n處理 temporal-reasoning 問題: {qid} ({temporal_count}/{len(temporal_qids)})')
        print('='*50)
        
        event_date_to_sid = {}
        for sid, decomp_events in zip(entry['haystack_session_ids'], id2timestamp.get(qid, [])):
            if not decomp_events:
                continue
            for event_entry in decomp_events:
                try:
                    if event_entry['date'] not in event_date_to_sid:
                        event_date_to_sid[event_entry['date']] = []
                    event_date_to_sid[event_entry['date']].append(sid)
                except:
                    continue
                
        # 檢查問題是否為時間敏感並獲取建議的時間範圍
        timerange = infer_time_range(entry['question'], entry['question_date'])
        out_log.append({
            'question_id': qid,
            'question': entry['question'],
            'question_date': entry['question_date'],
            'speculated_timerange': timerange
        })

        # 打印原始評估結果
        ranked_items_original = entry['retrieval_results']['ranked_items']
        correct_docs = list(set([x['corpus_id'] for x in ranked_items_original if "answer" in x['corpus_id']]))
        corpus_ids = [x['corpus_id'] for x in ranked_items_original]
        rankings = [i for i in range(len(ranked_items_original))]
        cur_metrics = {}
        for k in [5, 10, 30, 50]:
            recall_any, recall_all, ndcg_any = evaluate_retrieval(rankings, correct_docs, corpus_ids, k=k)
            cur_metrics.update({
                'recall_all@{}'.format(k): round(recall_all, 4),
                'recall_any@{}'.format(k): round(recall_any, 4),
                'ndcg_any@{}'.format(k): round(ndcg_any, 4)
            })
        print(f"原始檢索指標: {cur_metrics}")
        metrics_before.append(cur_metrics)
            
        
        if not timerange:
            print('未提取到時間範圍:', entry['question'])
            out_data.append(entry)
            metrics_after.append(cur_metrics)
            continue
        else:
            print(f"推斷的時間範圍: {json.dumps(timerange, indent=2)}")
            
            # 過濾 haystack
            filter_start_date = increment_date(timerange['start'], -2)
            filter_end_date = increment_date(timerange['end'], 2)
            sid_in_range, sid_not_in_range = [], []
            for date in event_date_to_sid:
                if date >= filter_start_date and date <= filter_end_date:
                    sid_in_range += event_date_to_sid[date]
            
            print(f"時間範圍內的 sessions: {len(set(sid_in_range))} 個")
            
            # 將過濾掉的 sessions 移到 ranked items 的末尾
            ranked_items_new_left, ranked_items_new_right = [], []
            for retrieved_entry in ranked_items_original:
                if granularity == 'session':
                    if retrieved_entry['corpus_id'] in sid_in_range:
                        ranked_items_new_left.append(retrieved_entry)
                    else:
                        ranked_items_new_right.append(retrieved_entry)
                elif granularity == 'turn':
                    if any([x in retrieved_entry['corpus_id'] for x in sid_in_range]):
                        ranked_items_new_left.append(retrieved_entry)
                    else:
                        ranked_items_new_right.append(retrieved_entry)
                else:
                    raise NotImplementedError

            ranked_items_new = ranked_items_new_left + ranked_items_new_right
            entry['retrieval_results']['ranked_items'] = ranked_items_new
            
            # 重新計算並更新 metrics
            corpus_ids = [x['corpus_id'] for x in ranked_items_new]
            rankings = [i for i in range(len(ranked_items_new))]
            cur_metrics = {}
            for k in [5, 10, 30, 50]:
                recall_any, recall_all, ndcg_any = evaluate_retrieval(rankings, correct_docs, corpus_ids, k=k)
                cur_metrics.update({
                    'recall_all@{}'.format(k): round(recall_all, 4),
                    'recall_any@{}'.format(k): round(recall_any, 4),
                    'ndcg_any@{}'.format(k): round(ndcg_any, 4)
                })
            
            # 更新 entry 中的 metrics
            if 'metrics' not in entry['retrieval_results']:
                entry['retrieval_results']['metrics'] = {}
            if granularity not in entry['retrieval_results']['metrics']:
                entry['retrieval_results']['metrics'][granularity] = {}
            entry['retrieval_results']['metrics'][granularity].update(cur_metrics)
            
            print(f"過濾後檢索指標: {cur_metrics}")
            metrics_after.append(cur_metrics)
            out_data.append(entry)
    
    print('\n' + '='*80)
    print('總結')
    print('='*80)
    print(f'總問題數: {len(in_retrieval_data)}')
    print(f'temporal-reasoning 問題數: {temporal_count}')
    print(f'跳過的問題數: {skipped_count}')
    print()
    
    if metrics_before and metrics_after:
        print('temporal-reasoning 問題檢索指標變化:')
        print()
        print('指標前:')
        avg_before = {}
        for k in [5, 10, 30, 50]:
            for metric in ['recall_all', 'recall_any', 'ndcg_any']:
                key = f'{metric}@{k}'
                if key in metrics_before[0]:
                    avg_before[key] = round(np.mean([x[key] for x in metrics_before]), 4)
        print(json.dumps(avg_before, indent=2))
        print()
        print('指標後:')
        avg_after = {}
        for k in [5, 10, 30, 50]:
            for metric in ['recall_all', 'recall_any', 'ndcg_any']:
                key = f'{metric}@{k}'
                if key in metrics_after[0]:
                    avg_after[key] = round(np.mean([x[key] for x in metrics_after]), 4)
        print(json.dumps(avg_after, indent=2))
        print()
        print('改進:')
        improvements = {}
        for key in avg_before:
            if key in avg_after:
                diff = avg_after[key] - avg_before[key]
                improvements[key] = f"{diff:+.4f} ({diff/avg_before[key]*100:+.2f}%)" if avg_before[key] > 0 else "N/A"
        print(json.dumps(improvements, indent=2))

    with open(out_file, 'w') as out_f:
        for entry in out_data:
            print(json.dumps(entry, ensure_ascii=False), file=out_f)
    print(f'\n結果已保存到: {out_file}')
    
    # 保存日誌
    log_file = out_file + '.log'
    with open(log_file, 'w') as f:
        json.dump(out_log, f, indent=2, ensure_ascii=False)
    print(f'處理日誌已保存到: {log_file}')

