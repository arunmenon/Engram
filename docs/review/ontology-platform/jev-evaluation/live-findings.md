# Jev routing pilot

Recommendation: test domain detection on a larger independently authored sample. Keep the existing intent matcher for now. No production change follows from this experiment.

| Measure | Development | Untuned holdout |
|---|---:|---:|
| Jev exact domain set, judged from the wording | 27/30 | 13/13 |
| Jev exact set on cross-domain wording | 1/1 | 3/3 |
| Jev action (search, clarify, flag cross-domain or unsupported) | 27/30 | 13/13 |
| Named intent, seven better-defined options, Jev / Engram | 18/30 vs 23/30 | 9/13 vs 9/13 |
| Named intent, all nine options, Jev / Engram | 14/30 vs 23/30 | 10/14 vs 9/14 |

One holdout maintenance question lacks a domain determinable from wording. Only four holdout questions have nonempty named-intent labels. After excluding the two weak catalogue descriptions, one case is ineligible for headline intent scoring. Both clarification controls were in development. These results measure interpretation of synthetic questions, not downstream answer quality. Engram's baseline supplies no separate domain decision for a head-to-head domain comparison.

All 44 calls completed on jev-1.14.0. Median end-to-end request time was 289 ms. Provider-reported input was 33,427 tokens, corresponding to USD 0.001404 at the published input rate. Fable's separate plan review cost USD 2.10. The requested corrections and scoring rules were frozen before the first request. No threshold tuning between splits. Each call sent the synthetic question and fixed judgments. The evaluator held back the answer key and graph records.

The weak sales intent described only as “software change” fired 13 times across the two splits. Improve intent descriptions and test with a new set of questions before drawing adoption conclusions.
