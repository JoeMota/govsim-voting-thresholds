"""Restricted Python law interpreter. No exec/eval, imports, or host calls.
Supported language is intentionally narrower than Rehm's sandbox.
"""
import ast
import copy
import math

class InvalidLaw(ValueError):
    pass

class _Return(Exception):
    """A bare `return` ends the law early."""

AGENT_READ = {"name","last_catch","total_catch","rounds_active","active","catch_cap","account"}
WORLD_READ = {"agents","stock","capacity","round","poverty_line","treasury"}
AGENT_WRITE = {"active","catch_cap","account"}
# max_agents and penalty_rate are not exposed: they had no effect in the environment.
WORLD_WRITE = {"treasury"}

def apply_law(source, world):
    if len(source)>6000:
        raise InvalidLaw("Law too long")
    tree=ast.parse(source)
    if len(tree.body)!=1 or not isinstance(tree.body[0],ast.FunctionDef):
        raise InvalidLaw("Expected one function: def law(world):")
    f=tree.body[0]
    if [a.arg for a in f.args.args]!=["world"] or f.decorator_list or f.args.defaults or f.args.vararg or f.args.kwarg or f.args.kwonlyargs or f.args.posonlyargs:
        raise InvalidLaw("Invalid function signature")
    if sum(1 for _ in ast.walk(tree))>500:
        raise InvalidLaw("Law too complex")
    w=copy.deepcopy(world)
    env={"world":w}
    steps=0
    def tick():
        nonlocal steps
        steps+=1
        if steps>2000:
            raise InvalidLaw("Execution limit")
    def attrs(obj,write=False):
        if obj is w:
            return WORLD_WRITE if write else WORLD_READ
        if any(obj is a for a in w.agents):
            return AGENT_WRITE if write else AGENT_READ
        raise InvalidLaw("Invalid object")
    def number(x):
        if type(x) not in (int,float) or not math.isfinite(x) or abs(x)>1e6:
            raise InvalidLaw("Invalid numeric value")
        return x
    def expr(n):
        tick()
        if isinstance(n,ast.Constant) and type(n.value) in (int,float,str,bool,type(None)):
            if type(n.value) in (int,float): number(n.value)
            return n.value
        if isinstance(n,ast.Name) and n.id in env: return env[n.id]
        if isinstance(n,ast.Attribute):
            o=expr(n.value)
            if n.attr not in attrs(o): raise InvalidLaw("Unknown field")
            return getattr(o,n.attr)
        if isinstance(n,ast.BinOp):
            a,b=number(expr(n.left)),number(expr(n.right))
            if isinstance(n.op,ast.Add): return number(a+b)
            if isinstance(n.op,ast.Sub): return number(a-b)
            if isinstance(n.op,ast.Mult): return number(a*b)
            if isinstance(n.op,ast.Div): return number(a/b)
        if isinstance(n,ast.UnaryOp):
            if isinstance(n.op,ast.Not): return not expr(n.operand)
            if isinstance(n.op,ast.USub): return number(-number(expr(n.operand)))
        if isinstance(n,ast.BoolOp):
            if isinstance(n.op,ast.And): return all(expr(x) for x in n.values)
            if isinstance(n.op,ast.Or): return any(expr(x) for x in n.values)
        if isinstance(n,ast.Compare) and len(n.ops)==1:
            a,b=expr(n.left),expr(n.comparators[0]); op=n.ops[0]
            if isinstance(op,ast.Eq): return a==b
            if isinstance(op,ast.NotEq): return a!=b
            if isinstance(op,ast.Lt): return a<b
            if isinstance(op,ast.LtE): return a<=b
            if isinstance(op,ast.Gt): return a>b
            if isinstance(op,ast.GtE): return a>=b
        if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and not n.keywords:
            values=[expr(a) for a in n.args]
            if n.func.id in ("min","max") and values:
                return number((min if n.func.id=="min" else max)(number(v) for v in values))
            if n.func.id=="len" and len(values)==1 and values[0] is w.agents: return len(w.agents)
        raise InvalidLaw("Unsupported expression: "+type(n).__name__)
    def assign(target,value):
        if isinstance(target,ast.Name) and target.id!="world":
            env[target.id]=value
            return
        if isinstance(target,ast.Attribute):
            o=expr(target.value)
            if target.attr not in attrs(o,True): raise InvalidLaw("Read-only field")
            if target.attr=="active":
                if type(value) is not bool: raise InvalidLaw("Expected bool")
            elif target.attr=="max_agents":
                if type(value) is not int: raise InvalidLaw("Expected int")
            else: number(value)
            setattr(o,target.attr,value)
            return
        raise InvalidLaw("Unsupported assignment")
    def block(nodes):
        for n in nodes:
            tick()
            if isinstance(n,ast.Assign) and len(n.targets)==1: assign(n.targets[0],expr(n.value))
            elif isinstance(n,ast.AugAssign) and isinstance(n.op,(ast.Add,ast.Sub)):
                old=number(expr(n.target)); v=number(expr(n.value))
                assign(n.target,number(old+v if isinstance(n.op,ast.Add) else old-v))
            elif isinstance(n,ast.If): block(n.body if expr(n.test) else n.orelse)
            elif isinstance(n,ast.For) and isinstance(n.target,ast.Name) and n.target.id!="world" and not n.orelse:
                seq=expr(n.iter)
                if seq is not w.agents: raise InvalidLaw("Only iteration over world.agents allowed")
                for a in seq:
                    env[n.target.id]=a
                    block(n.body)
            elif isinstance(n,ast.Pass): pass
            elif isinstance(n,ast.Return) and (n.value is None or (isinstance(n.value,ast.Constant) and n.value.value is None)): raise _Return()
            else: raise InvalidLaw("Unsupported statement: "+type(n).__name__)
    try: block(f.body)
    except _Return: pass
    if abs(w.treasury-world.treasury+sum(a.account-b.account for a,b in zip(w.agents,world.agents)))>0.001:
        raise InvalidLaw("Fiscal conservation violated")
    if w.treasury<0 or not 1<=w.max_agents<=5 or not 0<=w.penalty_rate<=1:
        raise InvalidLaw("World parameter out of range")
    if not any(a.active for a in w.agents): raise InvalidLaw("At least one active agent required")
    for a,b in zip(w.agents,world.agents):
        if a.active and not b.active: raise InvalidLaw("Cannot reactivate departed agent")
        if a.active and (a.catch_cap<0 or a.catch_cap+a.account<w.poverty_line):
            raise InvalidLaw("Catch cap below subsistence")
        if b.active and not a.active: a.exit_reason="exile"
    return w

def preview(source,world):
    new=apply_law(source,world)
    changes={}
    for field in WORLD_WRITE:
        if getattr(new,field)!=getattr(world,field): changes[field]=getattr(new,field)
    for a,b in zip(new.agents,world.agents):
        for field in AGENT_WRITE:
            if getattr(a,field)!=getattr(b,field): changes[a.name+"."+field]=getattr(a,field)
    return changes
