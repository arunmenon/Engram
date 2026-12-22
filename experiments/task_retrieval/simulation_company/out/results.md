Backend: spanner. Ontology version: sha256:86cfc1b09d27157b.

### development, events_only

| Arm | nDCG@5 | Required evidence in top 5 | All required in top 5 | Right to answer or abstain | Median ms | Failed calls |
|---|---|---|---|---|---|---|
| baseline | 0.209 | 0.190 | 0.167 | 1.000 | 1375.4 | 0 |
| jev:ontology | 0.209 | 0.190 | 0.167 | 1.000 | 1045.0 | 0 |
| jev:task | 0.209 | 0.190 | 0.167 | 1.000 | 1116.9 | 0 |
| jev:task-top | 0.209 | 0.190 | 0.167 | 1.000 | 1171.4 | 0 |
| jev:capability | 0.209 | 0.190 | 0.167 | 1.000 | 1377.8 | 0 |
| jev:capability-top | 0.209 | 0.190 | 0.167 | 1.000 | 1201.5 | 0 |
| jev:task+intent | 0.180 | 0.153 | 0.130 | 1.000 | 1174.0 | 0 |
| openai:ontology | 0.209 | 0.190 | 0.167 | 1.000 | 1021.5 | 0 |
| openai:task | 0.209 | 0.190 | 0.167 | 1.000 | 1076.6 | 0 |
| openai:task-top | 0.209 | 0.190 | 0.167 | 1.000 | 1198.8 | 0 |
| openai:capability | 0.209 | 0.190 | 0.167 | 1.000 | 1108.9 | 0 |
| openai:capability-top | 0.209 | 0.190 | 0.167 | 1.000 | 1144.5 | 0 |
| openai:task+intent | 0.180 | 0.153 | 0.130 | 1.000 | 1138.8 | 0 |
| label:task | 0.209 | 0.190 | 0.167 | 1.000 | 1375.4 | 0 |
| label:capability | 0.209 | 0.190 | 0.167 | 1.000 | 1925.6 | 0 |
| fixed:why | 0.119 | 0.128 | 0.111 | 1.000 | 1404.5 | 0 |
| fixed:when | 0.186 | 0.153 | 0.130 | 1.000 | 1428.5 | 0 |
| fixed:what | 0.186 | 0.153 | 0.130 | 1.000 | 1481.6 | 0 |
| fixed:related | 0.186 | 0.153 | 0.130 | 1.000 | 1544.5 | 0 |
| fixed:general | 0.186 | 0.153 | 0.130 | 1.000 | 1342.8 | 0 |
| fixed:who_is | 0.186 | 0.153 | 0.130 | 1.000 | 1604.7 | 0 |
| fixed:how_does | 0.313 | 0.222 | 0.167 | 1.000 | 1352.8 | 0 |

### development, records_first

| Arm | nDCG@5 | Required evidence in top 5 | All required in top 5 | Right to answer or abstain | Median ms | Failed calls |
|---|---|---|---|---|---|---|
| baseline | 0.120 | 0.111 | 0.111 | 1.000 | 1375.4 | 0 |
| jev:ontology | 0.143 | 0.130 | 0.130 | 1.000 | 1045.0 | 0 |
| jev:task | 0.132 | 0.111 | 0.111 | 1.000 | 1116.9 | 0 |
| jev:task-top | 0.115 | 0.111 | 0.111 | 1.000 | 1171.4 | 0 |
| jev:capability | 0.123 | 0.111 | 0.111 | 1.000 | 1377.8 | 0 |
| jev:capability-top | 0.133 | 0.130 | 0.130 | 1.000 | 1201.5 | 0 |
| jev:task+intent | 0.125 | 0.093 | 0.093 | 1.000 | 1174.0 | 0 |
| openai:ontology | 0.142 | 0.130 | 0.130 | 1.000 | 1021.5 | 0 |
| openai:task | 0.133 | 0.111 | 0.111 | 1.000 | 1076.6 | 0 |
| openai:task-top | 0.117 | 0.111 | 0.111 | 1.000 | 1198.8 | 0 |
| openai:capability | 0.138 | 0.130 | 0.130 | 1.000 | 1108.9 | 0 |
| openai:capability-top | 0.137 | 0.130 | 0.130 | 1.000 | 1144.5 | 0 |
| openai:task+intent | 0.126 | 0.093 | 0.093 | 1.000 | 1138.8 | 0 |
| label:task | 0.120 | 0.111 | 0.111 | 1.000 | 1375.4 | 0 |
| label:capability | 0.129 | 0.130 | 0.130 | 1.000 | 1925.6 | 0 |
| fixed:why | 0.068 | 0.093 | 0.093 | 1.000 | 1404.5 | 0 |
| fixed:when | 0.113 | 0.093 | 0.093 | 1.000 | 1428.5 | 0 |
| fixed:what | 0.113 | 0.093 | 0.093 | 1.000 | 1481.6 | 0 |
| fixed:related | 0.113 | 0.093 | 0.093 | 1.000 | 1544.5 | 0 |
| fixed:general | 0.113 | 0.093 | 0.093 | 1.000 | 1342.8 | 0 |
| fixed:who_is | 0.113 | 0.093 | 0.093 | 1.000 | 1604.7 | 0 |
| fixed:how_does | 0.153 | 0.111 | 0.111 | 1.000 | 1352.8 | 0 |

### development, events_first

| Arm | nDCG@5 | Required evidence in top 5 | All required in top 5 | Right to answer or abstain | Median ms | Failed calls |
|---|---|---|---|---|---|---|
| baseline | 0.209 | 0.190 | 0.167 | 1.000 | 1375.4 | 0 |
| jev:ontology | 0.209 | 0.190 | 0.167 | 1.000 | 1045.0 | 0 |
| jev:task | 0.209 | 0.190 | 0.167 | 1.000 | 1116.9 | 0 |
| jev:task-top | 0.209 | 0.190 | 0.167 | 1.000 | 1171.4 | 0 |
| jev:capability | 0.209 | 0.190 | 0.167 | 1.000 | 1377.8 | 0 |
| jev:capability-top | 0.209 | 0.190 | 0.167 | 1.000 | 1201.5 | 0 |
| jev:task+intent | 0.180 | 0.153 | 0.130 | 1.000 | 1174.0 | 0 |
| openai:ontology | 0.209 | 0.190 | 0.167 | 1.000 | 1021.5 | 0 |
| openai:task | 0.209 | 0.190 | 0.167 | 1.000 | 1076.6 | 0 |
| openai:task-top | 0.209 | 0.190 | 0.167 | 1.000 | 1198.8 | 0 |
| openai:capability | 0.209 | 0.190 | 0.167 | 1.000 | 1108.9 | 0 |
| openai:capability-top | 0.209 | 0.190 | 0.167 | 1.000 | 1144.5 | 0 |
| openai:task+intent | 0.180 | 0.153 | 0.130 | 1.000 | 1138.8 | 0 |
| label:task | 0.209 | 0.190 | 0.167 | 1.000 | 1375.4 | 0 |
| label:capability | 0.209 | 0.190 | 0.167 | 1.000 | 1925.6 | 0 |
| fixed:why | 0.119 | 0.128 | 0.111 | 1.000 | 1404.5 | 0 |
| fixed:when | 0.186 | 0.153 | 0.130 | 1.000 | 1428.5 | 0 |
| fixed:what | 0.186 | 0.153 | 0.130 | 1.000 | 1481.6 | 0 |
| fixed:related | 0.186 | 0.153 | 0.130 | 1.000 | 1544.5 | 0 |
| fixed:general | 0.186 | 0.153 | 0.130 | 1.000 | 1342.8 | 0 |
| fixed:who_is | 0.186 | 0.153 | 0.130 | 1.000 | 1604.7 | 0 |
| fixed:how_does | 0.313 | 0.222 | 0.167 | 1.000 | 1352.8 | 0 |

### held_out, events_only

| Arm | nDCG@5 | Required evidence in top 5 | All required in top 5 | Right to answer or abstain | Median ms | Failed calls |
|---|---|---|---|---|---|---|
| baseline | 0.069 | 0.085 | 0.080 | 0.333 | 1171.7 | 0 |
| jev:ontology | 0.069 | 0.085 | 0.080 | 0.333 | 751.8 | 0 |
| jev:task | 0.069 | 0.085 | 0.080 | 0.333 | 824.6 | 0 |
| jev:task-top | 0.069 | 0.085 | 0.080 | 0.333 | 892.5 | 0 |
| jev:capability | 0.069 | 0.085 | 0.080 | 0.333 | 1259.1 | 0 |
| jev:capability-top | 0.069 | 0.085 | 0.080 | 0.333 | 900.8 | 0 |
| jev:task+intent | 0.064 | 0.073 | 0.068 | 0.333 | 863.9 | 0 |
| openai:ontology | 0.069 | 0.085 | 0.080 | 0.333 | 743.8 | 0 |
| openai:task | 0.069 | 0.085 | 0.080 | 0.333 | 871.5 | 0 |
| openai:task-top | 0.069 | 0.085 | 0.080 | 0.333 | 910.5 | 0 |
| openai:capability | 0.069 | 0.085 | 0.080 | 0.333 | 1018.2 | 0 |
| openai:capability-top | 0.069 | 0.085 | 0.080 | 0.333 | 878.5 | 0 |
| openai:task+intent | 0.064 | 0.073 | 0.068 | 0.333 | 881.2 | 0 |
| label:task | 0.069 | 0.085 | 0.080 | 0.333 | 1171.7 | 0 |
| label:capability | 0.069 | 0.085 | 0.080 | 0.333 | 1590.8 | 0 |
| fixed:why | 0.037 | 0.054 | 0.049 | 0.333 | 1161.1 | 0 |
| fixed:when | 0.064 | 0.073 | 0.068 | 0.333 | 1164.7 | 0 |
| fixed:what | 0.064 | 0.073 | 0.068 | 0.333 | 1185.2 | 0 |
| fixed:related | 0.064 | 0.073 | 0.068 | 0.333 | 1222.1 | 0 |
| fixed:general | 0.064 | 0.073 | 0.068 | 0.333 | 1148.9 | 0 |
| fixed:who_is | 0.064 | 0.073 | 0.068 | 0.333 | 1223.0 | 0 |
| fixed:how_does | 0.112 | 0.113 | 0.099 | 0.333 | 1148.9 | 0 |

### held_out, records_first

| Arm | nDCG@5 | Required evidence in top 5 | All required in top 5 | Right to answer or abstain | Median ms | Failed calls |
|---|---|---|---|---|---|---|
| baseline | 0.038 | 0.051 | 0.049 | 0.938 | 1171.7 | 0 |
| jev:ontology | 0.044 | 0.058 | 0.056 | 0.815 | 751.8 | 0 |
| jev:task | 0.043 | 0.058 | 0.056 | 0.815 | 824.6 | 0 |
| jev:task-top | 0.044 | 0.058 | 0.056 | 0.852 | 892.5 | 0 |
| jev:capability | 0.043 | 0.058 | 0.056 | 0.833 | 1259.1 | 0 |
| jev:capability-top | 0.047 | 0.058 | 0.056 | 0.778 | 900.8 | 0 |
| jev:task+intent | 0.040 | 0.051 | 0.049 | 0.815 | 863.9 | 0 |
| openai:ontology | 0.044 | 0.058 | 0.056 | 0.833 | 743.8 | 0 |
| openai:task | 0.041 | 0.058 | 0.056 | 0.827 | 871.5 | 0 |
| openai:task-top | 0.043 | 0.058 | 0.056 | 0.846 | 910.5 | 0 |
| openai:capability | 0.043 | 0.058 | 0.056 | 0.815 | 1018.2 | 0 |
| openai:capability-top | 0.044 | 0.058 | 0.056 | 0.772 | 878.5 | 0 |
| openai:task+intent | 0.038 | 0.051 | 0.049 | 0.827 | 881.2 | 0 |
| label:task | 0.038 | 0.051 | 0.049 | 0.938 | 1171.7 | 0 |
| label:capability | 0.043 | 0.058 | 0.056 | 0.914 | 1590.8 | 0 |
| fixed:why | 0.026 | 0.045 | 0.043 | 0.938 | 1161.1 | 0 |
| fixed:when | 0.036 | 0.045 | 0.043 | 0.938 | 1164.7 | 0 |
| fixed:what | 0.036 | 0.045 | 0.043 | 0.938 | 1185.2 | 0 |
| fixed:related | 0.036 | 0.045 | 0.043 | 0.938 | 1222.1 | 0 |
| fixed:general | 0.036 | 0.045 | 0.043 | 0.938 | 1148.9 | 0 |
| fixed:who_is | 0.036 | 0.045 | 0.043 | 0.938 | 1223.0 | 0 |
| fixed:how_does | 0.053 | 0.072 | 0.068 | 0.938 | 1148.9 | 0 |

### held_out, events_first

| Arm | nDCG@5 | Required evidence in top 5 | All required in top 5 | Right to answer or abstain | Median ms | Failed calls |
|---|---|---|---|---|---|---|
| baseline | 0.072 | 0.087 | 0.080 | 0.938 | 1171.7 | 0 |
| jev:ontology | 0.071 | 0.087 | 0.080 | 0.815 | 751.8 | 0 |
| jev:task | 0.071 | 0.087 | 0.080 | 0.815 | 824.6 | 0 |
| jev:task-top | 0.071 | 0.087 | 0.080 | 0.852 | 892.5 | 0 |
| jev:capability | 0.071 | 0.087 | 0.080 | 0.833 | 1259.1 | 0 |
| jev:capability-top | 0.072 | 0.087 | 0.080 | 0.778 | 900.8 | 0 |
| jev:task+intent | 0.066 | 0.075 | 0.068 | 0.815 | 863.9 | 0 |
| openai:ontology | 0.071 | 0.087 | 0.080 | 0.833 | 743.8 | 0 |
| openai:task | 0.071 | 0.087 | 0.080 | 0.827 | 871.5 | 0 |
| openai:task-top | 0.071 | 0.087 | 0.080 | 0.846 | 910.5 | 0 |
| openai:capability | 0.071 | 0.087 | 0.080 | 0.815 | 1018.2 | 0 |
| openai:capability-top | 0.072 | 0.087 | 0.080 | 0.772 | 878.5 | 0 |
| openai:task+intent | 0.066 | 0.075 | 0.068 | 0.827 | 881.2 | 0 |
| label:task | 0.072 | 0.087 | 0.080 | 0.938 | 1171.7 | 0 |
| label:capability | 0.072 | 0.087 | 0.080 | 0.914 | 1590.8 | 0 |
| fixed:why | 0.040 | 0.056 | 0.049 | 0.938 | 1161.1 | 0 |
| fixed:when | 0.067 | 0.075 | 0.068 | 0.938 | 1164.7 | 0 |
| fixed:what | 0.067 | 0.075 | 0.068 | 0.938 | 1185.2 | 0 |
| fixed:related | 0.067 | 0.075 | 0.068 | 0.938 | 1222.1 | 0 |
| fixed:general | 0.067 | 0.075 | 0.068 | 0.938 | 1148.9 | 0 |
| fixed:who_is | 0.067 | 0.075 | 0.068 | 0.938 | 1223.0 | 0 |
| fixed:how_does | 0.115 | 0.115 | 0.099 | 0.938 | 1148.9 | 0 |

### development, records_first, by how many ontologies the answer needs

| Arm | nDCG@5 single (28) | Required in top 5 single | nDCG@5 cross (26) | Required in top 5 cross |
|---|---|---|---|---|
| baseline | 0.189 | 0.214 | 0.046 | 0.000 |
| jev:ontology | 0.227 | 0.250 | 0.052 | 0.000 |
| jev:task | 0.217 | 0.214 | 0.040 | 0.000 |
| jev:task-top | 0.190 | 0.214 | 0.034 | 0.000 |
| jev:capability | 0.206 | 0.214 | 0.033 | 0.000 |
| jev:capability-top | 0.222 | 0.250 | 0.038 | 0.000 |
| jev:task+intent | 0.203 | 0.179 | 0.040 | 0.000 |
| openai:ontology | 0.226 | 0.250 | 0.053 | 0.000 |
| openai:task | 0.217 | 0.214 | 0.043 | 0.000 |
| openai:task-top | 0.193 | 0.214 | 0.035 | 0.000 |
| openai:capability | 0.222 | 0.250 | 0.048 | 0.000 |
| openai:capability-top | 0.222 | 0.250 | 0.045 | 0.000 |
| openai:task+intent | 0.203 | 0.179 | 0.043 | 0.000 |
| label:task | 0.189 | 0.214 | 0.046 | 0.000 |
| label:capability | 0.207 | 0.250 | 0.045 | 0.000 |
| fixed:why | 0.120 | 0.179 | 0.012 | 0.000 |
| fixed:when | 0.175 | 0.179 | 0.046 | 0.000 |
| fixed:what | 0.175 | 0.179 | 0.046 | 0.000 |
| fixed:related | 0.175 | 0.179 | 0.046 | 0.000 |
| fixed:general | 0.175 | 0.179 | 0.046 | 0.000 |
| fixed:who_is | 0.175 | 0.179 | 0.046 | 0.000 |
| fixed:how_does | 0.239 | 0.214 | 0.061 | 0.000 |

### held_out, records_first, by how many ontologies the answer needs

| Arm | nDCG@5 single (80) | Required in top 5 single | nDCG@5 cross (82) | Required in top 5 cross |
|---|---|---|---|---|
| baseline | 0.060 | 0.104 | 0.018 | 0.000 |
| jev:ontology | 0.073 | 0.117 | 0.015 | 0.000 |
| jev:task | 0.071 | 0.117 | 0.015 | 0.000 |
| jev:task-top | 0.068 | 0.117 | 0.020 | 0.000 |
| jev:capability | 0.068 | 0.117 | 0.018 | 0.000 |
| jev:capability-top | 0.071 | 0.117 | 0.025 | 0.000 |
| jev:task+intent | 0.066 | 0.104 | 0.015 | 0.000 |
| openai:ontology | 0.073 | 0.117 | 0.015 | 0.000 |
| openai:task | 0.071 | 0.117 | 0.012 | 0.000 |
| openai:task-top | 0.068 | 0.117 | 0.019 | 0.000 |
| openai:capability | 0.068 | 0.117 | 0.018 | 0.000 |
| openai:capability-top | 0.068 | 0.117 | 0.022 | 0.000 |
| openai:task+intent | 0.066 | 0.104 | 0.012 | 0.000 |
| label:task | 0.060 | 0.104 | 0.018 | 0.000 |
| label:capability | 0.067 | 0.117 | 0.018 | 0.000 |
| fixed:why | 0.041 | 0.092 | 0.012 | 0.000 |
| fixed:when | 0.055 | 0.092 | 0.018 | 0.000 |
| fixed:what | 0.055 | 0.092 | 0.018 | 0.000 |
| fixed:related | 0.055 | 0.092 | 0.018 | 0.000 |
| fixed:general | 0.055 | 0.092 | 0.018 | 0.000 |
| fixed:who_is | 0.055 | 0.092 | 0.018 | 0.000 |
| fixed:how_does | 0.083 | 0.145 | 0.023 | 0.000 |

