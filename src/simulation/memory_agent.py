"""
MemoryAgent: 
記憶體代理的抽象介面，以及具體實作（NaiveRAG, LME_SOTA）
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Tuple
import json
import time
import numpy as np
import openai
import backoff
from openai import OpenAI
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity


class MemoryAgent(ABC):
    """
    記憶體代理的抽象基類
    
    定義了兩個核心方法：
    - observe(): 接收並存儲一個 Session
    - answer(): 根據記憶回答問題
    """
    
    def __init__(self, method_name: str):
        """
        初始化記憶體代理
        
        Args:
            method_name: 方法名稱（例如 "NaiveRAG", "LME_SOTA"）
        """
        self.method_name = method_name
        self.memory_store = []  # 記憶存儲
        self.total_sessions_observed = 0
    
    @abstractmethod
    def observe(self, session_content: List[Dict[str, str]], session_id: str, session_date: str) -> Tuple[float, int]:
        """
        接收並處理一個 Session (Adaptation / 寫入)
        
        Args:
            session_content: Session 的對話內容
            session_id: Session ID
            session_date: Session 日期
            
        Returns:
            Tuple[float, int]: (latency_seconds, tokens_used)
        """
        pass
    
    @abstractmethod
    def answer(self, question: str, question_date: str, top_k: int = 5) -> Tuple[str, float, int]:
        """
        根據記憶回答問題 (Inference / 檢索+生成)
        
        Args:
            question: 問題內容
            question_date: 問題日期
            top_k: 檢索的 Top-K 數量
            
        Returns:
            Tuple[str, float, int]: (answer, latency_seconds, tokens_used)
        """
        pass
    
    def reset(self):
        """重置記憶（處理新問題時呼叫）"""
        self.memory_store = []
        self.total_sessions_observed = 0


class NaiveRAG(MemoryAgent):
    """
    Baseline A: Naive RAG
    
    - observe(): 將 Session 切塊 -> Embedding -> 存入 List
    - answer(): Cosine Similarity 檢索 -> 生成
    """
    
    def __init__(
        self,
        embedding_model_name: str = "all-MiniLM-L6-v2",
        llm_api_key: str = None,
        llm_base_url: str = None,
        llm_model_name: str = "gpt-4o-mini",
        chunk_by: str = "session"  # "session" or "turn"
    ):
        """
        初始化 NaiveRAG
        
        Args:
            embedding_model_name: Sentence Transformer 模型名稱
            llm_api_key: LLM API Key
            llm_base_url: LLM Base URL
            llm_model_name: LLM 模型名稱
            chunk_by: 切塊粒度 ("session" 或 "turn")
        """
        super().__init__("NaiveRAG")
        
        print(f"初始化 NaiveRAG (Embedding: {embedding_model_name}, LLM: {llm_model_name})")
        
        # Embedding 模型
        self.embedding_model = SentenceTransformer(embedding_model_name)
        
        # LLM Client
        self.llm_client = OpenAI(
            api_key=llm_api_key if llm_api_key else "empty",
            base_url=llm_base_url if llm_base_url else "http://localhost:8001/v1"
        )
        self.llm_model_name = llm_model_name
        
        # 配置
        self.chunk_by = chunk_by
        
        # 記憶存儲：List of (text, embedding, session_id, session_date)
        self.memory_store: List[Tuple[str, np.ndarray, str, str]] = []
    
    def _session_to_text(self, session_content: List[Dict[str, str]]) -> str:
        """將 Session 轉換為文字"""
        lines = []
        for turn in session_content:
            lines.append(f"{turn['role']}: {turn['content']}")
        return "\n".join(lines)
    
    def observe(self, session_content: List[Dict[str, str]], session_id: str, session_date: str) -> Tuple[float, int]:
        """
        將 Session 切塊、Embedding、存入記憶
        
        Returns:
            (latency, tokens): 處理時間和使用的 token 數（Embedding 不計 token）
        """
        start_time = time.time()
        
        if self.chunk_by == "session":
            # 整個 Session 作為一個 chunk
            text = self._session_to_text(session_content)
            embedding = self.embedding_model.encode(text, convert_to_numpy=True)
            self.memory_store.append((text, embedding, session_id, session_date))
            chunks_added = 1
        
        elif self.chunk_by == "turn":
            # 每個 Turn 作為一個 chunk
            for i, turn in enumerate(session_content):
                text = f"{turn['role']}: {turn['content']}"
                embedding = self.embedding_model.encode(text, convert_to_numpy=True)
                turn_id = f"{session_id}_turn{i+1}"
                self.memory_store.append((text, embedding, turn_id, session_date))
            chunks_added = len(session_content)
        
        else:
            raise ValueError(f"Unknown chunk_by: {self.chunk_by}")
        
        latency = time.time() - start_time
        tokens = 0  # Embedding 不計算 token（可以根據實際情況估算）
        
        self.total_sessions_observed += 1
        
        return latency, tokens
    
    def answer(self, question: str, question_date: str, top_k: int = 5) -> Tuple[str, float, int]:
        """
        檢索 + 生成答案
        
        Returns:
            (answer, latency, tokens)
        """
        start_time = time.time()
        
        # 1. Embedding query
        query_embedding = self.embedding_model.encode(question, convert_to_numpy=True)
        
        # 2. 計算相似度並檢索 Top-K
        if not self.memory_store:
            # 沒有記憶
            answer = "I don't have any relevant information to answer this question."
            latency = time.time() - start_time
            return answer, latency, 0
        
        # 提取所有 embeddings
        corpus_embeddings = np.array([item[1] for item in self.memory_store])
        query_embedding_2d = query_embedding.reshape(1, -1)
        
        # 計算相似度
        similarities = cosine_similarity(query_embedding_2d, corpus_embeddings)[0]
        
        # 取 Top-K
        top_indices = np.argsort(similarities)[::-1][:top_k]
        
        retrieved_chunks = []
        for idx in top_indices:
            text, _, chunk_id, chunk_date = self.memory_store[idx]
            retrieved_chunks.append({
                'text': text,
                'chunk_id': chunk_id,
                'date': chunk_date,
                'similarity': float(similarities[idx])
            })
        
        # 3. 構建 Prompt
        context_lines = []
        for i, chunk in enumerate(retrieved_chunks, 1):
            context_lines.append(f"[{i}] Date: {chunk['date']}\n{chunk['text']}")
        
        context_str = "\n\n".join(context_lines)
        
        prompt = f"""I will give you several history chats between you and a user. Please answer the question based on the relevant chat history.

History Chats:

{context_str}

Current Date: {question_date}
Question: {question}
Answer:"""
        
        # 4. 呼叫 LLM
        messages = [{"role": "user", "content": prompt}]
        
        try:
            completion = self._chat_with_backoff(
                model=self.llm_model_name,
                messages=messages,
                temperature=0,
                max_tokens=500
            )
            
            answer = completion.choices[0].message.content.strip()
            tokens_used = completion.usage.total_tokens
        
        except Exception as e:
            print(f"LLM 呼叫失敗: {e}")
            answer = f"Error: {e}"
            tokens_used = 0
        
        latency = time.time() - start_time
        
        return answer, latency, tokens_used
    
    @backoff.on_exception(backoff.constant, (openai.RateLimitError,), interval=5, max_tries=3)
    def _chat_with_backoff(self, **kwargs):
        """帶有 backoff 的 LLM 呼叫"""
        return self.llm_client.chat.completions.create(**kwargs)


class LME_SOTA(MemoryAgent):
    """
    Baseline B: LME SOTA (User Fact Extraction)
    
    - observe(): 使用 LLM 提取 Fact -> 存入
    - answer(): 根據 Fact 檢索 -> 生成
    """
    
    def __init__(
        self,
        embedding_model_name: str = "all-MiniLM-L6-v2",
        llm_api_key: str = None,
        llm_base_url: str = None,
        llm_model_name: str = "gpt-4o-mini",
        use_icl: bool = True  # 是否使用 In-Context Learning
    ):
        """
        初始化 LME_SOTA
        
        Args:
            embedding_model_name: Sentence Transformer 模型名稱
            llm_api_key: LLM API Key
            llm_base_url: LLM Base URL
            llm_model_name: LLM 模型名稱
            use_icl: 是否使用 ICL（In-Context Learning）
        """
        super().__init__("LME_SOTA")
        
        print(f"初始化 LME_SOTA (Embedding: {embedding_model_name}, LLM: {llm_model_name}, ICL: {use_icl})")
        
        # Embedding 模型
        self.embedding_model = SentenceTransformer(embedding_model_name)
        
        # LLM Client
        self.llm_client = OpenAI(
            api_key=llm_api_key if llm_api_key else "empty",
            base_url=llm_base_url if llm_base_url else "http://localhost:8001/v1"
        )
        self.llm_model_name = llm_model_name
        self.use_icl = use_icl
        
        # 記憶存儲：List of (fact_text, embedding, session_id, session_date)
        self.memory_store: List[Tuple[str, np.ndarray, str, str]] = []
    
    def _extract_facts(self, session_content: List[Dict[str, str]]) -> List[str]:
        """
        使用 LLM 提取 User Facts
        
        Args:
            session_content: Session 對話內容
            
        Returns:
            List[str]: 提取的 facts
        """
        # System Prompt (來自 batch_expansion_session_userfact.py)
        system_prompt = "You will be given a list of messages from a human user to an AI assistant. Extract all the personal information, life events, experience, and preferences related to the user. Make sure you include all details such as life events, personal experience, preferences, specific numbers, locations, or dates. State each piece of information in a simple sentence. Put these sentences in a json list, each element being a standalone personal fact about the user. Minimize the coreference across the facts, e.g., replace pronouns with actual entities. If there is no specific events, personal information, or preference mentioned, just generate an empty list."
        
        # User Prompt
        dialogue_string = ""
        for turn in session_content:
            if turn['role'] == 'user':
                dialogue_string += f"\n{turn['role']}：{turn['content']}"
        
        user_prompt = f"Human user messages:\n{dialogue_string}\n\nPersonal facts about the user (a list of strings in json format; do not generate anything else):"
        
        # 構建 Messages
        if not self.use_icl:
            # Zero-shot
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
        else:
            # ICL with examples (簡化版，只放 2 個例子)
            messages = [{"role": "system", "content": system_prompt}]
            
            # Example 1
            example1_input = "\nuser：Could you explain the process of optimizing a website for search engines?\nuser：Do you have any tips for creating high-quality content that can attract more traffic?\nuser：These tips are very helpful. Is there a specific length or format that works best for creating content?\nuser：That makes sense! I'm also curious, how important is it to update old content on my website? Is it worth the effort?"
            example1_output = json.dumps(['The user is interested in optimizing their website.'])
            
            messages.append({"role": "user", "content": f"Human user messages:\n{example1_input}\n\nPersonal facts about the user (a list of strings in json format; do not generate anything else):"})
            messages.append({"role": "assistant", "content": example1_output})
            
            # Example 2
            example2_input = "\nuser：What notable religious sites can visitors explore in Udine?\nuser：Wow, there are so many beautiful churches in Udine! Which one would you recommend I visit first?\nuser：I think I'll start with Udine Cathedral since I'm interested in its artwork. Do you know which artist's work I should look out for?\nuser：That sounds amazing! I can't wait to see those frescoes and paintings in Udine Cathedral. Do you know if there are any guided tours available?"
            example2_output = json.dumps([])
            
            messages.append({"role": "user", "content": f"Human user messages:\n{example2_input}\n\nPersonal facts about the user (a list of strings in json format; do not generate anything else):"})
            messages.append({"role": "assistant", "content": example2_output})
            
            # Actual query
            messages.append({"role": "user", "content": user_prompt})
        
        # 呼叫 LLM
        try:
            completion = self._chat_with_backoff(
                model=self.llm_model_name,
                messages=messages,
                temperature=0,
                max_tokens=2000
            )
            
            output_string = completion.choices[0].message.content.strip()
            # 清理輸出
            output_string = output_string.replace('```json', '').replace('```', '').strip()
            
            facts = json.loads(output_string)
            
            if not isinstance(facts, list):
                facts = []
            
            return facts
        
        except Exception as e:
            print(f"Fact extraction 失敗: {e}")
            return []
    
    def observe(self, session_content: List[Dict[str, str]], session_id: str, session_date: str) -> Tuple[float, int]:
        """
        提取 Facts 並存入記憶
        
        Returns:
            (latency, tokens)
        """
        start_time = time.time()
        
        # 1. 提取 Facts
        facts = self._extract_facts(session_content)
        
        # 2. 為每個 Fact 計算 Embedding 並存入
        tokens_used = 0
        for i, fact in enumerate(facts):
            embedding = self.embedding_model.encode(fact, convert_to_numpy=True)
            fact_id = f"{session_id}_fact{i+1}"
            self.memory_store.append((fact, embedding, fact_id, session_date))
        
        # 估算 token 使用（可以從 LLM response 中獲取）
        # 這裡簡化為估算
        tokens_used = len(json.dumps(session_content)) // 4  # 粗略估算
        
        latency = time.time() - start_time
        self.total_sessions_observed += 1
        
        return latency, tokens_used
    
    def answer(self, question: str, question_date: str, top_k: int = 5) -> Tuple[str, float, int]:
        """
        檢索 Facts + 生成答案
        
        Returns:
            (answer, latency, tokens)
        """
        start_time = time.time()
        
        # 1. Embedding query
        query_embedding = self.embedding_model.encode(question, convert_to_numpy=True)
        
        # 2. 檢索 Top-K Facts
        if not self.memory_store:
            answer = "I don't have any relevant information to answer this question."
            latency = time.time() - start_time
            return answer, latency, 0
        
        # 提取所有 embeddings
        corpus_embeddings = np.array([item[1] for item in self.memory_store])
        query_embedding_2d = query_embedding.reshape(1, -1)
        
        # 計算相似度
        similarities = cosine_similarity(query_embedding_2d, corpus_embeddings)[0]
        
        # 取 Top-K
        top_indices = np.argsort(similarities)[::-1][:top_k]
        
        retrieved_facts = []
        for idx in top_indices:
            fact_text, _, fact_id, fact_date = self.memory_store[idx]
            retrieved_facts.append({
                'fact': fact_text,
                'fact_id': fact_id,
                'date': fact_date,
                'similarity': float(similarities[idx])
            })
        
        # 3. 構建 Prompt
        facts_lines = []
        for i, item in enumerate(retrieved_facts, 1):
            facts_lines.append(f"[{i}] {item['fact']}")
        
        facts_str = "\n".join(facts_lines)
        
        prompt = f"""I will give you several facts extracted from history chats between you and a user. Please answer the question based on the relevant facts.

Relevant Facts:

{facts_str}

Current Date: {question_date}
Question: {question}
Answer:"""
        
        # 4. 呼叫 LLM
        messages = [{"role": "user", "content": prompt}]
        
        try:
            completion = self._chat_with_backoff(
                model=self.llm_model_name,
                messages=messages,
                temperature=0,
                max_tokens=500
            )
            
            answer = completion.choices[0].message.content.strip()
            tokens_used = completion.usage.total_tokens
        
        except Exception as e:
            print(f"LLM 呼叫失敗: {e}")
            answer = f"Error: {e}"
            tokens_used = 0
        
        latency = time.time() - start_time
        
        return answer, latency, tokens_used
    
    @backoff.on_exception(backoff.constant, (openai.RateLimitError,), interval=5, max_tries=3)
    def _chat_with_backoff(self, **kwargs):
        """帶有 backoff 的 LLM 呼叫"""
        return self.llm_client.chat.completions.create(**kwargs)


if __name__ == '__main__':
    # 測試範例
    print("=== MemoryAgent 測試 ===\n")
    
    # 測試資料
    test_session = [
        {"role": "user", "content": "I live in San Francisco."},
        {"role": "assistant", "content": "That's great! San Francisco is a beautiful city."},
        {"role": "user", "content": "I work as a software engineer at Google."},
        {"role": "assistant", "content": "Interesting! What kind of projects do you work on?"}
    ]
    
    test_question = "Where do I live?"
    
    # 測試 NaiveRAG
    print("=== 測試 NaiveRAG ===")
    naive_rag = NaiveRAG(chunk_by="session")
    
    latency, tokens = naive_rag.observe(test_session, "session_1", "2023/01/01")
    print(f"Observe: latency={latency:.2f}s, tokens={tokens}")
    
    answer, latency, tokens = naive_rag.answer(test_question, "2023/01/02")
    print(f"Answer: {answer}")
    print(f"Inference: latency={latency:.2f}s, tokens={tokens}")
    
    print("\n=== 測試 LME_SOTA ===")
    lme_sota = LME_SOTA(use_icl=False)
    
    latency, tokens = lme_sota.observe(test_session, "session_1", "2023/01/01")
    print(f"Observe: latency={latency:.2f}s, tokens={tokens}")
    print(f"Extracted {len(lme_sota.memory_store)} facts")
    
    answer, latency, tokens = lme_sota.answer(test_question, "2023/01/02")
    print(f"Answer: {answer}")
    print(f"Inference: latency={latency:.2f}s, tokens={tokens}")


