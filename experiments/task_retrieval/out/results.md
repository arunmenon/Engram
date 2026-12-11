Backend: spanner. Ontology version: sha256:fbe23c81aa2b41a4.

### development, events_only

| Arm | nDCG@5 | Required evidence in top 5 | All required in top 5 | Right to answer or abstain | Median ms | Failed calls |
|---|---|---|---|---|---|---|
| baseline | 0.206 | 0.389 | 0.333 | 0.583 | 1860.0 | 0 |
| jev:ontology | 0.206 | 0.389 | 0.333 | 0.583 | 1414.4 | 0 |
| jev:task | 0.206 | 0.389 | 0.333 | 0.583 | 1508.2 | 0 |
| jev:task+intent | 0.177 | 0.389 | 0.333 | 0.583 | 1493.3 | 0 |
| openai:ontology | 0.206 | 0.389 | 0.333 | 0.583 | 1303.0 | 0 |
| openai:task | 0.206 | 0.389 | 0.333 | 0.583 | 1435.7 | 0 |
| openai:task+intent | 0.189 | 0.389 | 0.333 | 0.583 | 1389.8 | 0 |
| label:task | 0.206 | 0.389 | 0.333 | 0.583 | 1549.7 | 0 |
| fixed:why | 0.181 | 0.389 | 0.333 | 0.583 | 1764.8 | 0 |
| fixed:when | 0.189 | 0.389 | 0.333 | 0.583 | 1793.5 | 0 |
| fixed:what | 0.189 | 0.389 | 0.333 | 0.583 | 1854.6 | 0 |
| fixed:related | 0.189 | 0.389 | 0.333 | 0.583 | 1952.0 | 0 |
| fixed:general | 0.189 | 0.389 | 0.333 | 0.583 | 1618.2 | 0 |
| fixed:who_is | 0.189 | 0.389 | 0.333 | 0.583 | 2019.5 | 0 |
| fixed:how_does | 0.271 | 0.389 | 0.333 | 0.583 | 1612.3 | 0 |

### development, records_first

| Arm | nDCG@5 | Required evidence in top 5 | All required in top 5 | Right to answer or abstain | Median ms | Failed calls |
|---|---|---|---|---|---|---|
| baseline | 0.406 | 0.389 | 0.222 | 0.750 | 1860.0 | 0 |
| jev:ontology | 0.406 | 0.389 | 0.222 | 0.750 | 1414.4 | 0 |
| jev:task | 0.406 | 0.389 | 0.222 | 0.750 | 1508.2 | 0 |
| jev:task+intent | 0.391 | 0.444 | 0.333 | 0.750 | 1493.3 | 0 |
| openai:ontology | 0.376 | 0.389 | 0.222 | 0.750 | 1303.0 | 0 |
| openai:task | 0.376 | 0.389 | 0.222 | 0.750 | 1435.7 | 0 |
| openai:task+intent | 0.346 | 0.389 | 0.222 | 0.750 | 1389.8 | 0 |
| label:task | 0.376 | 0.389 | 0.222 | 0.667 | 1549.7 | 0 |
| fixed:why | 0.425 | 0.556 | 0.444 | 0.750 | 1764.8 | 0 |
| fixed:when | 0.377 | 0.389 | 0.222 | 0.750 | 1793.5 | 0 |
| fixed:what | 0.377 | 0.389 | 0.222 | 0.750 | 1854.6 | 0 |
| fixed:related | 0.377 | 0.389 | 0.222 | 0.750 | 1952.0 | 0 |
| fixed:general | 0.377 | 0.389 | 0.222 | 0.750 | 1618.2 | 0 |
| fixed:who_is | 0.377 | 0.389 | 0.222 | 0.750 | 2019.5 | 0 |
| fixed:how_does | 0.510 | 0.556 | 0.444 | 0.750 | 1612.3 | 0 |

### development, events_first

| Arm | nDCG@5 | Required evidence in top 5 | All required in top 5 | Right to answer or abstain | Median ms | Failed calls |
|---|---|---|---|---|---|---|
| baseline | 0.312 | 0.444 | 0.333 | 0.750 | 1860.0 | 0 |
| jev:ontology | 0.312 | 0.444 | 0.333 | 0.750 | 1414.4 | 0 |
| jev:task | 0.312 | 0.444 | 0.333 | 0.750 | 1508.2 | 0 |
| jev:task+intent | 0.283 | 0.444 | 0.333 | 0.750 | 1493.3 | 0 |
| openai:ontology | 0.282 | 0.444 | 0.333 | 0.750 | 1303.0 | 0 |
| openai:task | 0.282 | 0.444 | 0.333 | 0.750 | 1435.7 | 0 |
| openai:task+intent | 0.264 | 0.444 | 0.333 | 0.750 | 1389.8 | 0 |
| label:task | 0.282 | 0.444 | 0.333 | 0.667 | 1549.7 | 0 |
| fixed:why | 0.287 | 0.444 | 0.333 | 0.750 | 1764.8 | 0 |
| fixed:when | 0.295 | 0.444 | 0.333 | 0.750 | 1793.5 | 0 |
| fixed:what | 0.295 | 0.444 | 0.333 | 0.750 | 1854.6 | 0 |
| fixed:related | 0.295 | 0.444 | 0.333 | 0.750 | 1952.0 | 0 |
| fixed:general | 0.295 | 0.444 | 0.333 | 0.750 | 1618.2 | 0 |
| fixed:who_is | 0.295 | 0.444 | 0.333 | 0.750 | 2019.5 | 0 |
| fixed:how_does | 0.378 | 0.444 | 0.333 | 0.750 | 1612.3 | 0 |

### held_out, events_only

| Arm | nDCG@5 | Required evidence in top 5 | All required in top 5 | Right to answer or abstain | Median ms | Failed calls |
|---|---|---|---|---|---|---|
| baseline | 0.178 | 0.226 | 0.226 | 0.472 | 1698.7 | 5 |
| jev:ontology | 0.178 | 0.226 | 0.226 | 0.472 | 1277.8 | 4 |
| jev:task | 0.178 | 0.226 | 0.226 | 0.472 | 1145.6 | 4 |
| jev:task+intent | 0.159 | 0.194 | 0.194 | 0.472 | 1138.1 | 4 |
| openai:ontology | 0.178 | 0.226 | 0.226 | 0.472 | 1234.9 | 5 |
| openai:task | 0.178 | 0.226 | 0.226 | 0.472 | 1360.4 | 5 |
| openai:task+intent | 0.159 | 0.194 | 0.194 | 0.472 | 1528.1 | 5 |
| label:task | 0.178 | 0.226 | 0.226 | 0.472 | 1383.5 | 5 |
| fixed:why | 0.109 | 0.226 | 0.226 | 0.472 | 1652.2 | 5 |
| fixed:when | 0.171 | 0.226 | 0.226 | 0.472 | 1641.3 | 5 |
| fixed:what | 0.171 | 0.226 | 0.226 | 0.472 | 1706.0 | 5 |
| fixed:related | 0.171 | 0.226 | 0.226 | 0.472 | 1881.6 | 5 |
| fixed:general | 0.171 | 0.226 | 0.226 | 0.472 | 1557.7 | 5 |
| fixed:who_is | 0.171 | 0.226 | 0.226 | 0.472 | 1961.1 | 5 |
| fixed:how_does | 0.296 | 0.387 | 0.387 | 0.472 | 1551.5 | 5 |

### held_out, records_first

| Arm | nDCG@5 | Required evidence in top 5 | All required in top 5 | Right to answer or abstain | Median ms | Failed calls |
|---|---|---|---|---|---|---|
| baseline | 0.395 | 0.516 | 0.484 | 0.778 | 1698.7 | 5 |
| jev:ontology | 0.409 | 0.548 | 0.516 | 0.833 | 1277.8 | 4 |
| jev:task | 0.409 | 0.548 | 0.516 | 0.833 | 1145.6 | 4 |
| jev:task+intent | 0.405 | 0.516 | 0.484 | 0.833 | 1138.1 | 4 |
| openai:ontology | 0.386 | 0.516 | 0.484 | 0.806 | 1234.9 | 5 |
| openai:task | 0.386 | 0.516 | 0.484 | 0.806 | 1360.4 | 5 |
| openai:task+intent | 0.382 | 0.484 | 0.452 | 0.806 | 1528.1 | 5 |
| label:task | 0.378 | 0.516 | 0.484 | 0.833 | 1383.5 | 5 |
| fixed:why | 0.338 | 0.419 | 0.387 | 0.778 | 1652.2 | 5 |
| fixed:when | 0.391 | 0.500 | 0.484 | 0.778 | 1641.3 | 5 |
| fixed:what | 0.391 | 0.500 | 0.484 | 0.778 | 1706.0 | 5 |
| fixed:related | 0.391 | 0.500 | 0.484 | 0.778 | 1881.6 | 5 |
| fixed:general | 0.391 | 0.500 | 0.484 | 0.778 | 1557.7 | 5 |
| fixed:who_is | 0.391 | 0.500 | 0.484 | 0.778 | 1961.1 | 5 |
| fixed:how_does | 0.476 | 0.645 | 0.613 | 0.778 | 1551.5 | 5 |

### held_out, events_first

| Arm | nDCG@5 | Required evidence in top 5 | All required in top 5 | Right to answer or abstain | Median ms | Failed calls |
|---|---|---|---|---|---|---|
| baseline | 0.359 | 0.435 | 0.419 | 0.778 | 1698.7 | 5 |
| jev:ontology | 0.373 | 0.468 | 0.452 | 0.833 | 1277.8 | 4 |
| jev:task | 0.373 | 0.468 | 0.452 | 0.833 | 1145.6 | 4 |
| jev:task+intent | 0.354 | 0.435 | 0.419 | 0.833 | 1138.1 | 4 |
| openai:ontology | 0.350 | 0.435 | 0.419 | 0.806 | 1234.9 | 5 |
| openai:task | 0.350 | 0.435 | 0.419 | 0.806 | 1360.4 | 5 |
| openai:task+intent | 0.331 | 0.403 | 0.387 | 0.806 | 1528.1 | 5 |
| label:task | 0.342 | 0.435 | 0.419 | 0.833 | 1383.5 | 5 |
| fixed:why | 0.290 | 0.435 | 0.419 | 0.778 | 1652.2 | 5 |
| fixed:when | 0.352 | 0.435 | 0.419 | 0.778 | 1641.3 | 5 |
| fixed:what | 0.352 | 0.435 | 0.419 | 0.778 | 1706.0 | 5 |
| fixed:related | 0.352 | 0.435 | 0.419 | 0.778 | 1881.6 | 5 |
| fixed:general | 0.352 | 0.435 | 0.419 | 0.778 | 1557.7 | 5 |
| fixed:who_is | 0.352 | 0.435 | 0.419 | 0.778 | 1961.1 | 5 |
| fixed:how_does | 0.476 | 0.597 | 0.581 | 0.778 | 1551.5 | 5 |

