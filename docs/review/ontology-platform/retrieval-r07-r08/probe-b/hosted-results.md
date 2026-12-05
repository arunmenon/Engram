# Hosted retrieval measurement

Tested 434d050137533cb5454ce88cb62775fceb681333 on lease 99. All 34 events were accepted. All eight records had exactly their expected event history. Cleanup was verified. No citations from the alternate fixture appeared. Sequential lease reuse leaves distinct-tenant isolation open.

The table pools both packs. Each cell covers six requests. Timing uses the four ordinary requests in each group. The other two enabled profiling for any SQL statement. All observed operations in this fixture used the Spanner read API. P95 is the maximum at this sample size. A database call means one observed SDK SQL invocation or direct read.

|Question|Events per record|Correct seed|Expected event in neighbours|Expected event cited|Truncated|HTTP 504|DB calls (range)|Latency p50 / p95 / max ms|
|---|---:|---:|---:|---:|---:|---:|---:|---|
|latest|2|6|6|6|0|0|24–24|1918 / 2029 / 2029|
|latest|3|6|6|6|0|0|24–24|1906 / 1973 / 1973|
|latest|4|6|6|6|0|0|24–24|2020 / 2073 / 2073|
|latest|8|6|0|0|0|0|24–24|1932 / 1998 / 1998|
|history|2|6|6|0|0|0|24–24|1896 / 1988 / 1988|
|history|3|6|6|0|0|0|24–24|2031 / 2039 / 2039|
|history|4|6|6|0|0|0|24–24|2059 / 2136 / 2136|
|history|8|6|6|0|0|0|24–24|2023 / 2076 / 2076|
|text|2|—|—|—|0|0|46–50|3623 / 3651 / 3651|
|text|3|—|—|—|0|0|46–50|3849 / 3939 / 3939|
|text|4|—|—|—|0|0|46–50|3773 / 3900 / 3900|
|text|8|—|—|—|0|0|46–50|3825 / 4125 / 4125|

The text prompt deliberately describes several records. The oracle for the single-record lookup does not grade those text results.

## Database work

|Example|Method|SQL calls|Direct key reads|Rows returned by SDK|
|---|---|---:|---:|---:|
|R01Incident:incops-east/network-core\|INC-8108 latest|find_nodes|0|2|5|
|R01Incident:incops-east/network-core\|INC-8108 latest|get_nodes|0|2|2|
|R01Incident:incops-east/network-core\|INC-8108 latest|neighbors|0|10|24|
|R01Incident:incops-east/network-core\|INC-8108 latest|search_node_labels|0|10|13|
|R01Incident:incops-east/network-core\|INC-8108 text|get_nodes|0|2|2|
|R01Incident:incops-east/network-core\|INC-8108 text|neighbors|0|34|105|
|R01Incident:incops-east/network-core\|INC-8108 text|search_node_labels|0|10|13|
|R01Order:procure-east/networking\|PO-8108 latest|find_nodes|0|2|5|
|R01Order:procure-east/networking\|PO-8108 latest|get_nodes|0|2|2|
|R01Order:procure-east/networking\|PO-8108 latest|neighbors|0|10|24|
|R01Order:procure-east/networking\|PO-8108 latest|search_node_labels|0|10|13|
|R01Order:procure-east/networking\|PO-8108 text|get_nodes|0|2|2|
|R01Order:procure-east/networking\|PO-8108 text|neighbors|0|34|105|
|R01Order:procure-east/networking\|PO-8108 text|search_node_labels|0|10|13|

SQL profile fields actually returned: none observable via this SDK hook.

The compressed trace retains the SQL text, per-call profile fields, plan operators where supplied, traversal results, expected event IDs and returned citations. SDK result rows and the local serialized payload estimate do not measure server rows scanned.
