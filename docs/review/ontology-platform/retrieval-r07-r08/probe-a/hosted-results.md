# Hosted retrieval measurement

Tested 434d050137533cb5454ce88cb62775fceb681333 on lease 98. All 34 events were accepted. All eight records had exactly their expected event history. Cleanup was verified. No citations from the alternate fixture appeared. Sequential lease reuse leaves distinct-tenant isolation open.

The table pools both packs. Each cell covers six requests. Timing uses the four ordinary requests in each group. The other two enabled profiling for any SQL statement. All observed operations in this fixture used the Spanner read API. P95 is the maximum at this sample size. A database call means one observed SDK SQL invocation or direct read.

|Question|Events per record|Correct seed|Expected event in neighbours|Expected event cited|Truncated|HTTP 504|DB calls (range)|Latency p50 / p95 / max ms|
|---|---:|---:|---:|---:|---:|---:|---:|---|
|latest|2|6|6|6|0|0|24–24|2841 / 2911 / 2911|
|latest|3|6|6|6|0|0|24–24|2863 / 2917 / 2917|
|latest|4|6|6|6|0|0|24–24|2869 / 2938 / 2938|
|latest|8|6|0|0|0|0|24–24|2842 / 2942 / 2942|
|history|2|6|6|0|0|0|24–24|2823 / 2838 / 2838|
|history|3|6|6|0|0|0|24–24|2912 / 3425 / 3425|
|history|4|6|6|0|0|0|24–24|2856 / 2948 / 2948|
|history|8|6|6|0|0|0|24–24|2845 / 2905 / 2905|
|text|2|—|—|—|0|2|46–50|5288 / 5321 / 5321|
|text|3|—|—|—|0|5|44–50|5355 / 5415 / 5415|
|text|4|—|—|—|0|3|46–50|5256 / 5428 / 5428|
|text|8|—|—|—|0|6|44–50|5350 / 5856 / 5856|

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
|R01Order:procure-east/networking\|PO-8108 text|neighbors|0|32|101|
|R01Order:procure-east/networking\|PO-8108 text|search_node_labels|0|10|13|

SQL profile fields actually returned: none observable via this SDK hook.

The compressed trace retains the SQL text, per-call profile fields, plan operators where supplied, traversal results, expected event IDs and returned citations. SDK result rows and the local serialized payload estimate do not measure server rows scanned.
