Backend: spanner. Ontology version: sha256:86cfc1b09d27157b.

### development, events_only

| Arm | nDCG@5 | Required evidence in top 5 | All required in top 5 | Right to answer or abstain | Median ms | Failed calls |
|---|---|---|---|---|---|---|
| baseline | 0.192 | 0.153 | 0.130 | 1.000 | 1681.8 | 0 |
| jev:ontology | 0.192 | 0.153 | 0.130 | 1.000 | 1271.5 | 0 |
| jev:task | 0.192 | 0.153 | 0.130 | 1.000 | 1388.7 | 0 |
| jev:task-top | 0.192 | 0.153 | 0.130 | 1.000 | 1425.5 | 0 |
| jev:capability | 0.192 | 0.153 | 0.130 | 1.000 | 1648.1 | 0 |
| jev:capability-top | 0.192 | 0.153 | 0.130 | 1.000 | 1413.5 | 0 |
| jev:task+intent | 0.190 | 0.134 | 0.111 | 1.000 | 1392.0 | 0 |
| openai:ontology | 0.192 | 0.153 | 0.130 | 1.000 | 1240.0 | 0 |
| openai:task | 0.192 | 0.153 | 0.130 | 1.000 | 1335.4 | 0 |
| openai:task-top | 0.192 | 0.153 | 0.130 | 1.000 | 1410.0 | 0 |
| openai:capability | 0.192 | 0.153 | 0.130 | 1.000 | 1410.8 | 0 |
| openai:capability-top | 0.192 | 0.153 | 0.130 | 1.000 | 1409.8 | 0 |
| openai:task+intent | 0.174 | 0.134 | 0.111 | 1.000 | 1374.5 | 0 |
| label:task | 0.192 | 0.153 | 0.130 | 1.000 | 1681.8 | 0 |
| label:capability | 0.192 | 0.153 | 0.130 | 1.000 | 2119.8 | 0 |
| fixed:why | 0.145 | 0.128 | 0.111 | 1.000 | 1737.3 | 0 |
| fixed:when | 0.175 | 0.139 | 0.111 | 1.000 | 1591.3 | 0 |
| fixed:what | 0.192 | 0.134 | 0.111 | 1.000 | 1773.8 | 0 |
| fixed:related | 0.192 | 0.134 | 0.111 | 1.000 | 1865.5 | 0 |
| fixed:general | 0.192 | 0.134 | 0.111 | 1.000 | 1589.2 | 0 |
| fixed:who_is | 0.192 | 0.134 | 0.111 | 1.000 | 1952.5 | 0 |
| fixed:how_does | 0.257 | 0.157 | 0.130 | 1.000 | 1592.4 | 0 |

### development, records_first

| Arm | nDCG@5 | Required evidence in top 5 | All required in top 5 | Right to answer or abstain | Median ms | Failed calls |
|---|---|---|---|---|---|---|
| baseline | 0.114 | 0.093 | 0.093 | 1.000 | 1681.8 | 0 |
| jev:ontology | 0.135 | 0.093 | 0.093 | 1.000 | 1271.5 | 0 |
| jev:task | 0.130 | 0.093 | 0.093 | 1.000 | 1388.7 | 0 |
| jev:task-top | 0.118 | 0.093 | 0.093 | 1.000 | 1425.5 | 0 |
| jev:capability | 0.122 | 0.093 | 0.093 | 1.000 | 1648.1 | 0 |
| jev:capability-top | 0.131 | 0.111 | 0.111 | 1.000 | 1413.5 | 0 |
| jev:task+intent | 0.136 | 0.093 | 0.093 | 1.000 | 1392.0 | 0 |
| openai:ontology | 0.138 | 0.093 | 0.093 | 1.000 | 1240.0 | 0 |
| openai:task | 0.134 | 0.093 | 0.093 | 1.000 | 1335.4 | 0 |
| openai:task-top | 0.128 | 0.093 | 0.093 | 1.000 | 1410.0 | 0 |
| openai:capability | 0.139 | 0.111 | 0.111 | 1.000 | 1410.8 | 0 |
| openai:capability-top | 0.138 | 0.111 | 0.111 | 1.000 | 1409.8 | 0 |
| openai:task+intent | 0.127 | 0.093 | 0.093 | 1.000 | 1374.5 | 0 |
| label:task | 0.114 | 0.093 | 0.093 | 1.000 | 1681.8 | 0 |
| label:capability | 0.120 | 0.111 | 0.111 | 1.000 | 2119.8 | 0 |
| fixed:why | 0.083 | 0.093 | 0.093 | 1.000 | 1737.3 | 0 |
| fixed:when | 0.100 | 0.093 | 0.093 | 1.000 | 1591.3 | 0 |
| fixed:what | 0.121 | 0.093 | 0.093 | 1.000 | 1773.8 | 0 |
| fixed:related | 0.121 | 0.093 | 0.093 | 1.000 | 1865.5 | 0 |
| fixed:general | 0.121 | 0.093 | 0.093 | 1.000 | 1589.2 | 0 |
| fixed:who_is | 0.121 | 0.093 | 0.093 | 1.000 | 1952.5 | 0 |
| fixed:how_does | 0.146 | 0.093 | 0.093 | 1.000 | 1592.4 | 0 |

### development, events_first

| Arm | nDCG@5 | Required evidence in top 5 | All required in top 5 | Right to answer or abstain | Median ms | Failed calls |
|---|---|---|---|---|---|---|
| baseline | 0.192 | 0.153 | 0.130 | 1.000 | 1681.8 | 0 |
| jev:ontology | 0.192 | 0.153 | 0.130 | 1.000 | 1271.5 | 0 |
| jev:task | 0.192 | 0.153 | 0.130 | 1.000 | 1388.7 | 0 |
| jev:task-top | 0.192 | 0.153 | 0.130 | 1.000 | 1425.5 | 0 |
| jev:capability | 0.192 | 0.153 | 0.130 | 1.000 | 1648.1 | 0 |
| jev:capability-top | 0.192 | 0.153 | 0.130 | 1.000 | 1413.5 | 0 |
| jev:task+intent | 0.190 | 0.134 | 0.111 | 1.000 | 1392.0 | 0 |
| openai:ontology | 0.192 | 0.153 | 0.130 | 1.000 | 1240.0 | 0 |
| openai:task | 0.192 | 0.153 | 0.130 | 1.000 | 1335.4 | 0 |
| openai:task-top | 0.192 | 0.153 | 0.130 | 1.000 | 1410.0 | 0 |
| openai:capability | 0.192 | 0.153 | 0.130 | 1.000 | 1410.8 | 0 |
| openai:capability-top | 0.192 | 0.153 | 0.130 | 1.000 | 1409.8 | 0 |
| openai:task+intent | 0.174 | 0.134 | 0.111 | 1.000 | 1374.5 | 0 |
| label:task | 0.192 | 0.153 | 0.130 | 1.000 | 1681.8 | 0 |
| label:capability | 0.192 | 0.153 | 0.130 | 1.000 | 2119.8 | 0 |
| fixed:why | 0.145 | 0.128 | 0.111 | 1.000 | 1737.3 | 0 |
| fixed:when | 0.175 | 0.139 | 0.111 | 1.000 | 1591.3 | 0 |
| fixed:what | 0.192 | 0.134 | 0.111 | 1.000 | 1773.8 | 0 |
| fixed:related | 0.192 | 0.134 | 0.111 | 1.000 | 1865.5 | 0 |
| fixed:general | 0.192 | 0.134 | 0.111 | 1.000 | 1589.2 | 0 |
| fixed:who_is | 0.192 | 0.134 | 0.111 | 1.000 | 1952.5 | 0 |
| fixed:how_does | 0.257 | 0.157 | 0.130 | 1.000 | 1592.4 | 0 |

### held_out, events_only

| Arm | nDCG@5 | Required evidence in top 5 | All required in top 5 | Right to answer or abstain | Median ms | Failed calls |
|---|---|---|---|---|---|---|
| baseline | 0.068 | 0.073 | 0.068 | 0.333 | 1319.1 | 0 |
| jev:ontology | 0.068 | 0.073 | 0.068 | 0.333 | 874.8 | 0 |
| jev:task | 0.068 | 0.073 | 0.068 | 0.333 | 963.0 | 0 |
| jev:task-top | 0.068 | 0.073 | 0.068 | 0.333 | 1085.2 | 0 |
| jev:capability | 0.068 | 0.073 | 0.068 | 0.333 | 1432.4 | 0 |
| jev:capability-top | 0.068 | 0.073 | 0.068 | 0.333 | 1024.5 | 0 |
| jev:task+intent | 0.069 | 0.073 | 0.068 | 0.333 | 1010.0 | 0 |
| openai:ontology | 0.068 | 0.073 | 0.068 | 0.333 | 864.5 | 0 |
| openai:task | 0.068 | 0.073 | 0.068 | 0.333 | 997.9 | 0 |
| openai:task-top | 0.068 | 0.073 | 0.068 | 0.333 | 1074.6 | 0 |
| openai:capability | 0.068 | 0.073 | 0.068 | 0.333 | 1250.0 | 0 |
| openai:capability-top | 0.068 | 0.073 | 0.068 | 0.333 | 1024.3 | 0 |
| openai:task+intent | 0.068 | 0.066 | 0.062 | 0.333 | 1028.0 | 0 |
| label:task | 0.068 | 0.073 | 0.068 | 0.333 | 1319.1 | 0 |
| label:capability | 0.068 | 0.073 | 0.068 | 0.333 | 1795.0 | 0 |
| fixed:why | 0.043 | 0.054 | 0.049 | 0.333 | 1321.0 | 0 |
| fixed:when | 0.057 | 0.060 | 0.056 | 0.333 | 1299.8 | 0 |
| fixed:what | 0.069 | 0.073 | 0.068 | 0.333 | 1339.0 | 0 |
| fixed:related | 0.069 | 0.073 | 0.068 | 0.333 | 1369.9 | 0 |
| fixed:general | 0.069 | 0.073 | 0.068 | 0.333 | 1295.3 | 0 |
| fixed:who_is | 0.069 | 0.073 | 0.068 | 0.333 | 1369.9 | 0 |
| fixed:how_does | 0.100 | 0.082 | 0.074 | 0.333 | 1299.8 | 0 |

### held_out, records_first

| Arm | nDCG@5 | Required evidence in top 5 | All required in top 5 | Right to answer or abstain | Median ms | Failed calls |
|---|---|---|---|---|---|---|
| baseline | 0.040 | 0.058 | 0.056 | 0.938 | 1319.1 | 0 |
| jev:ontology | 0.046 | 0.058 | 0.056 | 0.815 | 874.8 | 0 |
| jev:task | 0.045 | 0.058 | 0.056 | 0.815 | 963.0 | 0 |
| jev:task-top | 0.044 | 0.058 | 0.056 | 0.852 | 1085.2 | 0 |
| jev:capability | 0.044 | 0.058 | 0.056 | 0.833 | 1432.4 | 0 |
| jev:capability-top | 0.048 | 0.058 | 0.056 | 0.778 | 1024.5 | 0 |
| jev:task+intent | 0.044 | 0.058 | 0.056 | 0.815 | 1010.0 | 0 |
| openai:ontology | 0.046 | 0.058 | 0.056 | 0.833 | 864.5 | 0 |
| openai:task | 0.042 | 0.058 | 0.056 | 0.827 | 997.9 | 0 |
| openai:task-top | 0.043 | 0.058 | 0.056 | 0.846 | 1074.6 | 0 |
| openai:capability | 0.044 | 0.058 | 0.056 | 0.815 | 1250.0 | 0 |
| openai:capability-top | 0.044 | 0.058 | 0.056 | 0.772 | 1024.3 | 0 |
| openai:task+intent | 0.041 | 0.058 | 0.056 | 0.827 | 1028.0 | 0 |
| label:task | 0.040 | 0.058 | 0.056 | 0.938 | 1319.1 | 0 |
| label:capability | 0.040 | 0.051 | 0.049 | 0.914 | 1795.0 | 0 |
| fixed:why | 0.026 | 0.039 | 0.037 | 0.938 | 1321.0 | 0 |
| fixed:when | 0.034 | 0.045 | 0.043 | 0.938 | 1299.8 | 0 |
| fixed:what | 0.039 | 0.051 | 0.049 | 0.938 | 1339.0 | 0 |
| fixed:related | 0.039 | 0.051 | 0.049 | 0.938 | 1369.9 | 0 |
| fixed:general | 0.039 | 0.051 | 0.049 | 0.938 | 1295.3 | 0 |
| fixed:who_is | 0.039 | 0.051 | 0.049 | 0.938 | 1369.9 | 0 |
| fixed:how_does | 0.050 | 0.064 | 0.062 | 0.938 | 1299.8 | 0 |

### held_out, events_first

| Arm | nDCG@5 | Required evidence in top 5 | All required in top 5 | Right to answer or abstain | Median ms | Failed calls |
|---|---|---|---|---|---|---|
| baseline | 0.072 | 0.075 | 0.068 | 0.938 | 1319.1 | 0 |
| jev:ontology | 0.070 | 0.075 | 0.068 | 0.815 | 874.8 | 0 |
| jev:task | 0.070 | 0.075 | 0.068 | 0.815 | 963.0 | 0 |
| jev:task-top | 0.071 | 0.075 | 0.068 | 0.852 | 1085.2 | 0 |
| jev:capability | 0.070 | 0.075 | 0.068 | 0.833 | 1432.4 | 0 |
| jev:capability-top | 0.072 | 0.075 | 0.068 | 0.778 | 1024.5 | 0 |
| jev:task+intent | 0.071 | 0.075 | 0.068 | 0.815 | 1010.0 | 0 |
| openai:ontology | 0.070 | 0.075 | 0.068 | 0.833 | 864.5 | 0 |
| openai:task | 0.070 | 0.075 | 0.068 | 0.827 | 997.9 | 0 |
| openai:task-top | 0.070 | 0.075 | 0.068 | 0.846 | 1074.6 | 0 |
| openai:capability | 0.070 | 0.075 | 0.068 | 0.815 | 1250.0 | 0 |
| openai:capability-top | 0.072 | 0.075 | 0.068 | 0.772 | 1024.3 | 0 |
| openai:task+intent | 0.069 | 0.068 | 0.062 | 0.827 | 1028.0 | 0 |
| label:task | 0.072 | 0.075 | 0.068 | 0.938 | 1319.1 | 0 |
| label:capability | 0.072 | 0.075 | 0.068 | 0.914 | 1795.0 | 0 |
| fixed:why | 0.046 | 0.056 | 0.049 | 0.938 | 1321.0 | 0 |
| fixed:when | 0.060 | 0.062 | 0.056 | 0.938 | 1299.8 | 0 |
| fixed:what | 0.072 | 0.075 | 0.068 | 0.938 | 1339.0 | 0 |
| fixed:related | 0.072 | 0.075 | 0.068 | 0.938 | 1369.9 | 0 |
| fixed:general | 0.072 | 0.075 | 0.068 | 0.938 | 1295.3 | 0 |
| fixed:who_is | 0.072 | 0.075 | 0.068 | 0.938 | 1369.9 | 0 |
| fixed:how_does | 0.104 | 0.084 | 0.074 | 0.938 | 1299.8 | 0 |

### development, records_first, by how many ontologies the answer needs

| Arm | nDCG@5 single (28) | Required in top 5 single | nDCG@5 cross (26) | Required in top 5 cross |
|---|---|---|---|---|
| baseline | 0.186 | 0.179 | 0.036 | 0.000 |
| jev:ontology | 0.222 | 0.179 | 0.042 | 0.000 |
| jev:task | 0.222 | 0.179 | 0.031 | 0.000 |
| jev:task-top | 0.201 | 0.179 | 0.029 | 0.000 |
| jev:capability | 0.211 | 0.179 | 0.026 | 0.000 |
| jev:capability-top | 0.225 | 0.214 | 0.029 | 0.000 |
| jev:task+intent | 0.224 | 0.179 | 0.041 | 0.000 |
| openai:ontology | 0.222 | 0.179 | 0.048 | 0.000 |
| openai:task | 0.222 | 0.179 | 0.040 | 0.000 |
| openai:task-top | 0.211 | 0.179 | 0.038 | 0.000 |
| openai:capability | 0.225 | 0.214 | 0.046 | 0.000 |
| openai:capability-top | 0.225 | 0.214 | 0.045 | 0.000 |
| openai:task+intent | 0.213 | 0.179 | 0.034 | 0.000 |
| label:task | 0.186 | 0.179 | 0.036 | 0.000 |
| label:capability | 0.198 | 0.214 | 0.036 | 0.000 |
| fixed:why | 0.141 | 0.179 | 0.020 | 0.000 |
| fixed:when | 0.168 | 0.179 | 0.027 | 0.000 |
| fixed:what | 0.191 | 0.179 | 0.046 | 0.000 |
| fixed:related | 0.191 | 0.179 | 0.046 | 0.000 |
| fixed:general | 0.191 | 0.179 | 0.046 | 0.000 |
| fixed:who_is | 0.191 | 0.179 | 0.046 | 0.000 |
| fixed:how_does | 0.225 | 0.179 | 0.060 | 0.000 |

### held_out, records_first, by how many ontologies the answer needs

| Arm | nDCG@5 single (80) | Required in top 5 single | nDCG@5 cross (82) | Required in top 5 cross |
|---|---|---|---|---|
| baseline | 0.063 | 0.117 | 0.017 | 0.000 |
| jev:ontology | 0.077 | 0.117 | 0.016 | 0.000 |
| jev:task | 0.074 | 0.117 | 0.016 | 0.000 |
| jev:task-top | 0.068 | 0.117 | 0.020 | 0.000 |
| jev:capability | 0.070 | 0.117 | 0.019 | 0.000 |
| jev:capability-top | 0.072 | 0.117 | 0.025 | 0.000 |
| jev:task+intent | 0.073 | 0.117 | 0.016 | 0.000 |
| openai:ontology | 0.077 | 0.117 | 0.016 | 0.000 |
| openai:task | 0.074 | 0.117 | 0.011 | 0.000 |
| openai:task-top | 0.068 | 0.117 | 0.019 | 0.000 |
| openai:capability | 0.070 | 0.117 | 0.018 | 0.000 |
| openai:capability-top | 0.069 | 0.117 | 0.020 | 0.000 |
| openai:task+intent | 0.072 | 0.117 | 0.011 | 0.000 |
| label:task | 0.063 | 0.117 | 0.017 | 0.000 |
| label:capability | 0.062 | 0.104 | 0.018 | 0.000 |
| fixed:why | 0.039 | 0.079 | 0.012 | 0.000 |
| fixed:when | 0.053 | 0.092 | 0.015 | 0.000 |
| fixed:what | 0.060 | 0.104 | 0.018 | 0.000 |
| fixed:related | 0.060 | 0.104 | 0.018 | 0.000 |
| fixed:general | 0.060 | 0.104 | 0.018 | 0.000 |
| fixed:who_is | 0.060 | 0.104 | 0.018 | 0.000 |
| fixed:how_does | 0.080 | 0.129 | 0.021 | 0.000 |

