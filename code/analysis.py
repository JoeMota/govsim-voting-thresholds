"""Summarize completed non-mock runs; never mix pilots and production."""
import argparse,csv,json,pathlib,random,statistics
def ci(values,seed=2026):
    if not values:return (None,None,None)
    rng=random.Random(seed)
    samples=sorted(statistics.mean(rng.choices(values,k=len(values))) for _ in range(10000))
    return statistics.mean(values),samples[250],samples[9749]
def analyze(folder):
    rows=[json.loads(p.read_text()) for p in sorted(folder.glob("*.json"))]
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
