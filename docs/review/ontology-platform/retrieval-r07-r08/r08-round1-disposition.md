# Generic retrieval channel status

Fable accepted 06925fa4. Hosted Spanner returned the same evidence and ordering on all 40 artifact and 28 generic questions as the starting integration revision. The type check for retrieval/engine.py passed. The final stacked candidate acc3f789 incorporates the R07 tenant-policy correction and adds API tests for vector timeout, reason, effective limit and cancellation. The API schema now explains how to detect a total outage when no nodes return. An empty string fails request validation. New exception classes and log dimensions are outside this change. The tests distinguish a fence escaping the channel handler from what a deployed HTTP gateway returns.

The candidate stays in draft while combined verification runs. The four R08 API scenarios are tested independently of naturally occurring baseline traffic.
