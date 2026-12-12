Backend: spanner. Ontology version: sha256:e33612a3a842af2b.

### development, events_only

| Arm | nDCG@5 | Required evidence in top 5 | All required in top 5 | Right to answer or abstain | Median ms | Failed calls |
|---|---|---|---|---|---|---|
| baseline | 0.206 | 0.389 | 0.333 | 0.583 | 1278.2 | 0 |
| jev:ontology | 0.206 | 0.389 | 0.333 | 0.583 | 988.5 | 0 |
| jev:task | 0.206 | 0.389 | 0.333 | 0.583 | 1054.9 | 0 |
| jev:task-top | 0.206 | 0.389 | 0.333 | 0.583 | 978.0 | 0 |
| jev:capability | 0.206 | 0.389 | 0.333 | 0.583 | 1008.1 | 0 |
| jev:capability-top | 0.206 | 0.389 | 0.333 | 0.583 | 983.0 | 0 |
| jev:task+intent | 0.177 | 0.389 | 0.333 | 0.583 | 1034.4 | 0 |
| openai:ontology | 0.206 | 0.389 | 0.333 | 0.583 | 965.0 | 0 |
| openai:task | 0.206 | 0.389 | 0.333 | 0.583 | 1010.7 | 0 |
| openai:task-top | 0.206 | 0.389 | 0.333 | 0.583 | 843.0 | 0 |
| openai:capability | 0.206 | 0.389 | 0.333 | 0.583 | 830.2 | 0 |
| openai:capability-top | 0.206 | 0.389 | 0.333 | 0.583 | 823.4 | 0 |
| openai:task+intent | 0.189 | 0.389 | 0.333 | 0.583 | 993.8 | 0 |
| label:task | 0.206 | 0.389 | 0.333 | 0.583 | 1045.6 | 0 |
| label:capability | 0.206 | 0.389 | 0.333 | 0.583 | 847.3 | 0 |
| fixed:why | 0.181 | 0.389 | 0.333 | 0.583 | 1243.3 | 0 |
| fixed:when | 0.189 | 0.389 | 0.333 | 0.583 | 1244.4 | 0 |
| fixed:what | 0.189 | 0.389 | 0.333 | 0.583 | 1284.8 | 0 |
| fixed:related | 0.189 | 0.389 | 0.333 | 0.583 | 1354.8 | 0 |
| fixed:general | 0.189 | 0.389 | 0.333 | 0.583 | 1214.9 | 0 |
| fixed:who_is | 0.189 | 0.389 | 0.333 | 0.583 | 1359.7 | 0 |
| fixed:how_does | 0.271 | 0.389 | 0.333 | 0.583 | 1173.6 | 0 |

### development, records_first

| Arm | nDCG@5 | Required evidence in top 5 | All required in top 5 | Right to answer or abstain | Median ms | Failed calls |
|---|---|---|---|---|---|---|
| baseline | 0.406 | 0.389 | 0.222 | 0.750 | 1278.2 | 0 |
| jev:ontology | 0.406 | 0.389 | 0.222 | 0.750 | 988.5 | 0 |
| jev:task | 0.406 | 0.389 | 0.222 | 0.750 | 1054.9 | 0 |
| jev:task-top | 0.406 | 0.389 | 0.222 | 0.750 | 978.0 | 0 |
| jev:capability | 0.406 | 0.389 | 0.222 | 0.750 | 1008.1 | 0 |
| jev:capability-top | 0.406 | 0.389 | 0.222 | 0.750 | 983.0 | 0 |
| jev:task+intent | 0.391 | 0.444 | 0.333 | 0.750 | 1034.4 | 0 |
| openai:ontology | 0.376 | 0.389 | 0.222 | 0.750 | 965.0 | 0 |
| openai:task | 0.376 | 0.389 | 0.222 | 0.750 | 1010.7 | 0 |
| openai:task-top | 0.376 | 0.389 | 0.222 | 0.750 | 843.0 | 0 |
| openai:capability | 0.376 | 0.389 | 0.222 | 0.750 | 830.2 | 0 |
| openai:capability-top | 0.376 | 0.389 | 0.222 | 0.750 | 823.4 | 0 |
| openai:task+intent | 0.346 | 0.389 | 0.222 | 0.750 | 993.8 | 0 |
| label:task | 0.376 | 0.389 | 0.222 | 0.667 | 1045.6 | 0 |
| label:capability | 0.376 | 0.389 | 0.222 | 0.667 | 847.3 | 0 |
| fixed:why | 0.425 | 0.556 | 0.444 | 0.750 | 1243.3 | 0 |
| fixed:when | 0.377 | 0.389 | 0.222 | 0.750 | 1244.4 | 0 |
| fixed:what | 0.377 | 0.389 | 0.222 | 0.750 | 1284.8 | 0 |
| fixed:related | 0.377 | 0.389 | 0.222 | 0.750 | 1354.8 | 0 |
| fixed:general | 0.377 | 0.389 | 0.222 | 0.750 | 1214.9 | 0 |
| fixed:who_is | 0.377 | 0.389 | 0.222 | 0.750 | 1359.7 | 0 |
| fixed:how_does | 0.510 | 0.556 | 0.444 | 0.750 | 1173.6 | 0 |

### development, events_first

| Arm | nDCG@5 | Required evidence in top 5 | All required in top 5 | Right to answer or abstain | Median ms | Failed calls |
|---|---|---|---|---|---|---|
| baseline | 0.312 | 0.444 | 0.333 | 0.750 | 1278.2 | 0 |
| jev:ontology | 0.312 | 0.444 | 0.333 | 0.750 | 988.5 | 0 |
| jev:task | 0.312 | 0.444 | 0.333 | 0.750 | 1054.9 | 0 |
| jev:task-top | 0.312 | 0.444 | 0.333 | 0.750 | 978.0 | 0 |
| jev:capability | 0.312 | 0.444 | 0.333 | 0.750 | 1008.1 | 0 |
| jev:capability-top | 0.312 | 0.444 | 0.333 | 0.750 | 983.0 | 0 |
| jev:task+intent | 0.283 | 0.444 | 0.333 | 0.750 | 1034.4 | 0 |
| openai:ontology | 0.282 | 0.444 | 0.333 | 0.750 | 965.0 | 0 |
| openai:task | 0.282 | 0.444 | 0.333 | 0.750 | 1010.7 | 0 |
| openai:task-top | 0.282 | 0.444 | 0.333 | 0.750 | 843.0 | 0 |
| openai:capability | 0.282 | 0.444 | 0.333 | 0.750 | 830.2 | 0 |
| openai:capability-top | 0.282 | 0.444 | 0.333 | 0.750 | 823.4 | 0 |
| openai:task+intent | 0.264 | 0.444 | 0.333 | 0.750 | 993.8 | 0 |
| label:task | 0.282 | 0.444 | 0.333 | 0.667 | 1045.6 | 0 |
| label:capability | 0.282 | 0.444 | 0.333 | 0.667 | 847.3 | 0 |
| fixed:why | 0.287 | 0.444 | 0.333 | 0.750 | 1243.3 | 0 |
| fixed:when | 0.295 | 0.444 | 0.333 | 0.750 | 1244.4 | 0 |
| fixed:what | 0.295 | 0.444 | 0.333 | 0.750 | 1284.8 | 0 |
| fixed:related | 0.295 | 0.444 | 0.333 | 0.750 | 1354.8 | 0 |
| fixed:general | 0.295 | 0.444 | 0.333 | 0.750 | 1214.9 | 0 |
| fixed:who_is | 0.295 | 0.444 | 0.333 | 0.750 | 1359.7 | 0 |
| fixed:how_does | 0.378 | 0.444 | 0.333 | 0.750 | 1173.6 | 0 |

### held_out, events_only

| Arm | nDCG@5 | Required evidence in top 5 | All required in top 5 | Right to answer or abstain | Median ms | Failed calls |
|---|---|---|---|---|---|---|
| baseline | 0.178 | 0.226 | 0.226 | 0.472 | 1027.8 | 5 |
| jev:ontology | 0.178 | 0.226 | 0.226 | 0.472 | 744.8 | 4 |
| jev:task | 0.178 | 0.226 | 0.226 | 0.472 | 700.2 | 4 |
| jev:task-top | 0.178 | 0.226 | 0.226 | 0.472 | 667.5 | 4 |
| jev:capability | 0.178 | 0.226 | 0.226 | 0.472 | 754.0 | 7 |
| jev:capability-top | 0.178 | 0.226 | 0.226 | 0.472 | 671.1 | 4 |
| jev:task+intent | 0.159 | 0.194 | 0.194 | 0.472 | 697.5 | 4 |
| openai:ontology | 0.178 | 0.226 | 0.226 | 0.472 | 782.7 | 5 |
| openai:task | 0.178 | 0.226 | 0.226 | 0.472 | 910.5 | 5 |
| openai:task-top | 0.178 | 0.226 | 0.226 | 0.472 | 657.5 | 5 |
| openai:capability | 0.178 | 0.226 | 0.226 | 0.472 | 801.2 | 8 |
| openai:capability-top | 0.178 | 0.226 | 0.226 | 0.472 | 643.5 | 5 |
| openai:task+intent | 0.159 | 0.194 | 0.194 | 0.472 | 942.5 | 5 |
| label:task | 0.178 | 0.226 | 0.226 | 0.472 | 915.8 | 5 |
| label:capability | 0.178 | 0.226 | 0.226 | 0.472 | 760.8 | 5 |
| fixed:why | 0.109 | 0.226 | 0.226 | 0.472 | 1041.2 | 5 |
| fixed:when | 0.171 | 0.226 | 0.226 | 0.472 | 1037.2 | 5 |
| fixed:what | 0.171 | 0.226 | 0.226 | 0.472 | 1070.7 | 5 |
| fixed:related | 0.171 | 0.226 | 0.226 | 0.472 | 1163.0 | 5 |
| fixed:general | 0.171 | 0.226 | 0.226 | 0.472 | 975.9 | 5 |
| fixed:who_is | 0.171 | 0.226 | 0.226 | 0.472 | 1188.9 | 5 |
| fixed:how_does | 0.296 | 0.387 | 0.387 | 0.472 | 976.3 | 5 |

### held_out, records_first

| Arm | nDCG@5 | Required evidence in top 5 | All required in top 5 | Right to answer or abstain | Median ms | Failed calls |
|---|---|---|---|---|---|---|
| baseline | 0.395 | 0.516 | 0.484 | 0.778 | 1027.8 | 5 |
| jev:ontology | 0.409 | 0.548 | 0.516 | 0.833 | 744.8 | 4 |
| jev:task | 0.409 | 0.548 | 0.516 | 0.833 | 700.2 | 4 |
| jev:task-top | 0.406 | 0.548 | 0.516 | 0.833 | 667.5 | 4 |
| jev:capability | 0.411 | 0.548 | 0.516 | 0.833 | 754.0 | 7 |
| jev:capability-top | 0.411 | 0.548 | 0.516 | 0.833 | 671.1 | 4 |
| jev:task+intent | 0.405 | 0.516 | 0.484 | 0.833 | 697.5 | 4 |
| openai:ontology | 0.386 | 0.516 | 0.484 | 0.806 | 782.7 | 5 |
| openai:task | 0.386 | 0.516 | 0.484 | 0.806 | 910.5 | 5 |
| openai:task-top | 0.382 | 0.516 | 0.484 | 0.806 | 657.5 | 5 |
| openai:capability | 0.388 | 0.516 | 0.484 | 0.806 | 801.2 | 8 |
| openai:capability-top | 0.388 | 0.516 | 0.484 | 0.806 | 643.5 | 5 |
| openai:task+intent | 0.382 | 0.484 | 0.452 | 0.806 | 942.5 | 5 |
| label:task | 0.378 | 0.516 | 0.484 | 0.833 | 915.8 | 5 |
| label:capability | 0.378 | 0.516 | 0.484 | 0.833 | 760.8 | 5 |
| fixed:why | 0.338 | 0.419 | 0.387 | 0.778 | 1041.2 | 5 |
| fixed:when | 0.391 | 0.500 | 0.484 | 0.778 | 1037.2 | 5 |
| fixed:what | 0.391 | 0.500 | 0.484 | 0.778 | 1070.7 | 5 |
| fixed:related | 0.391 | 0.500 | 0.484 | 0.778 | 1163.0 | 5 |
| fixed:general | 0.391 | 0.500 | 0.484 | 0.778 | 975.9 | 5 |
| fixed:who_is | 0.391 | 0.500 | 0.484 | 0.778 | 1188.9 | 5 |
| fixed:how_does | 0.476 | 0.645 | 0.613 | 0.778 | 976.3 | 5 |

### held_out, events_first

| Arm | nDCG@5 | Required evidence in top 5 | All required in top 5 | Right to answer or abstain | Median ms | Failed calls |
|---|---|---|---|---|---|---|
| baseline | 0.359 | 0.435 | 0.419 | 0.778 | 1027.8 | 5 |
| jev:ontology | 0.373 | 0.468 | 0.452 | 0.833 | 744.8 | 4 |
| jev:task | 0.373 | 0.468 | 0.452 | 0.833 | 700.2 | 4 |
| jev:task-top | 0.369 | 0.468 | 0.452 | 0.833 | 667.5 | 4 |
| jev:capability | 0.375 | 0.468 | 0.452 | 0.833 | 754.0 | 7 |
| jev:capability-top | 0.375 | 0.468 | 0.452 | 0.833 | 671.1 | 4 |
| jev:task+intent | 0.354 | 0.435 | 0.419 | 0.833 | 697.5 | 4 |
| openai:ontology | 0.350 | 0.435 | 0.419 | 0.806 | 782.7 | 5 |
| openai:task | 0.350 | 0.435 | 0.419 | 0.806 | 910.5 | 5 |
| openai:task-top | 0.346 | 0.435 | 0.419 | 0.806 | 657.5 | 5 |
| openai:capability | 0.352 | 0.435 | 0.419 | 0.806 | 801.2 | 8 |
| openai:capability-top | 0.352 | 0.435 | 0.419 | 0.806 | 643.5 | 5 |
| openai:task+intent | 0.331 | 0.403 | 0.387 | 0.806 | 942.5 | 5 |
| label:task | 0.342 | 0.435 | 0.419 | 0.833 | 915.8 | 5 |
| label:capability | 0.342 | 0.435 | 0.419 | 0.833 | 760.8 | 5 |
| fixed:why | 0.290 | 0.435 | 0.419 | 0.778 | 1041.2 | 5 |
| fixed:when | 0.352 | 0.435 | 0.419 | 0.778 | 1037.2 | 5 |
| fixed:what | 0.352 | 0.435 | 0.419 | 0.778 | 1070.7 | 5 |
| fixed:related | 0.352 | 0.435 | 0.419 | 0.778 | 1163.0 | 5 |
| fixed:general | 0.352 | 0.435 | 0.419 | 0.778 | 975.9 | 5 |
| fixed:who_is | 0.352 | 0.435 | 0.419 | 0.778 | 1188.9 | 5 |
| fixed:how_does | 0.476 | 0.597 | 0.581 | 0.778 | 976.3 | 5 |

### development, records_first, by how many ontologies the answer needs

| Arm | nDCG@5 single (3) | Required in top 5 single | nDCG@5 cross (6) | Required in top 5 cross |
|---|---|---|---|---|
| baseline | 0.465 | 0.333 | 0.377 | 0.417 |
| jev:ontology | 0.465 | 0.333 | 0.377 | 0.417 |
| jev:task | 0.465 | 0.333 | 0.377 | 0.417 |
| jev:task-top | 0.465 | 0.333 | 0.377 | 0.417 |
| jev:capability | 0.465 | 0.333 | 0.377 | 0.417 |
| jev:capability-top | 0.465 | 0.333 | 0.377 | 0.417 |
| jev:task+intent | 0.465 | 0.333 | 0.354 | 0.500 |
| openai:ontology | 0.373 | 0.333 | 0.377 | 0.417 |
| openai:task | 0.373 | 0.333 | 0.377 | 0.417 |
| openai:task-top | 0.373 | 0.333 | 0.377 | 0.417 |
| openai:capability | 0.373 | 0.333 | 0.377 | 0.417 |
| openai:capability-top | 0.373 | 0.333 | 0.377 | 0.417 |
| openai:task+intent | 0.373 | 0.333 | 0.333 | 0.417 |
| label:task | 0.373 | 0.333 | 0.377 | 0.417 |
| label:capability | 0.373 | 0.333 | 0.377 | 0.417 |
| fixed:why | 0.465 | 0.333 | 0.405 | 0.667 |
| fixed:when | 0.465 | 0.333 | 0.333 | 0.417 |
| fixed:what | 0.465 | 0.333 | 0.333 | 0.417 |
| fixed:related | 0.465 | 0.333 | 0.333 | 0.417 |
| fixed:general | 0.465 | 0.333 | 0.333 | 0.417 |
| fixed:who_is | 0.465 | 0.333 | 0.333 | 0.417 |
| fixed:how_does | 0.506 | 0.333 | 0.512 | 0.667 |

### held_out, records_first, by how many ontologies the answer needs

| Arm | nDCG@5 single (15) | Required in top 5 single | nDCG@5 cross (16) | Required in top 5 cross |
|---|---|---|---|---|
| baseline | 0.369 | 0.467 | 0.419 | 0.562 |
| jev:ontology | 0.369 | 0.467 | 0.447 | 0.625 |
| jev:task | 0.369 | 0.467 | 0.447 | 0.625 |
| jev:task-top | 0.369 | 0.467 | 0.440 | 0.625 |
| jev:capability | 0.369 | 0.467 | 0.451 | 0.625 |
| jev:capability-top | 0.369 | 0.467 | 0.451 | 0.625 |
| jev:task+intent | 0.388 | 0.467 | 0.422 | 0.562 |
| openai:ontology | 0.369 | 0.467 | 0.402 | 0.562 |
| openai:task | 0.369 | 0.467 | 0.402 | 0.562 |
| openai:task-top | 0.369 | 0.467 | 0.394 | 0.562 |
| openai:capability | 0.369 | 0.467 | 0.406 | 0.562 |
| openai:capability-top | 0.369 | 0.467 | 0.406 | 0.562 |
| openai:task+intent | 0.388 | 0.467 | 0.376 | 0.500 |
| label:task | 0.369 | 0.467 | 0.387 | 0.562 |
| label:capability | 0.369 | 0.467 | 0.387 | 0.562 |
| fixed:why | 0.286 | 0.333 | 0.387 | 0.500 |
| fixed:when | 0.394 | 0.500 | 0.388 | 0.500 |
| fixed:what | 0.394 | 0.500 | 0.388 | 0.500 |
| fixed:related | 0.394 | 0.500 | 0.388 | 0.500 |
| fixed:general | 0.394 | 0.500 | 0.388 | 0.500 |
| fixed:who_is | 0.394 | 0.500 | 0.388 | 0.500 |
| fixed:how_does | 0.451 | 0.600 | 0.499 | 0.688 |

