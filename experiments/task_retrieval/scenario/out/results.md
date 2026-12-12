Backend: spanner. Ontology version: sha256:e33612a3a842af2b.

### development, events_only

| Arm | nDCG@5 | Required evidence in top 5 | All required in top 5 | Right to answer or abstain | Median ms | Failed calls |
|---|---|---|---|---|---|---|
| baseline | 0.128 | 0.111 | 0.083 | 0.462 | 1645.7 | 0 |
| jev:ontology | 0.128 | 0.111 | 0.083 | 0.462 | 1234.9 | 0 |
| jev:task | 0.128 | 0.111 | 0.083 | 0.462 | 1282.5 | 0 |
| jev:task-top | 0.128 | 0.111 | 0.083 | 0.462 | 1265.4 | 0 |
| jev:capability | 0.128 | 0.111 | 0.083 | 0.462 | 1846.9 | 0 |
| jev:capability-top | 0.128 | 0.111 | 0.083 | 0.462 | 1260.7 | 0 |
| jev:task+intent | 0.128 | 0.111 | 0.083 | 0.462 | 1549.5 | 0 |
| openai:ontology | 0.128 | 0.111 | 0.083 | 0.462 | 1234.9 | 0 |
| openai:task | 0.128 | 0.111 | 0.083 | 0.462 | 1666.2 | 0 |
| openai:task-top | 0.128 | 0.111 | 0.083 | 0.462 | 1265.4 | 0 |
| openai:capability | 0.128 | 0.111 | 0.083 | 0.462 | 1846.9 | 0 |
| openai:capability-top | 0.128 | 0.111 | 0.083 | 0.462 | 1260.7 | 0 |
| openai:task+intent | 0.128 | 0.111 | 0.083 | 0.462 | 1693.8 | 0 |
| label:task | 0.128 | 0.111 | 0.083 | 0.462 | 1645.7 | 0 |
| label:capability | 0.128 | 0.111 | 0.083 | 0.462 | 2225.8 | 0 |
| fixed:why | 0.128 | 0.111 | 0.083 | 0.462 | 1662.1 | 0 |
| fixed:when | 0.128 | 0.111 | 0.083 | 0.462 | 1568.6 | 0 |
| fixed:what | 0.128 | 0.111 | 0.083 | 0.462 | 1646.0 | 0 |
| fixed:related | 0.128 | 0.111 | 0.083 | 0.462 | 1795.0 | 0 |
| fixed:general | 0.128 | 0.111 | 0.083 | 0.462 | 1398.5 | 0 |
| fixed:who_is | 0.128 | 0.111 | 0.083 | 0.462 | 1880.7 | 0 |
| fixed:how_does | 0.128 | 0.111 | 0.083 | 0.462 | 1576.0 | 0 |

### development, records_first

| Arm | nDCG@5 | Required evidence in top 5 | All required in top 5 | Right to answer or abstain | Median ms | Failed calls |
|---|---|---|---|---|---|---|
| baseline | 0.491 | 0.667 | 0.667 | 0.923 | 1645.7 | 0 |
| jev:ontology | 0.386 | 0.500 | 0.500 | 0.846 | 1234.9 | 0 |
| jev:task | 0.376 | 0.417 | 0.417 | 0.923 | 1282.5 | 0 |
| jev:task-top | 0.294 | 0.167 | 0.167 | 0.923 | 1265.4 | 0 |
| jev:capability | 0.431 | 0.417 | 0.417 | 0.923 | 1846.9 | 0 |
| jev:capability-top | 0.431 | 0.417 | 0.417 | 0.923 | 1260.7 | 0 |
| jev:task+intent | 0.376 | 0.417 | 0.417 | 0.923 | 1549.5 | 0 |
| openai:ontology | 0.408 | 0.583 | 0.583 | 0.846 | 1234.9 | 0 |
| openai:task | 0.405 | 0.500 | 0.500 | 0.923 | 1666.2 | 0 |
| openai:task-top | 0.294 | 0.167 | 0.167 | 0.923 | 1265.4 | 0 |
| openai:capability | 0.492 | 0.583 | 0.583 | 0.923 | 1846.9 | 0 |
| openai:capability-top | 0.462 | 0.500 | 0.500 | 0.923 | 1260.7 | 0 |
| openai:task+intent | 0.405 | 0.500 | 0.500 | 0.923 | 1693.8 | 0 |
| label:task | 0.491 | 0.667 | 0.667 | 0.923 | 1645.7 | 0 |
| label:capability | 0.538 | 0.667 | 0.667 | 0.923 | 2225.8 | 0 |
| fixed:why | 0.491 | 0.667 | 0.667 | 0.923 | 1662.1 | 0 |
| fixed:when | 0.491 | 0.667 | 0.667 | 0.923 | 1568.6 | 0 |
| fixed:what | 0.491 | 0.667 | 0.667 | 0.923 | 1646.0 | 0 |
| fixed:related | 0.491 | 0.667 | 0.667 | 0.923 | 1795.0 | 0 |
| fixed:general | 0.491 | 0.667 | 0.667 | 0.923 | 1398.5 | 0 |
| fixed:who_is | 0.491 | 0.667 | 0.667 | 0.923 | 1880.7 | 0 |
| fixed:how_does | 0.491 | 0.667 | 0.667 | 0.923 | 1576.0 | 0 |

### development, events_first

| Arm | nDCG@5 | Required evidence in top 5 | All required in top 5 | Right to answer or abstain | Median ms | Failed calls |
|---|---|---|---|---|---|---|
| baseline | 0.380 | 0.444 | 0.417 | 0.923 | 1645.7 | 0 |
| jev:ontology | 0.336 | 0.361 | 0.333 | 0.846 | 1234.9 | 0 |
| jev:task | 0.336 | 0.361 | 0.333 | 0.923 | 1282.5 | 0 |
| jev:task-top | 0.259 | 0.194 | 0.167 | 0.923 | 1265.4 | 0 |
| jev:capability | 0.358 | 0.361 | 0.333 | 0.923 | 1846.9 | 0 |
| jev:capability-top | 0.358 | 0.361 | 0.333 | 0.923 | 1260.7 | 0 |
| jev:task+intent | 0.336 | 0.361 | 0.333 | 0.923 | 1549.5 | 0 |
| openai:ontology | 0.380 | 0.444 | 0.417 | 0.846 | 1234.9 | 0 |
| openai:task | 0.380 | 0.444 | 0.417 | 0.923 | 1666.2 | 0 |
| openai:task-top | 0.259 | 0.194 | 0.167 | 0.923 | 1265.4 | 0 |
| openai:capability | 0.387 | 0.444 | 0.417 | 0.923 | 1846.9 | 0 |
| openai:capability-top | 0.358 | 0.361 | 0.333 | 0.923 | 1260.7 | 0 |
| openai:task+intent | 0.380 | 0.444 | 0.417 | 0.923 | 1693.8 | 0 |
| label:task | 0.380 | 0.444 | 0.417 | 0.923 | 1645.7 | 0 |
| label:capability | 0.396 | 0.444 | 0.417 | 0.923 | 2225.8 | 0 |
| fixed:why | 0.380 | 0.444 | 0.417 | 0.923 | 1662.1 | 0 |
| fixed:when | 0.380 | 0.444 | 0.417 | 0.923 | 1568.6 | 0 |
| fixed:what | 0.380 | 0.444 | 0.417 | 0.923 | 1646.0 | 0 |
| fixed:related | 0.380 | 0.444 | 0.417 | 0.923 | 1795.0 | 0 |
| fixed:general | 0.380 | 0.444 | 0.417 | 0.923 | 1398.5 | 0 |
| fixed:who_is | 0.380 | 0.444 | 0.417 | 0.923 | 1880.7 | 0 |
| fixed:how_does | 0.380 | 0.444 | 0.417 | 0.923 | 1576.0 | 0 |

### held_out, events_only

| Arm | nDCG@5 | Required evidence in top 5 | All required in top 5 | Right to answer or abstain | Median ms | Failed calls |
|---|---|---|---|---|---|---|
| baseline | 0.104 | 0.139 | 0.139 | 0.512 | 1755.3 | 0 |
| jev:ontology | 0.104 | 0.139 | 0.139 | 0.512 | 1419.0 | 0 |
| jev:task | 0.104 | 0.139 | 0.139 | 0.512 | 1565.1 | 0 |
| jev:task-top | 0.104 | 0.139 | 0.139 | 0.512 | 1390.2 | 0 |
| jev:capability | 0.104 | 0.139 | 0.139 | 0.512 | 1850.8 | 0 |
| jev:capability-top | 0.104 | 0.139 | 0.139 | 0.512 | 1369.2 | 0 |
| jev:task+intent | 0.104 | 0.139 | 0.139 | 0.512 | 1594.1 | 0 |
| openai:ontology | 0.104 | 0.139 | 0.139 | 0.512 | 1593.8 | 0 |
| openai:task | 0.104 | 0.139 | 0.139 | 0.512 | 1711.3 | 0 |
| openai:task-top | 0.104 | 0.139 | 0.139 | 0.512 | 1366.8 | 0 |
| openai:capability | 0.104 | 0.139 | 0.139 | 0.512 | 1647.3 | 0 |
| openai:capability-top | 0.104 | 0.139 | 0.139 | 0.512 | 1364.0 | 0 |
| openai:task+intent | 0.104 | 0.139 | 0.139 | 0.512 | 1715.5 | 0 |
| label:task | 0.104 | 0.139 | 0.139 | 0.512 | 1755.3 | 0 |
| label:capability | 0.104 | 0.139 | 0.139 | 0.512 | 2097.4 | 0 |
| fixed:why | 0.104 | 0.139 | 0.139 | 0.512 | 1630.7 | 0 |
| fixed:when | 0.104 | 0.139 | 0.139 | 0.512 | 1626.0 | 0 |
| fixed:what | 0.104 | 0.139 | 0.139 | 0.512 | 1630.0 | 0 |
| fixed:related | 0.104 | 0.139 | 0.139 | 0.512 | 1764.7 | 0 |
| fixed:general | 0.104 | 0.139 | 0.139 | 0.512 | 1626.0 | 0 |
| fixed:who_is | 0.104 | 0.139 | 0.139 | 0.512 | 1833.1 | 0 |
| fixed:how_does | 0.104 | 0.139 | 0.139 | 0.512 | 1626.0 | 0 |

### held_out, records_first

| Arm | nDCG@5 | Required evidence in top 5 | All required in top 5 | Right to answer or abstain | Median ms | Failed calls |
|---|---|---|---|---|---|---|
| baseline | 0.456 | 0.694 | 0.694 | 0.878 | 1755.3 | 0 |
| jev:ontology | 0.390 | 0.556 | 0.556 | 0.854 | 1419.0 | 0 |
| jev:task | 0.392 | 0.556 | 0.556 | 0.878 | 1565.1 | 0 |
| jev:task-top | 0.350 | 0.417 | 0.417 | 0.878 | 1390.2 | 0 |
| jev:capability | 0.413 | 0.556 | 0.556 | 0.878 | 1850.8 | 0 |
| jev:capability-top | 0.349 | 0.389 | 0.389 | 0.878 | 1369.2 | 0 |
| jev:task+intent | 0.392 | 0.556 | 0.556 | 0.878 | 1594.1 | 0 |
| openai:ontology | 0.378 | 0.556 | 0.556 | 0.854 | 1593.8 | 0 |
| openai:task | 0.364 | 0.500 | 0.500 | 0.854 | 1711.3 | 0 |
| openai:task-top | 0.351 | 0.417 | 0.417 | 0.878 | 1366.8 | 0 |
| openai:capability | 0.340 | 0.389 | 0.389 | 0.854 | 1647.3 | 0 |
| openai:capability-top | 0.371 | 0.444 | 0.444 | 0.878 | 1364.0 | 0 |
| openai:task+intent | 0.364 | 0.500 | 0.500 | 0.854 | 1715.5 | 0 |
| label:task | 0.456 | 0.694 | 0.694 | 0.878 | 1755.3 | 0 |
| label:capability | 0.473 | 0.667 | 0.667 | 0.878 | 2097.4 | 0 |
| fixed:why | 0.456 | 0.694 | 0.694 | 0.878 | 1630.7 | 0 |
| fixed:when | 0.456 | 0.694 | 0.694 | 0.878 | 1626.0 | 0 |
| fixed:what | 0.456 | 0.694 | 0.694 | 0.878 | 1630.0 | 0 |
| fixed:related | 0.456 | 0.694 | 0.694 | 0.878 | 1764.7 | 0 |
| fixed:general | 0.456 | 0.694 | 0.694 | 0.878 | 1626.0 | 0 |
| fixed:who_is | 0.456 | 0.694 | 0.694 | 0.878 | 1833.1 | 0 |
| fixed:how_does | 0.456 | 0.694 | 0.694 | 0.878 | 1626.0 | 0 |

### held_out, events_first

| Arm | nDCG@5 | Required evidence in top 5 | All required in top 5 | Right to answer or abstain | Median ms | Failed calls |
|---|---|---|---|---|---|---|
| baseline | 0.323 | 0.472 | 0.472 | 0.878 | 1755.3 | 0 |
| jev:ontology | 0.280 | 0.389 | 0.389 | 0.854 | 1419.0 | 0 |
| jev:task | 0.274 | 0.361 | 0.361 | 0.878 | 1565.1 | 0 |
| jev:task-top | 0.250 | 0.306 | 0.306 | 0.878 | 1390.2 | 0 |
| jev:capability | 0.267 | 0.333 | 0.333 | 0.878 | 1850.8 | 0 |
| jev:capability-top | 0.223 | 0.222 | 0.222 | 0.878 | 1369.2 | 0 |
| jev:task+intent | 0.274 | 0.361 | 0.361 | 0.878 | 1594.1 | 0 |
| openai:ontology | 0.272 | 0.389 | 0.389 | 0.854 | 1593.8 | 0 |
| openai:task | 0.256 | 0.333 | 0.333 | 0.854 | 1711.3 | 0 |
| openai:task-top | 0.265 | 0.333 | 0.333 | 0.878 | 1366.8 | 0 |
| openai:capability | 0.232 | 0.250 | 0.250 | 0.854 | 1647.3 | 0 |
| openai:capability-top | 0.262 | 0.306 | 0.306 | 0.878 | 1364.0 | 0 |
| openai:task+intent | 0.256 | 0.333 | 0.333 | 0.854 | 1715.5 | 0 |
| label:task | 0.323 | 0.472 | 0.472 | 0.878 | 1755.3 | 0 |
| label:capability | 0.312 | 0.417 | 0.417 | 0.878 | 2097.4 | 0 |
| fixed:why | 0.323 | 0.472 | 0.472 | 0.878 | 1630.7 | 0 |
| fixed:when | 0.323 | 0.472 | 0.472 | 0.878 | 1626.0 | 0 |
| fixed:what | 0.323 | 0.472 | 0.472 | 0.878 | 1630.0 | 0 |
| fixed:related | 0.323 | 0.472 | 0.472 | 0.878 | 1764.7 | 0 |
| fixed:general | 0.323 | 0.472 | 0.472 | 0.878 | 1626.0 | 0 |
| fixed:who_is | 0.323 | 0.472 | 0.472 | 0.878 | 1833.1 | 0 |
| fixed:how_does | 0.323 | 0.472 | 0.472 | 0.878 | 1626.0 | 0 |

### development, records_first, by how many ontologies the answer needs

| Arm | nDCG@5 single (2) | Required in top 5 single | nDCG@5 cross (10) | Required in top 5 cross |
|---|---|---|---|---|
| baseline | 0.913 | 1.000 | 0.407 | 0.600 |
| jev:ontology | 0.913 | 1.000 | 0.281 | 0.400 |
| jev:task | 0.913 | 1.000 | 0.268 | 0.300 |
| jev:task-top | 0.913 | 1.000 | 0.171 | 0.000 |
| jev:capability | 0.913 | 1.000 | 0.334 | 0.300 |
| jev:capability-top | 0.913 | 1.000 | 0.334 | 0.300 |
| jev:task+intent | 0.913 | 1.000 | 0.268 | 0.300 |
| openai:ontology | 0.913 | 1.000 | 0.307 | 0.500 |
| openai:task | 0.913 | 1.000 | 0.303 | 0.400 |
| openai:task-top | 0.913 | 1.000 | 0.171 | 0.000 |
| openai:capability | 0.913 | 1.000 | 0.407 | 0.500 |
| openai:capability-top | 0.913 | 1.000 | 0.372 | 0.400 |
| openai:task+intent | 0.913 | 1.000 | 0.303 | 0.400 |
| label:task | 0.913 | 1.000 | 0.407 | 0.600 |
| label:capability | 0.913 | 1.000 | 0.463 | 0.600 |
| fixed:why | 0.913 | 1.000 | 0.407 | 0.600 |
| fixed:when | 0.913 | 1.000 | 0.407 | 0.600 |
| fixed:what | 0.913 | 1.000 | 0.407 | 0.600 |
| fixed:related | 0.913 | 1.000 | 0.407 | 0.600 |
| fixed:general | 0.913 | 1.000 | 0.407 | 0.600 |
| fixed:who_is | 0.913 | 1.000 | 0.407 | 0.600 |
| fixed:how_does | 0.913 | 1.000 | 0.407 | 0.600 |

### held_out, records_first, by how many ontologies the answer needs

| Arm | nDCG@5 single (6) | Required in top 5 single | nDCG@5 cross (30) | Required in top 5 cross |
|---|---|---|---|---|
| baseline | 0.819 | 0.833 | 0.384 | 0.667 |
| jev:ontology | 0.834 | 0.833 | 0.302 | 0.500 |
| jev:task | 0.837 | 0.833 | 0.303 | 0.500 |
| jev:task-top | 0.839 | 0.833 | 0.252 | 0.333 |
| jev:capability | 0.836 | 0.833 | 0.328 | 0.500 |
| jev:capability-top | 0.836 | 0.833 | 0.252 | 0.300 |
| jev:task+intent | 0.837 | 0.833 | 0.303 | 0.500 |
| openai:ontology | 0.834 | 0.833 | 0.287 | 0.500 |
| openai:task | 0.839 | 0.833 | 0.269 | 0.433 |
| openai:task-top | 0.839 | 0.833 | 0.254 | 0.333 |
| openai:capability | 0.836 | 0.833 | 0.241 | 0.300 |
| openai:capability-top | 0.836 | 0.833 | 0.278 | 0.367 |
| openai:task+intent | 0.839 | 0.833 | 0.269 | 0.433 |
| label:task | 0.819 | 0.833 | 0.384 | 0.667 |
| label:capability | 0.836 | 0.833 | 0.400 | 0.633 |
| fixed:why | 0.819 | 0.833 | 0.384 | 0.667 |
| fixed:when | 0.819 | 0.833 | 0.384 | 0.667 |
| fixed:what | 0.819 | 0.833 | 0.384 | 0.667 |
| fixed:related | 0.819 | 0.833 | 0.384 | 0.667 |
| fixed:general | 0.819 | 0.833 | 0.384 | 0.667 |
| fixed:who_is | 0.819 | 0.833 | 0.384 | 0.667 |
| fixed:how_does | 0.819 | 0.833 | 0.384 | 0.667 |

