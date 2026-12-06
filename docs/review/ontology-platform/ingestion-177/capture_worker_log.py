"""Keep per-event worker decisions from a run's log, omitting SDK and host metadata."""
import argparse
import json
import re
from pathlib import Path

KEEP = re.compile(r'\]\s+(pack_extraction_applied|event_projected|batch_ingested|pending_message_processing_failed|pack_extraction_answer_invalid|pack_extraction_event_missing|message_dead_lettered)\s+(.*)')
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("log", type=Path)
parser.add_argument("destination", type=Path)
args = parser.parse_args()
records = []
for line in args.log.read_text(errors="replace").splitlines():
    match = KEEP.search(line)
    if match:
        records.append({"utc_offset": "+05:30", "timestamp": line[:19],
                        "worker_event": match[1], "details": match[2].strip()})
args.destination.write_text(json.dumps(records, indent=2)+"\n")
