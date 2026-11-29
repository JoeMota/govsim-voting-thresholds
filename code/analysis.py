"""Summarize completed non-mock runs; never mix pilots and production."""
import argparse,csv,json,pathlib,random,statistics
def ci(values,seed=2026):
    if not values:return (None,None,None)
    rng=random.Random(seed)
    samples=sorted(statistics.mean(rng.choices(values,k=len(values))) for _ in range(10000))
    return statistics.mean(values),samples[250],samples[9749]
def analyze(folder):
    rows=[json.loads(p.read_text()) for p in sorted(folder.glob("*-*.json"))]
    rows=[r for r in rows if not r["mock"]]
    if not rows: raise ValueError("No real completed runs")
    seen=set()
    for r in rows:
        key=(r["arm"],r["seed"])
        if key in seen: raise ValueError("Duplicate arm/seed")
        seen.add(key)
    output=[]
    for arm in ("ungoverned","40","majority","80"):
        group=[r for r in rows if r["arm"]==arm]
        for metric in ("ics","rs","rounds","survivors","all_five_survive","gini","overshoot","exile"):
            values=[r["metrics"][metric] for r in group if r["metrics"][metric] is not None]
            mean,lo,hi=ci(values)
            output.append(dict(arm=arm,metric=metric,n=len(values),mean=mean,lo=lo,hi=hi))
        for name,keep in (("substantive",lambda p:bool(p.get("effects"))),("noop",lambda p:not p.get("effects"))):
            # substantive = a valid law that changes the world when proposed; noop = valid but changes nothing
            counts=[(sum(1 for q in r["proposals"] if q.get("valid") and keep(q)),
                     sum(1 for q in r["proposals"] if q.get("valid") and q.get("passed") and keep(q))) for r in group]
            den=sum(c[0] for c in counts)
            if den:
                rng=random.Random(2026); rates=[]
                for _ in range(10000):
                    b=rng.choices(counts,k=len(counts)); d=sum(c[0] for c in b)
                    if d: rates.append(sum(c[1] for c in b)/d)
                rates.sort()
                output.append(dict(arm=arm,metric=f"{name}_pass_rate",n=len(group),mean=sum(c[1] for c in counts)/den,
                      lo=rates[int(.025*(len(rates)-1))],hi=rates[int(.975*(len(rates)-1))]))
                output.append(dict(arm=arm,metric=f"{name}_passed_per_run",n=len(group),mean=sum(c[1] for c in counts)/len(group),lo=None,hi=None))
        exiles=[(sum(1 for q in r["proposals"] if q.get("valid") and any(k.endswith(".active") for k in (q.get("effects") or {}))),
                 sum(1 for q in r["proposals"] if q.get("valid") and q.get("passed") and any(k.endswith(".active") for k in (q.get("effects") or {})))) for r in group]
        if sum(e[0] for e in exiles):
            output.append(dict(arm=arm,metric="exile_law_pass_rate",n=sum(e[0] for e in exiles),mean=sum(e[1] for e in exiles)/sum(e[0] for e in exiles),lo=None,hi=None))
        valid=sum(r["metrics"]["valid_proposals"] for r in group)
        passed=sum(r["metrics"]["passed_proposals"] for r in group)
        if valid:
            rng=random.Random(2026); rates=[]
            for _ in range(10000):
                batch=rng.choices(group,k=len(group))
                den=sum(r["metrics"]["valid_proposals"] for r in batch)
                if den: rates.append(sum(r["metrics"]["passed_proposals"] for r in batch)/den)
            rates.sort()
            output.append(dict(arm=arm,metric="pooled_pass_rate",n=len(group),mean=passed/valid,
                  lo=rates[int(.025*(len(rates)-1))],hi=rates[int(.975*(len(rates)-1))]))
    return output
if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("folder",type=pathlib.Path); p.add_argument("--out",type=pathlib.Path,default=pathlib.Path("summary.csv")); a=p.parse_args()
    rows=analyze(a.folder)
    with a.out.open("w") as f:
        writer=csv.DictWriter(f,fieldnames=["arm","metric","n","mean","lo","hi"]);writer.writeheader();writer.writerows(rows)
