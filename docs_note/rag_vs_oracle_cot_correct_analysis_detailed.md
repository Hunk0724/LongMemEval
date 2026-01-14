# RAG 表現分析（以 Oracle CoT 答對題目為基準 - 詳細版）

## 分析說明

本分析以 **Oracle CoT 答對的題目**為基準，檢視 RAG Turn 和 Session 在這些題目上的表現。

### 分類定義

1. **Easy Wins** (綠色): Turn 對 且 Session 對 - 兩個都能解，隨便選
2. **Fragmentation Gap** (藍色): Turn 錯 但 Session 對 - 需要大顆粒，Session 勝
3. **Noise Gap** (紅色): Session 錯 但 Turn 對 - 需要小顆粒去噪，Turn 勝
4. **Hard Retrieval: Understanding Gap** (橙色): Turn 錯 且 Session 錯，但至少一個檢索到證據 - 有檢索到但理解不足
5. **Hard Retrieval: Retrieval Failure** (灰色): Turn 錯 且 Session 錯，且都沒檢索到證據 - 真的沒檢索到

---

## 統計表格

| Question Type | Total | Easy Wins | Fragmentation Gap | Noise Gap | Understanding Gap | Retrieval Failure |
|---------------|-------|-----------|-------------------|-----------|-------------------|-------------------|
| `knowledge-update` | 56 | 38 | 4 | 7 | 7 | 0 |
| `multi-session` | 60 | 23 | 13 | 9 | 15 | 0 |
| `single-session-assistant` | 55 | 37 | 11 | 4 | 3 | 0 |
| `single-session-preference` | 14 | 6 | 0 | 1 | 7 | 0 |
| `single-session-user` | 62 | 52 | 1 | 7 | 2 | 0 |
| `temporal-reasoning` | 70 | 21 | 12 | 10 | 27 | 0 |

---

## 視覺化圖表

![RAG vs Oracle CoT Correct Detailed](rag_vs_oracle_cot_correct_stacked_detailed.png)

## 關鍵發現

### 整體統計

- **總題數** (Oracle CoT 答對): 317
- **Easy Wins**: 177 (55.8%)
- **Fragmentation Gap**: 41 (12.9%)
- **Noise Gap**: 38 (12.0%)
- **Hard Retrieval: Understanding Gap**: 61 (19.2%)
- **Hard Retrieval: Retrieval Failure**: 0 (0.0%)

### Hard Retrieval 細分

- **總 Hard Retrieval 題數**: 61
- **理解不足** (有檢索到): 61 (100.0%)
- **檢索失敗** (沒檢索到): 0 (0.0%)

## 詳細題目列表

### 1. Easy Wins (Turn ✓ Session ✓)

#### knowledge-update (38 題)

06db6396, 08e075c7, 0ddfec37_abs, 0f05491a, 18bc8abd, 2133c1b5, 2698e78f, 2698e78f_abs, 26bdc477, 42ec0761, 45dc21b6, 5831f84d, 5a4f22c0, 5c40ec5b, 603deb26, 6a1eabeb, 6a27ffc2, 6aeb4375, 71315a70, 7a87bd0c, 7e974930, 89941a93, 89941a94, 8fb83627, 945e3d21, affe2881, c4ea545c, c6853660, cc5ded98, ce6d2d27, cf22b7bf, d7c942c3, db467c8c, dfde3500, e493bb7c, e61a7584, eace081b, f685340e_abs

#### multi-session (23 題)

099778bb, 10d9b85a, 1f2b8d4f, 4bc144e2, 60036106, 60bf93ed_abs, 6456829e_abs, 681a1674, 6cb6f249, 720133ac, 7405e8b1, 77eafa52, 80ec1f4f_abs, 87f22b4a, a96c20ee, a96c20ee_abs, ba358f49_abs, dd2973ad, e56a43b9, e5ba910e_abs, edced276_abs, eeda8a6d_abs, gpt4_372c3eed_abs

#### single-session-assistant (37 題)

0e5e2d1a, 1568498a, 16c90bf4, 18dcd5a5, 1b9b7252, 1d4da289, 1de5cff2, 28bcfaac, 352ab8bd, 3e321797, 41275add, 488d3006, 4c36ccef, 51b23612, 58470ed2, 65240037, 70b3e69b, 7a8d0b71, 7e00a6cb, 89527b6b, 8aef76bc, 8b9d4367, 8cf51dda, a40e080f, ac031881, b759caee, c4f10528, c8f1aeed, cc539528, d596882b, dc439ea3, e3fc4d6e, e48988bc, e8a79c70, f523d9fe, fca762bc, fea54f57

#### single-session-preference (6 題)

06f04340, 195a1a1b, 1a1907b4, 1d4e3b97, 505af2f5, b0479f84

#### single-session-user (52 題)

001be529, 0862e8bf, 0862e8bf_abs, 15745da0, 15745da0_abs, 19b5f2b3_abs, 1e043500, 1faac195, 21436231, 25e5aa4f, 29f2956b, 29f2956b_abs, 311778f1, 36580ce8, 3b6f954b, 3d86fd0a, 4100d0a0, 4fd1909e, 545bd2b5, 577d4d32, 58bf7951, 60d45044, 66f24dbb, 6ade9755, 6b168ec8, 6f9b354f, 726462e0, 7527f7e2, 75499fd8, 76d63226, 853b0a1d, 8550ddae, 86b68151, 8e9d538c, 8ebdbe50, 94f70d80, 95bcc1c8, a06e4cfe, bc8a6e93, bc8a6e93_abs, c19f7a0b, c5e8278d, c8c3f81d, c960da58, caf9ead2, ccb36322, d52b4f67, e47becba, f4f1d8a4, f4f1d8a4_abs, f8c5f88b, faba32e5

#### temporal-reasoning (21 題)

71017276, 8c18457d, 982b5123_abs, a3045048, gpt4_1a1dc16d, gpt4_2d58bcd6, gpt4_468eb063, gpt4_468eb064, gpt4_5dcc0aab, gpt4_68e94288, gpt4_6dc9b45b, gpt4_7ddcf75f, gpt4_8279ba02, gpt4_8279ba03, gpt4_85da3956, gpt4_8c8961ae, gpt4_93159ced_abs, gpt4_9a159967, gpt4_b5700ca0, gpt4_b5700ca9, gpt4_ec93e27f

### 2. Fragmentation Gap (Turn ✗ Session ✓)

**說明**: Turn 答錯但 Session 答對，表示需要大顆粒（Session 級別）才能正確回答。

#### knowledge-update (4 題)

22d2cb42, 3ba21379, 4d6b87c8, 6071bd76

#### multi-session (13 題)

0ea62687, 2311e44b, 3c1045c8, 3fe836c9, 8979f9ec, 8cf4d046, 9aaed6a3, a3332713, bc149d6b, c4a1ceb8, d3ab962e, d6062bb9, gpt4_d12ceb0e

#### single-session-assistant (11 題)

3249768e, 4baee567, 561fabcd, 5809eb10, 7161e7e2, 71a3fd6b, 8464fc84, c7cf7dfd, ceb54acb, e9327a54, eaca4986

#### single-session-user (1 題)

5d3d2817

#### temporal-reasoning (12 題)

2ebe6c92, 4dfccbf8, 9a707b82, b46e15ed, gpt4_2312f94c, gpt4_385a5000, gpt4_5438fa52, gpt4_93f6379c, gpt4_af6db32f, gpt4_b0863698, gpt4_d31cdae3, gpt4_e061b84g

### 3. Noise Gap (Turn ✓ Session ✗)

**說明**: Session 答錯但 Turn 答對，表示需要小顆粒（Turn 級別）去噪才能正確回答。

#### knowledge-update (7 題)

01493427, 0977f2af, 0ddfec37, 1cea1afa, 2133c1b5_abs, 4b24c848, a1eacc2a

#### multi-session (9 題)

00ca467f, 1192316e, 157a136e, 46a3abf7, 88432d0a_abs, bb7c3b45, e831120c, ef66a6e5, gpt4_f2262a51

#### single-session-assistant (4 題)

4388e9dd, 6222b6eb, 6ae235be, e982271f

#### single-session-preference (1 題)

07b6f563

#### single-session-user (7 題)

51a45a95, 8a137a7f, ad7109d1, b320f3f8, b86304ba, dccbc061, ec81a493

#### temporal-reasoning (10 題)

2a1811e2, af082822, b46e15ee, b9cfe692, d01c6aa8, dcfa8644, gpt4_4929293a, gpt4_65aabe59, gpt4_f420262d, gpt4_f49edff3

### 4. Hard Retrieval: Understanding Gap (Turn ✗ Session ✗, 但至少一個檢索到證據)

**說明**: 兩個都答錯，但至少一個檢索到證據，表示問題在於理解/推理能力不足。

#### knowledge-update (7 題)

- `031748ae`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `07741c44`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `10e09553`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `59524333`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `618f13b2`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `9bbe84a2`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `e66b632c`: Turn檢索到(rank=1), Session檢索到(rank=1)

#### multi-session (15 題)

- `0100672e`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `27016adc`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `2ce6a0f2`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `36b9f61e`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `4adc0475`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `4f54b7c9`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `5025383b`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `61f8c8f8`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `92a0aa75`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `a346bb18`: Turn檢索到(rank=2), Session檢索到(rank=1)
- `a4996e51`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `b3c15d39`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `c18a7dc8`: Turn檢索到(rank=4), Session檢索到(rank=2)
- `f35224e0`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `gpt4_2f91af09`: Turn檢索到(rank=1), Session檢索到(rank=1)

#### single-session-assistant (3 題)

- `1903aded`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `2bf43736`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `8752c811`: Turn檢索到(rank=1), Session檢索到(rank=1)

#### single-session-preference (7 題)

- `32260d93`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `38146c39`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `54026fce`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `75832dbd`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `8a2466db`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `a89d7624`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `d24813b1`: Turn檢索到(rank=1), Session檢索到(rank=1)

#### single-session-user (2 題)

- `86f00804`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `e01b8e2f`: Turn檢索到(rank=1), Session檢索到(rank=2)

#### temporal-reasoning (27 題)

- `0bb5a684`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `0bc8ad92`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `0db4c65d`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `2ebe6c90`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `5e1b23de`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `6613b389`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `6e984301`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `bcbe585f`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `e4e14d04`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `gpt4_1d4ab0c9`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `gpt4_1e4a8aeb`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `gpt4_21adecb5`: Turn檢索到(rank=3), Session檢索到(rank=13)
- `gpt4_2487a7cb`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `gpt4_4ef30696`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `gpt4_59149c77`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `gpt4_68e94287`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `gpt4_6ed717ea`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `gpt4_74aed68e`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `gpt4_78cf46a3`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `gpt4_7a0daae1`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `gpt4_7ca326fa`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `gpt4_8e165409`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `gpt4_98f46fc6`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `gpt4_b4a80587`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `gpt4_e072b769`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `gpt4_fa19884c`: Turn檢索到(rank=1), Session檢索到(rank=1)
- `gpt4_fe651585`: Turn檢索到(rank=1), Session檢索到(rank=1)

### 5. Hard Retrieval: Retrieval Failure (Turn ✗ Session ✗, 且都沒檢索到證據)

**說明**: 兩個都答錯，且都沒檢索到證據，表示問題在於檢索失敗。

#### knowledge-update

無此類題目。

#### multi-session

無此類題目。

#### single-session-assistant

無此類題目。

#### single-session-preference

無此類題目。

#### single-session-user

無此類題目。

#### temporal-reasoning

無此類題目。

---

## 各問題類型分析

#### knowledge-update

- 總數: 56
- Easy Wins: 38 (67.9%)
- Fragmentation Gap: 4 (7.1%)
- Noise Gap: 7 (12.5%)
- Hard Retrieval: 7 (12.5%)
  - Understanding Gap: 7 (100.0%)
  - Retrieval Failure: 0 (0.0%)

#### multi-session

- 總數: 60
- Easy Wins: 23 (38.3%)
- Fragmentation Gap: 13 (21.7%)
- Noise Gap: 9 (15.0%)
- Hard Retrieval: 15 (25.0%)
  - Understanding Gap: 15 (100.0%)
  - Retrieval Failure: 0 (0.0%)

#### single-session-assistant

- 總數: 55
- Easy Wins: 37 (67.3%)
- Fragmentation Gap: 11 (20.0%)
- Noise Gap: 4 (7.3%)
- Hard Retrieval: 3 (5.5%)
  - Understanding Gap: 3 (100.0%)
  - Retrieval Failure: 0 (0.0%)

#### single-session-preference

- 總數: 14
- Easy Wins: 6 (42.9%)
- Fragmentation Gap: 0 (0.0%)
- Noise Gap: 1 (7.1%)
- Hard Retrieval: 7 (50.0%)
  - Understanding Gap: 7 (100.0%)
  - Retrieval Failure: 0 (0.0%)

#### single-session-user

- 總數: 62
- Easy Wins: 52 (83.9%)
- Fragmentation Gap: 1 (1.6%)
- Noise Gap: 7 (11.3%)
- Hard Retrieval: 2 (3.2%)
  - Understanding Gap: 2 (100.0%)
  - Retrieval Failure: 0 (0.0%)

#### temporal-reasoning

- 總數: 70
- Easy Wins: 21 (30.0%)
- Fragmentation Gap: 12 (17.1%)
- Noise Gap: 10 (14.3%)
- Hard Retrieval: 27 (38.6%)
  - Understanding Gap: 27 (100.0%)
  - Retrieval Failure: 0 (0.0%)

