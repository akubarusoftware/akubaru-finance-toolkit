"""Paper-only bid/ask replay and risk arithmetic. No network or broker integration."""
import math
import random

CLASSES = ("target", "stop", "close")

def finite(x):
    try:
        return type(x) in (int,float) and math.isfinite(x)
    except OverflowError:
        return False

def num(x):
    if not finite(x): raise ValueError("nonfinite input")
    return float(x)

def quotes(rows):
    out=[]
    for row in rows:
        if len(row)!=3: raise ValueError("quote schema")
        t,b,a=row
        if type(t)!=int or t<0 or not all(finite(v) and v>0 for v in (b,a)) or b>a or (out and t<out[-1][0]):
            raise ValueError("invalid tick")
        out.append((t,float(b),float(a)))
    if len(out)<2: raise ValueError("at least two ticks")
    return out

def outcome(rows,side,stop,target,cost,slippage):
    rows=quotes(rows);stop,target,cost,slippage=map(num,(stop,target,cost,slippage))
    if side not in ("buy","sell") or min(stop,target)<=0 or min(cost,slippage)<0: raise ValueError("plan")
    buy=side=="buy";entry=rows[0][2]+slippage if buy else rows[0][1]-slippage
    if not (0<stop<entry<target if buy else 0<target<entry<stop): raise ValueError("barriers")
    initial=rows[0][1] if buy else rows[0][2]
    if not (stop<initial<target if buy else target<initial<stop): raise ValueError("barriers already crossed at entry")
    risk=abs(entry-stop)+cost+slippage
    result="close"
    for t,b,a in rows[1:]:
        mark=b if buy else a
        if (mark<=stop if buy else mark>=stop):
            result="stop";break
        if (mark>=target if buy else mark<=target):
            result="target";break
    # Target conservatively filled at limit, gap through stop at first quote.
    # Slippage is price units per side; cost is round-trip price-unit equivalent.
    fill=(target if result=="target" else mark)+(-slippage if buy else slippage)
    if fill<=0 or not finite(fill): raise ValueError("invalid execution price")
    net=(fill-entry if buy else entry-fill)-cost
    if not finite(net) or not finite(risk) or risk<=0: raise ValueError("invalid outcome")
    return {"outcome":result,"net":net,"R":net/risk,"exit":fill}

def simulate(blocks,start,side,stop,target,cost,slippage,draws=1000,steps=12,seed=19):
    if type(draws)!=int or not 1<=draws<=5000 or type(steps)!=int or not 1<=steps<=120:raise ValueError("bounds")
    if not 2<=len(blocks)<=10000:raise ValueError("block count")
    # Preserve adjacent returns and joint bid/ask within a block.
    norm=[];size=None;duration=None
    for block in blocks:
        rows=quotes(block)
        if len(rows)>121 or any(b[0]<=a[0] for a,b in zip(rows,rows[1:])):raise ValueError("block order")
        offsets=[t-rows[0][0] for t,_,_ in rows]
        if size is None:size=len(rows);duration=offsets
        if len(rows)!=size or offsets!=duration:raise ValueError("equal sampling grid required")
        base=(rows[0][1]+rows[0][2])/2
        norm.append([(t,b/base,a/base) for t,(_,b,a) in zip(offsets[1:],rows[1:])])
    if steps%(size-1):raise ValueError("horizon not divisible by block")
    t,b,a=start;quotes([start,(t+1,b,a)])
    rng=random.Random(seed);counts=dict.fromkeys(CLASSES,0);rs=[];series=[[] for _ in range(steps+1)]
    for _ in range(draws):
        path=[start]
        for j in range(steps//(size-1)):
            base=(path[-1][1]+path[-1][2])/2;origin=path[-1][0]
            path.extend((origin+offset,base*b,base*a) for offset,b,a in rng.choice(norm))
        r=outcome(path,side,stop,target,cost,slippage)
        counts[r["outcome"]]+=1;rs.append(r["R"])
        for col,(_,b,a) in zip(series,path):col.append((b+a)/2)
    def percentile(xs,p):
        xs=sorted(xs);return xs[int((len(xs)-1)*p)]
    return {"probabilities":{k:v/draws for k,v in counts.items()},"net_mean_R":sum(rs)/draws,
            "fan":[[percentile(x,q) for q in (.05,.5,.95)] for x in series],
            "draws":draws,"seed":seed,"blocks":len(blocks),"scope":"DEVELOPMENT_ONLY; not calibrated"}

def risk(q):
    why=[]
    for k in ("verified","session_open"):
        if q.get(k) is not True:why.append(k.upper()+"_REQUIRED")
    if q.get("duplicate") is not False:why.append("DUPLICATE_OR_UNKNOWN")
    keys=("entry","bid","ask","stop","target","lot","lot_min","lot_max","lot_step","unit_value","roundtrip_cost","slippage","trade_cap","daily_cap","used_risk","quote_age_seconds","margin_required","free_margin","open_risk","entry_count","entry_limit","min_rr")
    try:
        x={k:num(q[k]) for k in keys}
        if min(x.values())<0 or min(x[k] for k in ("entry","bid","ask","stop","target","lot","lot_min","lot_max","lot_step","unit_value","trade_cap","daily_cap","entry_limit","min_rr"))<=0 or x["bid"]>x["ask"] or q.get("side") not in ("buy","sell"):
            raise ValueError("invalid risk fields")
        if any(x[k]!=int(x[k]) for k in ("entry_count","entry_limit")):raise ValueError("entry counts")
        buy=q["side"]=="buy"
        entry=(max(x["entry"],x["ask"])+x["slippage"] if buy else min(x["entry"],x["bid"])-x["slippage"])
        if not (0<x["stop"]<entry<x["target"] if buy else 0<x["target"]<entry<x["stop"]):why.append("INVALID_BARRIERS")
        mark=x["bid"] if buy else x["ask"]
        if not (x["stop"]<mark<x["target"] if buy else x["target"]<mark<x["stop"]):why.append("BARRIER_ALREADY_CROSSED")
        if x["quote_age_seconds"]>5:why.append("STALE_QUOTE")
        lot=x["lot"]
        if not x["lot_min"]<=lot<=x["lot_max"] or abs((lot-x["lot_min"])/x["lot_step"]-round((lot-x["lot_min"])/x["lot_step"]))>1e-7:why.append("LOT_STEP_OR_LIMIT")
        value=lot*x["unit_value"]
        loss=(abs(entry-x["stop"])+x["slippage"])*value+x["roundtrip_cost"]
        gain=(abs(x["target"]-entry)-x["slippage"])*value-x["roundtrip_cost"]
        rr=gain/loss
        if not all(finite(n) for n in (loss,gain,rr)):raise ValueError("overflow")
        if loss>x["trade_cap"]:why.append("TRADE_CAP")
        if x["used_risk"]+x["open_risk"]+loss>x["daily_cap"]:why.append("DAILY_RISK_CAP")
        if rr<x["min_rr"]:why.append("NET_REWARD_RISK")
        if x["entry_count"]>=x["entry_limit"]:why.append("ENTRY_LIMIT")
        if x["margin_required"]>=x["free_margin"]:why.append("MARGIN")
        return {"status":"BLOCK" if why else "PASS_PAPER_ONLY","reasons":why,"loss":loss,"reward_risk":rr,"execution_allowed":False}
    except (ValueError,KeyError,TypeError,OverflowError,ZeroDivisionError):
        return {"status":"BLOCK","reasons":why+["MISSING_OR_INVALID_RISK_INPUT"],"loss":None,"execution_allowed":False}

def brier(p,label):
    if label not in CLASSES or set(p)!=set(CLASSES) or not all(finite(v) and 0<=v<=1 for v in p.values()) or abs(sum(p.values())-1)>1e-8:raise ValueError("probabilities")
    return sum((p[k]-(k==label))**2 for k in CLASSES)
