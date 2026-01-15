import numpy as np


def dcg(relevances, k):
    """Discounted Cumulative Gain at k."""
    relevances = np.asfarray(relevances)[:k]
    if relevances.size:
        return relevances[0] + np.sum(relevances[1:] / np.log2(np.arange(2, relevances.size + 1)))
    return 0.


def ndcg(rankings, correct_docs, corpus_ids, k=10):
    """Normalized Discounted Cumulative Gain at k."""
    relevances = [1 if doc_id in correct_docs else 0 for doc_id in corpus_ids]
    sorted_relevances = [relevances[idx] for idx in rankings[:k]]
    ideal_relevance = sorted(relevances, reverse=True)
    ideal_dcg = dcg(ideal_relevance, k)
    actual_dcg = dcg(sorted_relevances, k)
    if ideal_dcg == 0:
        return 0.
    return actual_dcg / ideal_dcg


def evaluate_retrieval(rankings, correct_docs, corpus_ids, k=10):
    # 如果沒有正確答案文檔，則 recall 應該為 0（而不是依賴 all([])=True 的默認行為）
    if not correct_docs:
        return 0.0, 0.0, 0.0
    
    recalled_docs = set(corpus_ids[idx] for idx in rankings[:k])
    recall_any = float(any(doc in recalled_docs for doc in correct_docs))
    recall_all = float(all(doc in recalled_docs for doc in correct_docs))
    ndcg_score = ndcg(rankings, correct_docs, corpus_ids, k)
    return recall_any, recall_all, ndcg_score


def evaluate_retrieval_turn2session(rankings, correct_docs, corpus_ids, k=10):
    # convert turn-level labels/results into session-level and then evaluate
    def strip_turn_id(docid):
        return '_'.join(docid.split('_')[:-1])
    correct_docs = list(set([strip_turn_id(x) for x in correct_docs]))

    # revise k to handle document-level retrieval
    corpus_ids = [strip_turn_id(x) for x in corpus_ids]
    effective_k = k
    unique_docids = set(corpus_ids[idx] for idx in rankings[:effective_k])
    while effective_k <= len(corpus_ids) and len(unique_docids) < k:
        effective_k += 1
        unique_docids = set(corpus_ids[idx] for idx in rankings[:effective_k])

    return evaluate_retrieval(rankings, correct_docs, corpus_ids, k=effective_k)


def evaluate_retrieval_session_normalized(rankings, correct_docs, corpus_ids, answer_session_ids, k=10):
    """
    評估 session 粒度檢索，清理 answer_/noans_ 前綴後再比較
    
    這個函數解決了索引邏輯可能將 answer_ session 轉為 noans_ 的問題。
    通過清理前綴後再比較，可以正確計算 recall。
    
    Args:
        rankings: 檢索結果的排名列表
        correct_docs: 包含 "answer" 的 corpus_id 列表（原始邏輯）
        corpus_ids: 所有 corpus_id 列表
        answer_session_ids: 答案 session IDs（來自原始數據，可能包含 answer_ 前綴）
        k: Top-K 值
    
    Returns:
        recall_any, recall_all, ndcg_score
    """
    # 如果沒有正確答案文檔，則 recall 應該為 0
    if not correct_docs and not answer_session_ids:
        return 0.0, 0.0, 0.0
    
    # 清理前綴函數：移除 answer_ 或 noans_ 前綴
    def normalize_session_id(session_id):
        """清理 session ID 前綴，統一格式"""
        if session_id.startswith('answer_'):
            return session_id.replace('answer_', '')
        elif session_id.startswith('noans_'):
            return session_id.replace('noans_', '')
        else:
            return session_id
    
    # 從 answer_session_ids 構建正確答案集合（清理前綴後）
    # 這是 ground truth，應該匹配 corpus_ids 中清理前綴後的版本
    normalized_answer_sessions = set([normalize_session_id(sid) for sid in answer_session_ids])
    
    # 清理 corpus_ids 的前綴
    normalized_corpus_ids = [normalize_session_id(cid) for cid in corpus_ids]
    
    # 找出哪些 corpus_ids 對應答案 session（清理前綴後匹配）
    normalized_correct_docs = set()
    for i, norm_cid in enumerate(normalized_corpus_ids):
        if norm_cid in normalized_answer_sessions:
            normalized_correct_docs.add(corpus_ids[i])  # 使用原始 corpus_id
    
    if not normalized_correct_docs:
        return 0.0, 0.0, 0.0
    
    # 計算 recall
    recalled_docs = set(corpus_ids[idx] for idx in rankings[:k])
    recall_any = float(any(doc in recalled_docs for doc in normalized_correct_docs))
    recall_all = float(all(doc in recalled_docs for doc in normalized_correct_docs))
    
    # 計算 NDCG（使用 normalized_correct_docs）
    relevances = [1 if doc_id in normalized_correct_docs else 0 for doc_id in corpus_ids]
    sorted_relevances = [relevances[idx] for idx in rankings[:k]]
    ideal_relevance = sorted(relevances, reverse=True)
    ideal_dcg = dcg(ideal_relevance, k)
    actual_dcg = dcg(sorted_relevances, k)
    if ideal_dcg == 0:
        ndcg_score = 0.0
    else:
        ndcg_score = actual_dcg / ideal_dcg
    
    return recall_any, recall_all, ndcg_score

