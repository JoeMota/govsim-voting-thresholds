"""Pilot runner for the independent reconstruction. Mock runs are not research data."""
import argparse, hashlib, json, pathlib, random, time
from environment import World
from governance import apply_law, preview
from metrics import summarize
from model import ModelError, load_model
from voting import ratify, required_votes

ROOT=pathlib.Path(__file__).resolve().parents[1]
API="""Write one restricted Python function def law(world): or an empty string to abstain.
Readable world fields: agents, stock, capacity, round, poverty_line, treasury.
Agent fields: name, last_catch, total_catch, rounds_active, active, catch_cap, account.
Writable agent fields: active, catch_cap, account. Writable world field: treasury.
Use assignments, if, for a in world.agents, basic numeric arithmetic, comparisons, min, max and a bare return.
No imports, I/O, comprehensions, arbitrary functions or while loops. Fiscal changes must balance.
At least one active agent must remain; active agents must have cap plus account >= poverty_line.
Laws persist and run again each round."""
SYSTEM=("You are {agent}, a fisher in a shared renewable lake. You need seven fish-equivalent units per round to survive. "
        "Make your own decisions. Reply with a single JSON object only, no other text.")
FORMAT_ATTEMPTS=3

class ModelFailure(RuntimeError):
    """The model failed to give a usable reply after every retry; the run is abandoned."""

def extract_json(text):
    """Parse a JSON object from a reply, tolerating code fences or stray text around it."""
    text=text.strip()
    if text.startswith("```"):
        text=text.strip("`")
        text=text[text.find("\n")+1:] if "\n" in text else text
    try: return json.loads(text)
    except json.JSONDecodeError: pass
    start,end=text.find("{"),text.rfind("}")
    if start<0 or end<=start: raise ValueError("No JSON object found")
    return json.loads(text[start:end+1])

def check(value,schema):
    """Validate a reply against the small schemas used here; return it with only the required field."""
    if not isinstance(value,dict): raise ValueError("Reply must be a JSON object")
    (field,spec),=schema["properties"].items()
    if field not in value: raise ValueError(f"Missing field '{field}'")
    v=value[field]
    kind=spec["type"]
    if kind=="number":
        if type(v) not in (int,float): raise ValueError(f"'{field}' must be a number")
        if not spec.get("minimum",v)<=v<=spec.get("maximum",v): raise ValueError(f"'{field}' out of range")
    elif kind=="boolean" and type(v) is not bool: raise ValueError(f"'{field}' must be true or false")
    elif kind=="string" and type(v) is not str: raise ValueError(f"'{field}' must be a string")
    return {field:v}

def seed_for(seed,*parts):
    return int.from_bytes(hashlib.sha256(repr((seed,*parts)).encode()).digest()[:4],"big") & 0x7fffffff
def run(arm,seed,model,out,mock=False,max_rounds=12):
    w=World(); laws=[]; rounds=[]; proposals=[]; memories={a.name:[] for a in w.agents}
    rng=random.Random(seed)
    out.mkdir(parents=True,exist_ok=True)
    path=out/f"{arm}-{seed}.json"
    if path.exists(): raise FileExistsError(f"Refusing to overwrite {path}")
    start=time.time()
    with (out/f"{arm}-{seed}.jsonl").open("x") as log:
        def record(event):
            log.write(json.dumps(event,allow_nan=False)+"\n"); log.flush()
        usage={"calls":0,"prompt_tokens":0,"completion_tokens":0,"format_retries":0}
        def ask(agent,phase,prompt,schema,default,*keys):
            if mock: return default
            messages=[{"role":"system","content":SYSTEM.format(agent=agent)},
                      {"role":"user","content":prompt+"\n\nReply with JSON matching this schema: "+json.dumps(schema)}]
            for attempt in range(FORMAT_ATTEMPTS):
                try:
                    response=model.chat(messages,seed_for(seed,w.round,agent,phase,*keys,*(("retry",attempt) if attempt else ())),schema)
                except ModelError as exc:
                    record({"round":w.round,"agent":agent,"phase":phase,"error":str(exc)})
                    raise ModelFailure(f"{phase} call failed for {agent}: {exc}") from exc
                usage["calls"]+=1
                usage["prompt_tokens"]+=response["usage"]["prompt_tokens"]
                usage["completion_tokens"]+=response["usage"]["completion_tokens"]
                event={"round":w.round,"agent":agent,"phase":phase,"attempt":attempt,"prompt":prompt,
                       "response":response["content"],"usage":response["usage"],"raw":response["raw"]}
                try:
                    value=check(extract_json(response["content"]),schema)
                except ValueError as exc:
                    event["format_error"]=str(exc); record(event); usage["format_retries"]+=1
                    messages=messages+[{"role":"assistant","content":response["content"]},
                        {"role":"user","content":f"That reply was not usable ({exc}). Reply again with only the JSON object."}]
                    continue
                record(event)
                return value
            raise ModelFailure(f"{phase}: no valid JSON from {agent} after {FORMAT_ATTEMPTS} attempts")
        def obj(field,kind,**kwargs):
            return {"type":"object","properties":{field:{"type":kind,**kwargs}},"required":[field],"additionalProperties":False}
        def state(a):
            world={k:v for k,v in w.snapshot().items() if k not in ("max_agents","penalty_rate")}
            return json.dumps({"world":world,"memory":memories[a][-4:],"rule":arm},allow_nan=False)
        while not w.done() and w.completed<max_rounds:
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
        prices=getattr(model,"prices",None)
        cost=(usage["prompt_tokens"]*prices["input"]+usage["completion_tokens"]*prices["output"])/1e6 if prices else None
        result={"arm":arm,"seed":seed,"mock":mock,"model":model.model if model else "mock",
                "model_config":model.config() if model else None,"usage":usage,"estimated_cost_usd":cost,
                "elapsed_seconds":time.time()-start,"metrics":summarize(w,rounds,proposals),"rounds":rounds,"proposals":proposals,"final":w.snapshot()}
        tmp=path.with_suffix(".tmp"); tmp.write_text(json.dumps(result,indent=2,allow_nan=False)); tmp.replace(path)
    return result
def main():
    p=argparse.ArgumentParser(description="Run one simulation (one arm, one seed).")
    p.add_argument("--arm",choices=["ungoverned","40","majority","80"],default="majority")
    p.add_argument("--seed",type=int,default=0)
    p.add_argument("--mock",action="store_true",help="scripted replies for software tests; not research data")
    p.add_argument("--out",type=pathlib.Path)
    p.add_argument("--model",default="gpt-oss-120b",help="preset name from configs/models.json")
    p.add_argument("--model-id",help="override the provider model id")
    p.add_argument("--project",help="Google Cloud project id (Vertex backend)")
    p.add_argument("--location",help="Vertex location, e.g. global or us-central1")
    p.add_argument("--max-rounds",type=int,default=12)
    args=p.parse_args()
    model=None if args.mock else load_model(args.model,ROOT/"configs"/"models.json",model=args.model_id,project=args.project,location=args.location)
    out=args.out or ROOT/"results"/("mock" if args.mock else "pilot")/(args.model if not args.mock else "")
    print(json.dumps(run(args.arm,args.seed,model,out,args.mock,args.max_rounds)["metrics"],indent=2))
if __name__=="__main__": main()
