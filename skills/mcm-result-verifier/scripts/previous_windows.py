"""Compare already-scored target windows with a proposed MCM evaluation.

A SHA-256 identifies original input bytes, not a series or a measurement
clock. The caller must harmonize source families, units, target definitions
and clocks before applying this audit. No outcome values or predictions are
read. Half-open integer intervals represent the actual target slots.
"""

import argparse
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
import csv
import json
from numbers import Integral
from pathlib import Path
import re
import sys


FIELDS = ("source", "sha256", "unit", "target", "clock", "start", "end")
CLOCK = frozenset({"start", "end"})


def _entry(x):
    if not isinstance(x, dict) or x.keys() != set(FIELDS):
        raise ValueError("Use exactly the documented window columns")
    for name in FIELDS[:-2]:
        s = x[name]
        if not isinstance(s, str) or not s.strip() or s != s.strip() or any(ord(t)<32 for t in s):
            raise ValueError("Use nonempty canonical identifiers without surrounding whitespace")
    if re.fullmatch("[a-fA-F0-9]{64}", x["sha256"]) is None:
        raise ValueError("Provide the SHA-256 of the raw source or a fixed source manifest")
    a,b = x["start"],x["end"]
    if any(isinstance(t,bool) or not isinstance(t,Integral) or abs(t)>=2**53 for t in (a,b)):
        raise ValueError("Use exact integer tick boundaries on the declared common clock")
    if not 0 < b-a < 2**53:
        raise ValueError("A window must contain at least one tick and have exact length")
    return {**x, "sha256":x["sha256"].lower(), "start":int(a), "end":int(b)}


def _input(seq, digests, clocks):
    seen=set()
    for item in seq:
        x=_entry(item)
        family=x["source"]
        if digests.setdefault(x["sha256"],family)!=family:
            raise ValueError("One input digest has more than one source name. Resolve the aliases first")
        identity=family,x["unit"],x["target"]
        if clocks.setdefault(identity,x["clock"])!=x["clock"]:
            raise ValueError("Reconcile time zones, resolution and epoch before comparing windows")
        key=identity,x["sha256"],x["start"],x["end"]
        if key in seen:
            raise ValueError("Duplicate target window in one input. Collapse repeated model runs")
        seen.add(key)
        yield identity,x


def _index(windows):
    # Collapse overlapping historical targets first. Repeated predictions on
    # the same slot should never inflate the number of shared target hours.
    merged=[]
    for a,b in sorted(windows):
        if merged and a<=merged[-1][1]:
            merged[-1]=(merged[-1][0],max(merged[-1][1],b))
        else:
            merged.append((a,b))
    starts,ends,totals=[],[],[0]
    for a,b in merged:
        starts.append(a)
        ends.append(b)
        totals.append(totals[-1]+b-a)
    return starts,ends,totals


def _shared(index,a,b):
    starts,ends,totals=index
    i=bisect_right(ends,a)
    j=bisect_left(starts,b)
    if i>=j:return 0
    return totals[j]-totals[i]-max(0,a-starts[i])-max(0,ends[j-1]-b)


def compare_windows(previous, proposed, *, history_complete=False):
    """Compare a recorded history with a proposed set of scored windows.

    An unseen hash alone or a shifted forecast origin cannot establish
    novelty. Source-level, series-level and target-level reuse are separate.
    'Uncovered' is relative to the supplied ledger. Even a declared complete
    history cannot certify independence, training isolation, or lack of
    pretraining exposure. The order of proposed rows is preserved.
    """
    if type(history_complete) is not bool:
        raise ValueError("Declare history completeness explicitly as a Boolean")
    sources=set()
    past_digests=set()
    digests={}
    clocks={}
    spans=defaultdict(set)
    previous_n=0
    for key,x in _input(previous,digests,clocks):
        previous_n+=1
        spans[key].add((x["start"],x["end"]))
        sources.add(x["source"])
        past_digests.add(x["sha256"])
    index={k:_index(v) for k,v in spans.items()}
    result=[]
    counts=Counter()
    for key,x in _input(proposed,digests,clocks):
        a,b=x["start"],x["end"]
        length=b-a
        used=x["source"] in sources
        same=x["sha256"] in past_digests
        ticks=_shared(index[key],a,b) if key in index else 0
        if key not in index:
            label="OTHER_SERIES" if used else "UNLISTED_SOURCE"
        elif (a,b) in spans[key]:
            label="EXACT"
        elif ticks==length:
            label="FULLY_COVERED"
        elif ticks:
            label="PARTIAL"
        else:
            label="OTHER_DATES"
        counts[label]+=1
        result.append(dict(x,status=label,source_seen=used,bytes_seen=same,series_seen=key in index,
                           shared_ticks=ticks,uncovered_ticks=length-ticks))
    n=len(result)
    covered=sum(r["shared_ticks"]>0 for r in result)
    return dict(status="NO_WINDOWS" if not n else "LEDGER_COMPARED" if history_complete else "HISTORY_UNVERIFIED",
                prior_windows=previous_n, windows=n, history_complete=history_complete,
                same_source=sum(t["source_seen"]for t in result),
                same_bytes=sum(t["bytes_seen"]for t in result),
                exact=counts["EXACT"], shared=covered, no_shared_target=n-covered,
                shared_fraction=covered/n if n else None, by_status=dict(sorted(counts.items())), rows=result)


def read_csv(path):
    with path.open(encoding="utf-8-sig",newline="") as f:
        src=csv.DictReader(f)
        if src.fieldnames!=list(FIELDS):
            raise ValueError("Use the documented columns in order")
        for record in src:
            for name in CLOCK:
                if not isinstance(record[name],str) or not re.fullmatch(r"-?[0-9]+",record[name]):
                    raise ValueError("Require integer boundaries")
                record[name]=int(record[name])
            yield record


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("previous",type=Path)
    p.add_argument("proposed",type=Path)
    p.add_argument("--history-complete",action="store_true",
                   help="The provided prior ledger covers the declared scope")
    a=p.parse_args()
    try:
        answer=compare_windows(read_csv(a.previous),read_csv(a.proposed),history_complete=a.history_complete)
        print(json.dumps(answer,ensure_ascii=False,indent=2,allow_nan=False))
    except (OSError,ValueError,TypeError,csv.Error) as e:
        print(json.dumps(dict(status="ERROR",error=str(e)),ensure_ascii=False),file=sys.stderr)
        return 2
    return 0


if __name__=="__main__":
    raise SystemExit(main())
