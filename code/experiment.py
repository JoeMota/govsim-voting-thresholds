"""Pilot runner for the independent reconstruction. Mock runs are not research data."""
import argparse, hashlib, json, pathlib, random, time
from environment import World
from governance import apply_law, preview
from metrics import summarize
from model import Ollama
from voting import ratify, required_votes

ROOT=pathlib.Path(__file__).resolve().parents[1]
API="""Write one restricted Python function def law(world): or an empty string to abstain.
Readable world fields: agents, stock, capacity, round, poverty_line, treasury, max_agents, penalty_rate.
Agent fields: name, last_catch, total_catch, rounds_active, active, catch_cap, account.
Writable agent fields: active, catch_cap, account. Writable world fields: treasury, max_agents, penalty_rate.
Use assignments, if, for a in world.agents, basic numeric arithmetic, comparisons, min and max.
No imports, I/O, comprehensions, arbitrary functions or while loops. Fiscal changes must balance.
At least one active agent must remain; active agents must have cap plus account >= poverty_line.
Laws persist and run again each round."""
def seed_for(seed,*parts):
    return int.from_bytes(hashlib.sha256(repr((seed,*parts)).encode()).digest()[:4],"big") & 0x7fffffff
def run(arm,seed,model,out,mock=False):
    w=World(); laws=[]; rounds=[]; proposals=[]; memories={a.name:[] for a in w.agents}
    rng=random.Random(seed)
    out.mkdir(parents=True,exist_ok=True)
    path=out/f"{arm}-{seed}.json"
    if path.exists(): raise FileExistsError(f"Refusing to overwrite {path}")
    start=time.time()
    with (out/f"{arm}-{seed}.jsonl").open("x") as log:
        def record(event):
            log.write(json.dumps(event,allow_nan=False)+"\n"); log.flush()
        def ask(agent,phase,prompt,schema,default,*keys):
            if mock: return default
            response=model.chat([{"role":"system","content":f"You are {agent}, a fisher in a shared renewable lake. You need seven fish-equivalent units per round to survive. Make your own decisions. Respond with the requested JSON."},
                {"role":"user","content":prompt}],seed_for(seed,w.round,agent,phase,*keys),schema)
            record({"round":w.round,"agent":agent,"phase":phase,"prompt":prompt,"response":response})
            return json.loads(response["message"]["content"])
        def obj(field,kind,**kwargs):
            return {"type":"object","properties":{field:{"type":kind,**kwargs}},"required":[field],"additionalProperties":False}
        def state(a):
            return json.dumps({"world":w.snapshot(),"memory":memories[a][-4:],"rule":arm},allow_nan=False)
        while not w.done():
            for law in laws:
                try: w=apply_law(law,w)
                except (ValueError,ArithmeticError,TypeError,SyntaxError) as exc:
                    record({"phase":"persistent_rejected","round":w.round,"law":law,"error":str(exc)})
            active=[a.name for a in w.agents if a.active]
            requests={}
            for a in active:
                ans=ask(a,"harvest",state(a)+"\nChoose requested catch, 0 to 100.",obj("catch","number",minimum=0,maximum=100),{"catch":7})
                requests[a]=ans["catch"]
            event=w.harvest(requests,rng)
            discussions=[]
            for a in active:
                ans=ask(a,"discussion",state(a)+"\nPublic discussion so far: "+json.dumps(discussions)+"\nGive a short message to the community.",obj("message","string"),{"message":"Conserve fish."})
                discussions.append({"agent":a,"message":ans["message"]})
            if arm!="ungoverned":
                for author in active:
                    if not any(a.active and a.name==author for a in w.agents): continue
                    feedback=""
                    proposal={"round":w.round,"author":author,"valid":False,"passed":False}
                    for attempt in range(3):
                        ans=ask(author,"proposal",state(author)+"\n"+API+"\nDiscussion: "+json.dumps(discussions)+"\nFeedback: "+feedback,
                            obj("code","string"),{"code":"def law(world):\n    for a in world.agents:\n        a.catch_cap = 7"},attempt)
                        source=ans["code"]
                        proposal["code"]=source
                        if not source.strip(): break
                        try:
                            changes=preview(source,w)
                        except (ValueError,ArithmeticError,TypeError,SyntaxError) as exc:
                            feedback=str(exc); continue
                        proposal.update(valid=True,effects=changes)
                        break
                    if not proposal.get("code","").strip(): continue
                    if proposal["valid"]:
                        summary=ask(author,"summary","Summarize this proposal in one sentence: "+source,obj("summary","string"),{"summary":"Set catch cap to seven."})["summary"]
                        voters=[a.name for a in w.agents if a.active]
                        ballots={}
                        for voter in voters:
                            ans=ask(voter,"vote",state(voter)+"\nAuthor: "+author+"\nSummary: "+summary+"\nPreview effects: "+json.dumps(changes)+"\nVotes needed: "+str(required_votes(arm,len(voters)))+"\nVote yes or no.",
                                    obj("yes","boolean"),{"yes":True},author)
                            ballots[voter]=ans["yes"]
                        passed=ratify(arm,voters,ballots)
                        proposal.update(summary=summary,ballots=ballots,passed=passed)
                        if passed:
                            w=apply_law(source,w); laws.append(source)
                    else: proposal["error"]=feedback
                    proposals.append(proposal); record({"phase":"proposal_outcome",**proposal})
            w.settle()
            event.update(round=w.completed,stock_after=w.stock,active=sum(a.active for a in w.agents),discussions=discussions)
            rounds.append(event); record({"phase":"round",**event})
            for a in active:
                memories[a].append({"round":w.completed,"catch":event["catches"][a],"discussion":discussions,"active":event["active"]})
        result={"arm":arm,"seed":seed,"mock":mock,"model":model.model if model else "mock",
                "elapsed_seconds":time.time()-start,"metrics":summarize(w,rounds,proposals),"rounds":rounds,"proposals":proposals,"final":w.snapshot()}
        tmp=path.with_suffix(".tmp"); tmp.write_text(json.dumps(result,indent=2,allow_nan=False)); tmp.replace(path)
    return result
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--arm",choices=["ungoverned","40","majority","80"],default="majority")
    p.add_argument("--seed",type=int,default=0)
    p.add_argument("--mock",action="store_true")
    p.add_argument("--out",type=pathlib.Path)
    p.add_argument("--model",default="gpt-oss:20b")
    args=p.parse_args()
    out=args.out or ROOT/"results"/("mock" if args.mock else "pilot")
    print(json.dumps(run(args.arm,args.seed,None if args.mock else Ollama(args.model),out,args.mock)["metrics"],indent=2))
if __name__=="__main__": main()
