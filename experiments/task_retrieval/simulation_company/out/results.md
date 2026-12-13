Backend: spanner. Ontology version: sha256:e33612a3a842af2b.

### development, events_only

| Arm | nDCG@5 | Required evidence in top 5 | All required in top 5 | Right to answer or abstain | Median ms | Failed calls |
|---|---|---|---|---|---|---|
| baseline | 0.209 | 0.190 | 0.167 | 1.000 | 2592.7 | 1 |
| jev:ontology | 0.209 | 0.190 | 0.167 | 1.000 | 1941.0 | 0 |
| jev:task | 0.209 | 0.190 | 0.167 | 1.000 | 2069.4 | 0 |
| jev:task-top | 0.209 | 0.190 | 0.167 | 1.000 | 2462.8 | 1 |
| jev:capability | 0.209 | 0.190 | 0.167 | 1.000 | 2902.6 | 2 |
| jev:capability-top | 0.209 | 0.190 | 0.167 | 1.000 | 2512.6 | 1 |
| jev:task+intent | 0.180 | 0.153 | 0.130 | 1.000 | 2197.8 | 0 |
| openai:ontology | 0.209 | 0.190 | 0.167 | 1.000 | 1896.7 | 1 |
| openai:task | 0.209 | 0.190 | 0.167 | 1.000 | 1994.8 | 1 |
| openai:task-top | 0.209 | 0.190 | 0.167 | 1.000 | 2455.4 | 1 |
| openai:capability | 0.209 | 0.190 | 0.167 | 1.000 | 2414.6 | 1 |
| openai:capability-top | 0.209 | 0.190 | 0.167 | 1.000 | 2496.6 | 1 |
| openai:task+intent | 0.180 | 0.153 | 0.130 | 1.000 | 2199.5 | 1 |
| label:task | 0.209 | 0.190 | 0.167 | 1.000 | 2592.7 | 1 |
| label:capability | 0.209 | 0.190 | 0.167 | 1.000 | 3770.9 | 2 |
| fixed:why | 0.119 | 0.128 | 0.111 | 1.000 | 2703.6 | 1 |
| fixed:when | 0.186 | 0.153 | 0.130 | 1.000 | 2720.1 | 1 |
| fixed:what | 0.186 | 0.153 | 0.130 | 1.000 | 2808.3 | 1 |
| fixed:related | 0.186 | 0.153 | 0.130 | 1.000 | 2980.5 | 1 |
| fixed:general | 0.186 | 0.153 | 0.130 | 1.000 | 2553.2 | 1 |
| fixed:who_is | 0.186 | 0.153 | 0.130 | 1.000 | 3095.6 | 1 |
| fixed:how_does | 0.313 | 0.222 | 0.167 | 1.000 | 2526.8 | 1 |

### development, records_first

| Arm | nDCG@5 | Required evidence in top 5 | All required in top 5 | Right to answer or abstain | Median ms | Failed calls |
|---|---|---|---|---|---|---|
| baseline | 0.119 | 0.130 | 0.130 | 1.000 | 2592.7 | 1 |
| jev:ontology | 0.151 | 0.130 | 0.130 | 1.000 | 1941.0 | 0 |
| jev:task | 0.146 | 0.111 | 0.111 | 1.000 | 2069.4 | 0 |
| jev:task-top | 0.109 | 0.111 | 0.111 | 1.000 | 2462.8 | 1 |
| jev:capability | 0.112 | 0.117 | 0.111 | 1.000 | 2902.6 | 2 |
| jev:capability-top | 0.116 | 0.117 | 0.111 | 1.000 | 2512.6 | 1 |
| jev:task+intent | 0.139 | 0.093 | 0.093 | 1.000 | 2197.8 | 0 |
| openai:ontology | 0.149 | 0.130 | 0.130 | 1.000 | 1896.7 | 1 |
| openai:task | 0.144 | 0.111 | 0.111 | 1.000 | 1994.8 | 1 |
| openai:task-top | 0.120 | 0.111 | 0.111 | 1.000 | 2455.4 | 1 |
| openai:capability | 0.122 | 0.117 | 0.111 | 1.000 | 2414.6 | 1 |
| openai:capability-top | 0.116 | 0.117 | 0.111 | 1.000 | 2496.6 | 1 |
| openai:task+intent | 0.144 | 0.111 | 0.111 | 1.000 | 2199.5 | 1 |
| label:task | 0.119 | 0.130 | 0.130 | 1.000 | 2592.7 | 1 |
| label:capability | 0.118 | 0.111 | 0.111 | 1.000 | 3770.9 | 2 |
| fixed:why | 0.086 | 0.111 | 0.111 | 1.000 | 2703.6 | 1 |
| fixed:when | 0.112 | 0.111 | 0.111 | 1.000 | 2720.1 | 1 |
| fixed:what | 0.112 | 0.111 | 0.111 | 1.000 | 2808.3 | 1 |
| fixed:related | 0.112 | 0.111 | 0.111 | 1.000 | 2980.5 | 1 |
| fixed:general | 0.112 | 0.111 | 0.111 | 1.000 | 2553.2 | 1 |
| fixed:who_is | 0.112 | 0.111 | 0.111 | 1.000 | 3095.6 | 1 |
| fixed:how_does | 0.150 | 0.130 | 0.130 | 1.000 | 2526.8 | 1 |

### development, events_first

| Arm | nDCG@5 | Required evidence in top 5 | All required in top 5 | Right to answer or abstain | Median ms | Failed calls |
|---|---|---|---|---|---|---|
| baseline | 0.209 | 0.190 | 0.167 | 1.000 | 2592.7 | 1 |
| jev:ontology | 0.209 | 0.190 | 0.167 | 1.000 | 1941.0 | 0 |
| jev:task | 0.209 | 0.190 | 0.167 | 1.000 | 2069.4 | 0 |
| jev:task-top | 0.209 | 0.190 | 0.167 | 1.000 | 2462.8 | 1 |
| jev:capability | 0.209 | 0.190 | 0.167 | 1.000 | 2902.6 | 2 |
| jev:capability-top | 0.209 | 0.190 | 0.167 | 1.000 | 2512.6 | 1 |
| jev:task+intent | 0.180 | 0.153 | 0.130 | 1.000 | 2197.8 | 0 |
| openai:ontology | 0.209 | 0.190 | 0.167 | 1.000 | 1896.7 | 1 |
| openai:task | 0.209 | 0.190 | 0.167 | 1.000 | 1994.8 | 1 |
| openai:task-top | 0.209 | 0.190 | 0.167 | 1.000 | 2455.4 | 1 |
| openai:capability | 0.209 | 0.190 | 0.167 | 1.000 | 2414.6 | 1 |
| openai:capability-top | 0.209 | 0.190 | 0.167 | 1.000 | 2496.6 | 1 |
| openai:task+intent | 0.180 | 0.153 | 0.130 | 1.000 | 2199.5 | 1 |
| label:task | 0.209 | 0.190 | 0.167 | 1.000 | 2592.7 | 1 |
| label:capability | 0.209 | 0.190 | 0.167 | 1.000 | 3770.9 | 2 |
| fixed:why | 0.119 | 0.128 | 0.111 | 1.000 | 2703.6 | 1 |
| fixed:when | 0.186 | 0.153 | 0.130 | 1.000 | 2720.1 | 1 |
| fixed:what | 0.186 | 0.153 | 0.130 | 1.000 | 2808.3 | 1 |
| fixed:related | 0.186 | 0.153 | 0.130 | 1.000 | 2980.5 | 1 |
| fixed:general | 0.186 | 0.153 | 0.130 | 1.000 | 2553.2 | 1 |
| fixed:who_is | 0.186 | 0.153 | 0.130 | 1.000 | 3095.6 | 1 |
| fixed:how_does | 0.313 | 0.222 | 0.167 | 1.000 | 2526.8 | 1 |

### held_out, events_only

| Arm | nDCG@5 | Required evidence in top 5 | All required in top 5 | Right to answer or abstain | Median ms | Failed calls |
|---|---|---|---|---|---|---|
| baseline | 0.069 | 0.085 | 0.080 | 0.333 | 2164.2 | 2 |
| jev:ontology | 0.069 | 0.085 | 0.080 | 0.333 | 1378.5 | 1 |
| jev:task | 0.069 | 0.085 | 0.080 | 0.333 | 1502.8 | 1 |
| jev:task-top | 0.069 | 0.085 | 0.080 | 0.333 | 1972.8 | 2 |
| jev:capability | 0.069 | 0.085 | 0.080 | 0.333 | 2656.4 | 1 |
| jev:capability-top | 0.069 | 0.085 | 0.080 | 0.333 | 1986.8 | 1 |
| jev:task+intent | 0.064 | 0.073 | 0.068 | 0.333 | 1605.2 | 1 |
| openai:ontology | 0.069 | 0.085 | 0.080 | 0.333 | 1392.5 | 1 |
| openai:task | 0.069 | 0.085 | 0.080 | 0.333 | 1598.4 | 2 |
| openai:task-top | 0.069 | 0.085 | 0.080 | 0.333 | 1961.7 | 1 |
| openai:capability | 0.069 | 0.085 | 0.080 | 0.333 | 2125.4 | 1 |
| openai:capability-top | 0.069 | 0.085 | 0.080 | 0.333 | 1967.5 | 1 |
| openai:task+intent | 0.064 | 0.073 | 0.068 | 0.333 | 1622.6 | 2 |
| label:task | 0.069 | 0.085 | 0.080 | 0.333 | 2164.2 | 2 |
| label:capability | 0.069 | 0.085 | 0.080 | 0.333 | 3341.6 | 2 |
| fixed:why | 0.037 | 0.054 | 0.049 | 0.333 | 2176.8 | 2 |
| fixed:when | 0.064 | 0.073 | 0.068 | 0.333 | 2164.7 | 2 |
| fixed:what | 0.064 | 0.073 | 0.068 | 0.333 | 2214.8 | 2 |
| fixed:related | 0.064 | 0.073 | 0.068 | 0.333 | 2232.1 | 2 |
| fixed:general | 0.064 | 0.073 | 0.068 | 0.333 | 2147.0 | 2 |
| fixed:who_is | 0.064 | 0.073 | 0.068 | 0.333 | 2240.7 | 2 |
| fixed:how_does | 0.112 | 0.113 | 0.099 | 0.333 | 2150.0 | 2 |

### held_out, records_first

| Arm | nDCG@5 | Required evidence in top 5 | All required in top 5 | Right to answer or abstain | Median ms | Failed calls |
|---|---|---|---|---|---|---|
| baseline | 0.053 | 0.071 | 0.068 | 0.920 | 2164.2 | 2 |
| jev:ontology | 0.057 | 0.077 | 0.074 | 0.796 | 1378.5 | 1 |
| jev:task | 0.056 | 0.077 | 0.074 | 0.802 | 1502.8 | 1 |
| jev:task-top | 0.054 | 0.090 | 0.086 | 0.926 | 1972.8 | 2 |
| jev:capability | 0.056 | 0.090 | 0.086 | 0.920 | 2656.4 | 1 |
| jev:capability-top | 0.056 | 0.090 | 0.086 | 0.914 | 1986.8 | 1 |
| jev:task+intent | 0.055 | 0.077 | 0.074 | 0.802 | 1605.2 | 1 |
| openai:ontology | 0.055 | 0.071 | 0.068 | 0.827 | 1392.5 | 1 |
| openai:task | 0.053 | 0.071 | 0.068 | 0.833 | 1598.4 | 2 |
| openai:task-top | 0.056 | 0.090 | 0.086 | 0.920 | 1961.7 | 1 |
| openai:capability | 0.053 | 0.077 | 0.074 | 0.895 | 2125.4 | 1 |
| openai:capability-top | 0.055 | 0.090 | 0.086 | 0.907 | 1967.5 | 1 |
| openai:task+intent | 0.052 | 0.071 | 0.068 | 0.833 | 1622.6 | 2 |
| label:task | 0.053 | 0.071 | 0.068 | 0.920 | 2164.2 | 2 |
| label:capability | 0.054 | 0.074 | 0.074 | 0.907 | 3341.6 | 2 |
| fixed:why | 0.037 | 0.059 | 0.056 | 0.920 | 2176.8 | 2 |
| fixed:when | 0.052 | 0.071 | 0.068 | 0.920 | 2164.7 | 2 |
| fixed:what | 0.052 | 0.071 | 0.068 | 0.920 | 2214.8 | 2 |
| fixed:related | 0.052 | 0.071 | 0.068 | 0.920 | 2232.1 | 2 |
| fixed:general | 0.052 | 0.071 | 0.068 | 0.920 | 2147.0 | 2 |
| fixed:who_is | 0.052 | 0.071 | 0.068 | 0.920 | 2240.7 | 2 |
| fixed:how_does | 0.064 | 0.079 | 0.074 | 0.920 | 2150.0 | 2 |

### held_out, events_first

| Arm | nDCG@5 | Required evidence in top 5 | All required in top 5 | Right to answer or abstain | Median ms | Failed calls |
|---|---|---|---|---|---|---|
| baseline | 0.084 | 0.100 | 0.093 | 0.920 | 2164.2 | 2 |
| jev:ontology | 0.083 | 0.100 | 0.093 | 0.796 | 1378.5 | 1 |
| jev:task | 0.083 | 0.100 | 0.093 | 0.802 | 1502.8 | 1 |
| jev:task-top | 0.082 | 0.106 | 0.099 | 0.926 | 1972.8 | 2 |
| jev:capability | 0.084 | 0.106 | 0.099 | 0.920 | 2656.4 | 1 |
| jev:capability-top | 0.082 | 0.106 | 0.099 | 0.914 | 1986.8 | 1 |
| jev:task+intent | 0.078 | 0.088 | 0.080 | 0.802 | 1605.2 | 1 |
| openai:ontology | 0.082 | 0.094 | 0.086 | 0.827 | 1392.5 | 1 |
| openai:task | 0.081 | 0.094 | 0.086 | 0.833 | 1598.4 | 2 |
| openai:task-top | 0.080 | 0.100 | 0.093 | 0.920 | 1961.7 | 1 |
| openai:capability | 0.080 | 0.094 | 0.086 | 0.895 | 2125.4 | 1 |
| openai:capability-top | 0.080 | 0.100 | 0.093 | 0.907 | 1967.5 | 1 |
| openai:task+intent | 0.076 | 0.082 | 0.074 | 0.833 | 1622.6 | 2 |
| label:task | 0.084 | 0.100 | 0.093 | 0.920 | 2164.2 | 2 |
| label:capability | 0.083 | 0.097 | 0.093 | 0.907 | 3341.6 | 2 |
| fixed:why | 0.051 | 0.069 | 0.062 | 0.920 | 2176.8 | 2 |
| fixed:when | 0.079 | 0.088 | 0.080 | 0.920 | 2164.7 | 2 |
| fixed:what | 0.079 | 0.088 | 0.080 | 0.920 | 2214.8 | 2 |
| fixed:related | 0.079 | 0.088 | 0.080 | 0.920 | 2232.1 | 2 |
| fixed:general | 0.079 | 0.088 | 0.080 | 0.920 | 2147.0 | 2 |
| fixed:who_is | 0.079 | 0.088 | 0.080 | 0.920 | 2240.7 | 2 |
| fixed:how_does | 0.127 | 0.128 | 0.111 | 0.920 | 2150.0 | 2 |

### development, records_first, by how many ontologies the answer needs

| Arm | nDCG@5 single (28) | Required in top 5 single | nDCG@5 cross (26) | Required in top 5 cross |
|---|---|---|---|---|
| baseline | 0.180 | 0.214 | 0.053 | 0.038 |
| jev:ontology | 0.245 | 0.250 | 0.051 | 0.000 |
| jev:task | 0.235 | 0.214 | 0.051 | 0.000 |
| jev:task-top | 0.171 | 0.214 | 0.042 | 0.000 |
| jev:capability | 0.164 | 0.190 | 0.057 | 0.038 |
| jev:capability-top | 0.171 | 0.190 | 0.057 | 0.038 |
| jev:task+intent | 0.221 | 0.179 | 0.051 | 0.000 |
| openai:ontology | 0.230 | 0.214 | 0.062 | 0.038 |
| openai:task | 0.221 | 0.179 | 0.062 | 0.038 |
| openai:task-top | 0.192 | 0.214 | 0.042 | 0.000 |
| openai:capability | 0.179 | 0.190 | 0.060 | 0.038 |
| openai:capability-top | 0.171 | 0.190 | 0.057 | 0.038 |
| openai:task+intent | 0.221 | 0.179 | 0.062 | 0.038 |
| label:task | 0.180 | 0.214 | 0.053 | 0.038 |
| label:capability | 0.179 | 0.179 | 0.051 | 0.038 |
| fixed:why | 0.126 | 0.179 | 0.042 | 0.038 |
| fixed:when | 0.166 | 0.179 | 0.053 | 0.038 |
| fixed:what | 0.166 | 0.179 | 0.053 | 0.038 |
| fixed:related | 0.166 | 0.179 | 0.053 | 0.038 |
| fixed:general | 0.166 | 0.179 | 0.053 | 0.038 |
| fixed:who_is | 0.166 | 0.179 | 0.053 | 0.038 |
| fixed:how_does | 0.220 | 0.214 | 0.075 | 0.038 |

### held_out, records_first, by how many ontologies the answer needs

| Arm | nDCG@5 single (80) | Required in top 5 single | nDCG@5 cross (82) | Required in top 5 cross |
|---|---|---|---|---|
| baseline | 0.083 | 0.138 | 0.025 | 0.006 |
| jev:ontology | 0.089 | 0.138 | 0.025 | 0.018 |
| jev:task | 0.088 | 0.138 | 0.025 | 0.018 |
| jev:task-top | 0.081 | 0.150 | 0.028 | 0.030 |
| jev:capability | 0.084 | 0.150 | 0.029 | 0.030 |
| jev:capability-top | 0.087 | 0.163 | 0.025 | 0.018 |
| jev:task+intent | 0.085 | 0.138 | 0.025 | 0.018 |
| openai:ontology | 0.084 | 0.125 | 0.027 | 0.018 |
| openai:task | 0.083 | 0.125 | 0.023 | 0.018 |
| openai:task-top | 0.084 | 0.150 | 0.029 | 0.030 |
| openai:capability | 0.080 | 0.138 | 0.026 | 0.018 |
| openai:capability-top | 0.082 | 0.150 | 0.028 | 0.030 |
| openai:task+intent | 0.080 | 0.125 | 0.023 | 0.018 |
| label:task | 0.083 | 0.138 | 0.025 | 0.006 |
| label:capability | 0.084 | 0.150 | 0.024 | 0.000 |
| fixed:why | 0.056 | 0.113 | 0.018 | 0.006 |
| fixed:when | 0.080 | 0.138 | 0.025 | 0.006 |
| fixed:what | 0.080 | 0.138 | 0.025 | 0.006 |
| fixed:related | 0.080 | 0.138 | 0.025 | 0.006 |
| fixed:general | 0.080 | 0.138 | 0.025 | 0.006 |
| fixed:who_is | 0.080 | 0.138 | 0.025 | 0.006 |
| fixed:how_does | 0.100 | 0.153 | 0.030 | 0.006 |

