# B 類深入分析：CoN 壓縮造成資訊遺失

**總案例數**: 90

---

## 📊 1. 按問題類型統計

### 壓縮受災區最常出現的問題類型

| 問題類型 | 數量 | 佔 B 類比例 | 初步解讀 |
|----------|------|-------------|----------|
| `temporal-reasoning` | 34 | 37.8% | 時間推理問題最容易受 CoN 影響 |
| `multi-session` | 26 | 28.9% | 多 session 資訊容易被壓縮遺失 |
| `single-session-user` | 10 | 11.1% | 需要進一步分析 |
| `knowledge-update` | 9 | 10.0% | 知識更新的變化資訊可能被遺失 |
| `single-session-assistant` | 7 | 7.8% | 需要進一步分析 |
| `single-session-preference` | 4 | 4.4% | 需要進一步分析 |

## 🔍 2. 按證據數量統計

| 證據數量 | 數量 | 佔 B 類比例 |
|----------|------|-------------|
| Single | 26 | 28.9% |
| 2 Evidence | 53 | 58.9% |
| 3 Evidence | 9 | 10.0% |
| 4 Evidence | 2 | 2.2% |

**觀察**: Single Evidence: 26 題 (28.9%), Multi Evidence: 64 題 (71.1%)

## 📝 3. CoN Notes 質量分析

### 3.1 Empty Notes 統計

| Empty Notes 比例 | 數量 | 佔比 |
|------------------|------|------|
| > 80% empty | 3 | 3.3% |
| 50-80% empty | 0 | 0.0% |
| < 50% empty | 7 | 7.8% |
| 0% empty | 73 | 81.1% |

### 3.2 資訊遺失模式

| 遺失類型 | 數量 | 說明 |
|----------|------|------|
| 數字資訊遺失 | 67 | CoN 沒有保留答案中的關鍵數字 |
| 關鍵詞完全不重疊 | 22 | CoN 提取的資訊與答案無關 |

## 🎯 4. 典型案例展示

### 4.1 temporal-reasoning (34 題)

#### 案例 1: `gpt4_2487a7cb`

**問題**: Which event did I attend first, the 'Effective Time Management' workshop or the 'Data Analysis using Python' webinar?

**正確答案**: 'Data Analysis using Python' webinar

**證據數量**: 2

**CoN 提取的 Notes** (2 個):

1. **[❌ Empty]** empty 

There is no mention of an \

2. **[⚠️ 無關鍵詞]** The user attended the \

**Empty Notes 比例**: 50.0%

**CoT 輸出** (正確):
```
To determine which event you attended first, let's extract relevant information from the chat history.

**Step 1:** Extract all mentions of events and their dates.
From Session 2, we have:
- "I'm trying to get more organized and stay on top of my tasks. Can you recommend any apps or tools that can h...
```

**CoN 輸出** (錯誤):
```
To answer this question, I will follow these steps:

**Step 1: Extract relevant information**

From Session 2, we know that the user attended the "Effective Time Management" workshop at the local community center last Saturday.

From Session 1, we know that the user mentioned attending a "Data Analy...
```

**分析**:

---

#### 案例 2: `0bb5a684`

**問題**: How many days before the team meeting I was preparing for did I attend the workshop on 'Effective Communication in the Workplace'?

**正確答案**: 7 days. 8 days (including the last day) is also acceptable.

**證據數量**: 2

**CoN 提取的 Notes** (1 個):

1. **[⚠️ 缺少數字]** The user attended the workshop on \

**Empty Notes 比例**: 0.0%

**CoT 輸出** (正確):
```
To answer this question, we need to extract relevant information from the chat history.

**Step 1:** Extract the date of the workshop mentioned in the chat history.
In Session 1, the user mentions attending a workshop on "Effective Communication in the Workplace" on January 10th.

**Step 2:** Identi...
```

**CoN 輸出** (錯誤):
```
To answer this question, we need to follow these steps:

1. Extract all relevant information from the chat history.
2. Reason over the extracted information to get the answer.

**Step 1: Extract relevant information**

From Session 1, we know:
- The user attended a workshop on "Effective Communicati...
```

**分析**:
- ⚠️ CoN 遺失了關鍵的數字資訊

---

#### 案例 3: `2a1811e2`

**問題**: How many days had passed between the Hindu festival of Holi and the Sunday mass at St. Mary's Church?

**正確答案**: 21 days. 22 days (including the last day) is also acceptable.

**證據數量**: 2

**CoN 提取的 Notes** (2 個):

1. **[⚠️ 缺少數字]** The user mentioned attending the Hindu festival of Holi on February 26th, but there is no mention of a Sunday mass at St. Mary's Church in the chat history.

However, we can extract some information t...

2. **[⚠️ 缺少數字]** To answer this question, I need to extract information about the dates mentioned in the chat history.

From the chat history, I can see that:

* The user mentioned attending a Sunday mass at St. Mary'...

**Empty Notes 比例**: 0.0%

**CoT 輸出** (正確):
```
To determine how many days had passed between the Hindu festival of Holi and the Sunday mass at St. Mary's Church, we need to extract the relevant information from the chat history.

**Step 1: Extract the dates**

From Session 1, we know that the user attended the Holi celebration on February 26th.
...
```

**CoN 輸出** (錯誤):
```
To answer this question, I will follow these steps:

**Step 1: Extract relevant information**

From Session 2, I can see that:

* The user mentioned attending a Sunday mass at St. Mary's Church on March 19th.
* Holi was celebrated on March 7th, 2023.

**Step 2: Reason over the information**

Since w...
```

**分析**:
- ⚠️ CoN 遺失了關鍵的數字資訊

---

### 4.2 multi-session (26 題)

#### 案例 1: `gpt4_f2262a51`

**問題**: How many different doctors did I visit?

**正確答案**: I visited three different doctors: a primary care physician, an ENT specialist, and a dermatologist.

**證據數量**: 3

**CoN 提取的 Notes** (3 個):

1. **[✅ 有資訊]** Based on the chat history, here are the extracted notes:

* The user visited Dr. Patel for a nasal spray prescription.
* The user also mentioned visiting Dr. Lee for a follow-up appointment and biopsy...

2. **[✅ 有資訊]** Based on the chat history, here are the extracted notes:

* The user visited Dr. Smith, their primary care physician.
* The user also visited an ENT specialist for a diagnosis of chronic sinusitis.

T...

3. **[✅ 有資訊]** Based on the chat history, it appears that the user visited at least two doctors:

1. Dr. Patel, an ENT specialist who diagnosed them with chronic sinusitis.
2. A primary care physician (not specified...

**Empty Notes 比例**: 0.0%

**CoT 輸出** (正確):
```
To answer this question, we need to extract all the relevant information from the chat history.

**Step 1:** Identify the names of the doctors mentioned in the chat history.
From the chat history, we can see that the following doctors were mentioned:
* Dr. Patel (ENT specialist)
* Dr. Lee (dermatolo...
```

**CoN 輸出** (錯誤):
```
To answer this question, I will follow the steps below:

**Step 1: Extract relevant information from all three history chats**

From Session 1:
* The user visited Dr. Patel for a nasal spray prescription.
* The user also mentioned visiting Dr. Lee for a follow-up appointment and biopsy on a suspicio...
```

**分析**:
- ⚠️ 需要整合 3 個證據，CoN 可能無法完整保留所有資訊

---

#### 案例 2: `dd2973ad`

**問題**: What time did I go to bed on the day before I had a doctor's appointment?

**正確答案**: 2 AM

**證據數量**: 2

**CoN 提取的 Notes** (2 個):

1. **[✅ 有資訊]** The user mentioned going to bed at 2 AM last Wednesday, which is likely referring to the day before they had a doctor's appointment. However, there is no specific mention of the time of their doctor's...

2. **[⚠️ 缺少數字]** Based on the chat history, I found the following information relevant to answering the question:

* The user mentioned that they had a doctor's appointment at 10 AM last Thursday.
* The session date o...

**Empty Notes 比例**: 0.0%

**CoT 輸出** (正確):
```
To answer this question, we need to extract relevant information from the chat history.

**Step 1: Extract relevant information**

From Session 2, we can see that you mentioned having a doctor's appointment at 10 AM on Thursday. We also know that you spent the rest of the day researching healthy rec...
```

**CoN 輸出** (錯誤):
```
To answer this question, I will follow these steps:

**Step 1: Extract relevant information from the chat history**

From Session 2, I found that:
* The user mentioned having a doctor's appointment at 10 AM last Thursday.
* The session date of the chat is 2023/05/26 (Fri) 06:08.

However, there is n...
```

**分析**:
- ⚠️ CoN 遺失了關鍵的數字資訊

---

#### 案例 3: `c4a1ceb8`

**問題**: How many different types of citrus fruits have I used in my cocktail recipes?

**正確答案**: 3

**證據數量**: 4

**CoN 提取的 Notes** (4 個):

1. **[⚠️ 缺少數字]** Based on the chat history, here are the extracted notes:

* The user has mentioned using orange peels and vodka to make their own orange bitters.
* In the Orange You Glad It's a Whiskey Sour recipe, t...

2. **[⚠️ 缺少數字]** Based on the chat history, here are the extracted notes:

* In the user's initial message, they mentioned serving a pitcher of Sangria made with Rioja wine and slices of orange and lemon.
* In the ass...

3. **[⚠️ 缺少數字]** Based on the chat history, here are the extracted notes:

* The user mentioned using lime juice in their Cucumber Gimlet recipe.
* The user also mentioned using grapefruit as a flavor combination idea...

4. **[⚠️ 缺少數字]** Based on the chat history, here are the extracted notes:

* The user mentioned using fresh lime juice in several cocktails.
* The user also mentioned using lemon wheels and twists as garnishes for the...

**Empty Notes 比例**: 0.0%

**CoT 輸出** (正確):
```
To answer the question, we need to extract all the relevant information from the chat history and reason over it.

**Step 1: Extract relevant information**

From the chat history, we can see that you've mentioned using various citrus fruits in your cocktail recipes. Specifically:

* In Session 1, yo...
```

**CoN 輸出** (錯誤):
```
To answer this question, I will extract relevant information from all four sessions and then reason over the information to get the final answer.

**Step 1: Extracting Relevant Information**

From Session 1:
* The user has mentioned using orange peels and vodka to make their own orange bitters.
* In...
```

**分析**:
- ⚠️ CoN 遺失了關鍵的數字資訊
- ⚠️ 需要整合 4 個證據，CoN 可能無法完整保留所有資訊

---

### 4.3 single-session-user (10 題)

#### 案例 1: `51a45a95`

**問題**: Where did I redeem a $5 coupon on coffee creamer?

**正確答案**: Target

**證據數量**: 1

**CoN 提取的 Notes** (1 個):

1. **[⚠️ 無關鍵詞]** **Extracted Note**

* The user redeemed a $5 coupon on coffee creamer last Sunday.
* The location where the coupon was redeemed is not explicitly mentioned, but it can be inferred that it was likely a...

**Empty Notes 比例**: 0.0%

**CoT 輸出** (正確):
```
To answer the question, I will follow these steps:

**Step 1: Extract relevant information**

From the chat history, I can see that the user mentioned redeeming a $5 coupon on coffee creamer in Session 2. The exact quote is:
"I actually redeemed a $5 coupon on coffee creamer last Sunday, which was a...
```

**CoN 輸出** (錯誤):
```
To answer the question, I will follow these steps:

**Step 1: Extract relevant information**

From Session 1, I can extract the following relevant information:
* The user redeemed a $5 coupon on coffee creamer.
* The location where the coupon was redeemed is not explicitly mentioned.

However, there...
```

**分析**:

---

#### 案例 2: `66f24dbb`

**問題**: What did I buy for my sister's birthday gift?

**正確答案**: a yellow dress

**證據數量**: 1

**CoN 提取的 Notes** (1 個):

1. **[✅ 有資訊]** **Extracted Note**

* Occasion: Sister's Birthday
* Gift(s):
\t+ Yellow dress
\t+ Pair of earrings (matching the dress)

This information is relevant to answering the user's question about what they b...

**Empty Notes 比例**: 0.0%

**CoT 輸出** (正確):
```
To answer this question, I will follow these steps:

**Step 1: Extract relevant information**

From the chat history, I can see that the user mentioned buying a gift for their sister's birthday. The relevant conversation is from Session 1.

**Step 2: Identify specific details about the gift**

In Se...
```

**CoN 輸出** (錯誤):
```
To answer the question, I will follow these steps:

**Step 1: Extract relevant information**

From Session 1, I can extract the following relevant information:
* Occasion: Sister's Birthday
* Gift(s):
	+ Yellow dress
	+ Pair of earrings (matching the dress)

**Step 2: Reason over the extracted infor...
```

**分析**:

---

#### 案例 3: `ad7109d1`

**問題**: What speed is my new internet plan?

**正確答案**: 500 Mbps

**證據數量**: 1

**CoN 提取的 Notes** (0 個):

**Empty Notes 比例**: 0.0%

**CoT 輸出** (正確):
```
To answer the question, let's extract all the relevant information from the chat history:

1. The user mentioned that they upgraded to a 500 Mbps internet plan about three weeks ago.
2. They also mentioned that their internet speed has been really good lately, especially when streaming movies on Net...
```

**CoN 輸出** (錯誤):
```
To answer the question, I will follow these steps:

1. Extract all relevant information from the chat history.
2. Reason over the extracted information to get an answer.

However, since there is no relevant information in this chat session, I will conclude that there is not enough information to pro...
```

**分析**:

---

## 💡 5. 關鍵發現與建議

### 5.1 關鍵發現

1. **最受 CoN 影響的問題類型**: `temporal-reasoning` (34 題，佔 37.8%)
2. **CoN 提取失敗率高**: 3 題 (3.3%) 的 notes 超過 80% 是 empty
3. **數字資訊容易遺失**: 67 個案例中 CoN 沒有保留關鍵數字
4. **多證據問題更容易受影響**: 64 題 (71.1%) 需要多個證據

### 5.2 CoN 的主要問題

1. **過度壓縮**: CoN 經常輸出 "empty"，表示它認為沒有相關資訊，但實際上證據中有答案
2. **數字遺失**: CoN 在提取數字資訊時容易遺失或改變數字
3. **時間推理困難**: 對於需要時間推理的問題，CoN 難以保留完整的時間線資訊
4. **多證據整合失敗**: 當需要整合多個證據時，CoN 容易遺失部分資訊

### 5.3 建議

1. **避免對時間推理問題使用 CoN**: `temporal-reasoning` 類型最容易受影響
2. **改進 CoN 的 prompt**: 明確要求保留數字、時間等關鍵資訊
3. **對多證據問題使用更長的 notes**: 允許 CoN 生成更詳細的摘要
4. **混合策略**: 對簡單問題使用 CoN，對複雜問題使用完整文本

