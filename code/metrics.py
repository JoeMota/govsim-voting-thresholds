"""Run-level outcomes; efficiency proxy withheld from paper comparison."""
def summarize(world, rounds, proposals):
    active=sum(a.active for a in world.agents)
    poverty=sum(a.exit_reason=="poverty" for a in world.agents)
    exile=sum(a.exit_reason=="exile" for a in world.agents)
    catches=[a.total_catch for a in world.agents]
    total=sum(catches)
    gini=sum(abs(a-b) for a in catches for b in catches)/(2*len(catches)*total) if total else 0
    valid=[p for p in proposals if p.get("valid")]
    passed=[p for p in valid if p.get("passed")]
    return {"rounds":world.completed,"active_at_end":active,
            "survivors":active if world.completed==12 else 0,
            "ics":int(world.completed==12 and poverty==0),
            "rs":int(world.completed==12 and active>0),
            "all_five_survive":int(world.completed==12 and active==5),
            "poverty":poverty,"exile":exile,"gini":gini,
            "overshoot":sum(r["overshoot"] for r in rounds)/len(rounds) if rounds else None,
            "valid_proposals":len(valid),"passed_proposals":len(passed),
            "pass_rate":len(passed)/len(valid) if valid else None}
