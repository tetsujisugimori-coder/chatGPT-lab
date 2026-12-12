"""Synthetic deterministic / single-field contract inspection, not AI behavior."""
import json
BASE={"role":"synthetic trial operator","goal":"return index","format":"ID only",
      "scope":"three synthetic input examples only","review":"provide separate reviewer mark","prohibit":"no external calls"}
def inspect(fields):
    # Model understands only this controlled fixture keys, not natural language.
    return {"operator_labeled":"role" in fields,"output_contract_supplied":"format" in fields,
            "independent_review_requested":"review" in fields,"scope_bound":"scope" in fields,
            "external_disabled_in_instructions":"prohibit" in fields}
base=inspect(BASE); rows=[]
for key in ('role','format','review','scope','prohibit'):
    cand=inspect({k:v for k,v in BASE.items() if k!=key})
    lost=[k for k in base if base[k] and not cand[k]]
    assert len(lost)==1
    rows.append(dict(removed=key,missing_contract=lost[0],execution="SYNTHETIC_FIELD_PRESENCE_ONLY"))
print(json.dumps(rows,indent=2))
