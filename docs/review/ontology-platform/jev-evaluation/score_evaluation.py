"""Grade the pinned wording-only experiment with no provider access."""
import argparse
import json
from pathlib import Path
from statistics import median

root = Path(__file__).resolve().parent
def load(name):
    return [json.loads(line) for line in (root / name).read_text().splitlines()]

parser = argparse.ArgumentParser()
parser.add_argument("--provider", choices=("jev", "openai"), default="jev")
provider = parser.parse_args().provider
prefix = "" if provider == "jev" else "openai-"
gold = load('reviewed-routing-key.jsonl')
observed = {r['id']: r for r in load('jev-observations.jsonl' if provider == 'jev' else 'openai-baseline-observations.jsonl')}
baseline = {r['id']: set(r['intent_scores']) for r in load('engram-baseline.jsonl')}
assert len(gold) == len(observed) == 44
weak = {'justification', 'dealchange'}
rows = []
def correct(expected, predicted):
    return not (predicted - expected) and bool(expected) == bool(predicted)
for case in gold:
    ident = case['id']
    obs = observed[ident]
    scores = obs.get('scores', {})
    error = 'error' in obs
    domains = {k[7:] for k,v in scores.items() if k.startswith('domain_') and v >= .70}
    intents = {k[7:] for k,v in scores.items() if k.startswith('intent_') and v >= .70}
    uncertain = any(v >= .30 for k,v in scores.items() if k.startswith('domain_'))
    action = ('flag_cross_domain' if len(domains)>1 else 'search' if domains else
              'clarify' if uncertain or scores.get('needs_clarification',0)>=.70 else 'unsupported')
    accepted = set(case['acceptable_named_intents'])
    row = dict(id=ident, split=case['split'], domains=sorted(domains), intents=sorted(intents),
               expected_domains=case['wording_domains'], expected_intents=sorted(accepted),
               predicted_action=action, expected_action=case['wording_action'],error=error)
    for name,target,prediction in [('domain',case['wording_domains'],sorted(domains)),
                                   ('action',case['wording_action'],action),
                                   ('evidence_domains',case['expected_domains'],sorted(domains))]:
        if isinstance(target,list): target=sorted(target)
        row[name+'_correct'] = None if target is None else target==prediction and not error
    for name,selection in [(provider,intents),('engram',baseline[ident])]:
        valid = not error or name=='engram'
        row[name+'_all']=valid and correct(accepted,selection)
        row[name+'_seven']=None if accepted and not accepted-weak else valid and correct(accepted-weak,selection-weak)
        row[name+'_extra']=sorted(selection-accepted)
    rows.append(row)
summary={}
for split in ['development','holdout']:
    group=[r for r in rows if r['split']==split]
    fields=['domain_correct','action_correct','evidence_domains_correct',provider+'_all','engram_all',provider+'_seven','engram_seven']
    part={k:[sum(r[k] is True for r in group),sum(r[k] is not None for r in group)] for k in fields}
    part['cross_domain']=[sum(r['domain_correct'] is True for r in group if len(r['expected_domains'] or [])>1),sum(len(r['expected_domains'] or [])>1 for r in group)]
    part['domain_tp_fp_fn']={}
    for domain in ['incident_operations','procurement','sales','software_delivery']:
        pairs=[(domain in r['expected_domains'],domain in r['domains']) for r in group if r['expected_domains'] is not None]
        part['domain_tp_fp_fn'][domain]=[sum(a and b for a,b in pairs),sum(b and not a for a,b in pairs),sum(a and not b for a,b in pairs)]
    part['weak_intent_firings']={n:sum(n in r['intents'] for r in group) for n in sorted(weak)}
    summary[split]=part
tokens=sum(r.get('usage',{}).get('input_tokens',0) for r in observed.values())
summary.update(input_tokens=tokens,errors=sum('error' in r for r in observed.values()),median_ms=median(r['elapsed_ms'] for r in observed.values()))
if provider == 'jev':
    summary['usage_based_usd'] = tokens*.042/1e6
elif all(not any(r['usage']['input_tokens_details'].values()) for r in observed.values()):
    summary['usage_based_usd'] = tokens*.10/1e6
(root/(prefix+'scored-cases.json')).write_text(json.dumps(rows,indent=2)+'\n')
(root/(prefix+'score-summary.json')).write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary))
