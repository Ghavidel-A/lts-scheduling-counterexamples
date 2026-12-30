"""Reproduce the deterministic scheduling examples. Python 3.9+ standard library only."""
import argparse
import csv
from fractions import Fraction as F
from itertools import combinations
from math import lcm
from pathlib import Path

TIES = ("index", "reverse", "shortest", "longest", "previous")
POLICIES = ("LTS", "LTS+cap", "GEDF", "EDZL")
CASES = {
    "idle_240": (3, [(14,20), (22,48), (11,12), (11,12)]),
    "lag_example": (2, [(1,2), (3,4), (2,5), (1,6), (1,6)]),
    "below97_m2": (2, [(1,2)]*3 + [(1,12)]*5),
    "below97_m4": (4, [(1,2)]*6 + [(1,9)]*7),
    "below97_m8": (8, [(1,2)]*12 + [(1,9)]*13),
    "cap_hurts": (4, [(7,8), (7,8), (20,30), (38,60), (38,40)]),
    "cap_helps": (2, [(37,40), (5,15), (15,30), (7,30)]),
    "short_idle": (3, [(9,10), (9,10), (15,20), (9,20)]),
    "tie_sensitive": (3, [(8,9), (9,18), (8,9), (13,18)]),
    "unrestricted_n": (8, [(1,2)]*9 + [(1,9)]*22),
}
def require(condition, info):
    if not condition:
        raise AssertionError(info)

def dump(path, rows):
    with path.open("w", newline="", encoding="utf-8-sig") as file:
        w=csv.DictWriter(file,fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)

def ids(indices):
    return " ".join(str(i+1) for i in indices)

def details(tasks,t,k,policy):
    """Key with lower values first, then lead. No tie rule is folded in here."""
    keys, leads, zero, raw, rem = {}, {}, [], {}, {}
    for i,(c,p) in enumerate(tasks):
        if k[i]==c:
            continue
        s=t%p
        lax=p-s-(c-k[i])
        require(lax>=0, ("unexpected negative laxity",i,t))
        if not lax:
            zero.append(i)
        u=F(c,p)
        lag=u*s-k[i]
        value=u+(1-u)*lag
        require(value==F(c*p+(p-c)*(c*s-k[i]*p),p*p), "priority arithmetic")
        leads[i],raw[i],rem[i]=-lag,value,c-k[i]
        if policy in ("GEDF","EDZL"):
            keys[i]=(int(policy=="EDZL" and lax>0),p-s)
        elif not lax:
            keys[i]=(0,0)
        else:
            tier=2 if policy in ("LTS+cap","lag+cap") and lag<=-1 else 1
            score={"LTS":value,"LTS+cap":value,"lag":lag,"lag+cap":lag,
                   "weighted_lag":(1-u)*lag,"unit_weight":u+lag}[policy]
            keys[i]=(tier,-score)
    return keys, leads, zero, raw, rem

def step(tasks,t,k,run):
    """Test actual deadlines before resetting, distinguish earlier impossibility."""
    k=tuple(ki+int(i in run) for i,ki in enumerate(k))
    missed=[]
    impossible=[]
    nxt=list(k)
    for i,(c,p) in enumerate(tasks):
        require(k[i]<=c,"over-execution")
        s=(t+1)%p
        if s==0:
            if k[i]<c:
                missed.append(i)
            nxt[i]=0
        elif c-k[i]>p-s:
            impossible.append(i)
    status="miss" if missed else ("negative_laxity" if impossible else "")
    return tuple(nxt),status,(missed or impossible)

def simulate(name,m,tasks,policy,tie="index",traces=None):
    H=lcm(*(p for c,p in tasks))
    U=sum(F(c,p) for c,p in tasks)
    require(U<=m and all(1<=c<=p for c,p in tasks),name)
    k=(0,)*len(tasks)
    old=set()
    idle=[]
    lead_slots=[]
    lead_max=F(0)
    history=[]
    status=""
    for t in range(H):
        keys,leads,z,raw,rem=details(tasks,t,k,policy)
        def rank(i):
            p=tasks[i][1]
            return keys[i], {"index":i,"reverse":-i,"shortest":p,
                             "longest":-p,"previous":int(i not in old)}[tie],i
        chosen=sorted(keys,key=rank)[:m]
        old=set(chosen)
        history.append(tuple(sorted(chosen)))
        idle.extend([t]*(m-len(chosen)))
        lead_max=max([lead_max]+list(leads.values()))
        if any(x>=1 for x in leads.values()):
            lead_slots.append(t)
        nxt,status,failed=step(tasks,t,k,old)
        if traces is not None:
            traces.append(dict(case=name,policy=policy,tie=tie,t=t,
               k_before=" ".join(map(str,k)),active=ids(keys),zero_laxity=ids(z),
               lead_at_least_one=ids(i for i in keys if leads[i]>=1),
               lead=" ".join(f"T{i+1}={leads[i]}" for i in keys),
               lts_value_before_promotion=" ".join(f"T{i+1}={raw[i]}" for i in keys),
               run_by_priority=ids(chosen),idle_processors=m-len(chosen),
               outcome_at_t_plus_one=status,affected=ids(failed)))
        k=nxt
        if status:
            break
    if not status:
        require(t+1==H and not any(k),("bad boundary",name))
    summary=dict(case=name,policy=policy,tie=tie,m=m,n=len(tasks),H=H,
            U_over_m=str(U/m),load_percent=f"{100*float(U/m):.6f}",
            slack_in_H=int((m-U)*H),outcome=status or "pass",stop=t+1,
            affected=ids(failed),idle_units=len(idle),idle_times=" ".join(map(str,idle)),
            zero_ids_at_last_slot=ids(z),max_active_lead=str(lead_max),
            first_active_lead_ge_one=lead_slots[0] if lead_slots else "")
    return summary,history

def explore_all_ties(name,m,tasks,policy):
    """Explore every tied subset at the dispatch boundary, merging identical states."""
    H=lcm(*(p for c,p in tasks))
    states={((0,)*len(tasks),())}
    outcomes=set()
    max_width=1
    max_lead=F(0)
    for t in range(H):
        future=set()
        for k,idles in states:
            keys,leads,z,raw,rem=details(tasks,t,k,policy)
            max_lead=max([max_lead]+list(leads.values()))
            if len(keys)<=m:
                choices=[set(keys)]
            else:
                edge=sorted(keys.values())[m-1]
                fixed={i for i in keys if keys[i]<edge}
                tied=[i for i in keys if keys[i]==edge]
                choices=(fixed.union(group) for group in combinations(tied,m-len(fixed)))
            for run in choices:
                nxt,status,failed=step(tasks,t,k,run)
                idle=idles+(t,)*(m-len(run))
                if status or t+1==H:
                    outcomes.add((status or "pass",t+1,idle,ids(failed)))
                else:
                    future.add((nxt,idle))
        states=future
        max_width=max(max_width,len(states))
        if not states:
            break
    return [dict(case=name,policy=policy,outcome=status,stop=stop,
            idle_times=" ".join(map(str,idle)),affected=who,
            max_states_per_layer=max_width,max_active_lead_across_paths=str(max_lead))
            for status,stop,idle,who in sorted(outcomes)]

def check_family():
    # r>=2, 1<=b<m. Unrestricted n. Verify a finite grid in addition to the proof.
    checked=0
    for m in range(2,11):
        for b in range(1,m):
            for r in range(2,9):
                for p in (4*r,4*r+1):
                    tasks=[(1,2)]*(2*m-b)+[(1,p)]*((r+1)*b+1)
                    for policy in ("LTS","LTS+cap","unit_weight","lag","weighted_lag"):
                        row,_=simulate("family",m,tasks,policy)
                        expected=4 if policy in ("lag","weighted_lag") else 2*r+2
                        require(row["outcome"]=="miss" and row["stop"]==expected and
                                row["idle_units"]==0 and row["first_active_lead_ge_one"]=="",row)
                    checked+=1
    return checked

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=Path(__file__).resolve().parent.parent/"results"/"examples")
    arg=parser.parse_args()
    arg.out.mkdir(exist_ok=True,parents=True)
    summ,trace,all_ties,task_rows=[],[],[],[]
    results={}
    for name,(m,tasks) in CASES.items():
        task_rows.extend(dict(case=name,m=m,id=i+1,C=c,T=p) for i,(c,p) in enumerate(tasks))
        for tie in TIES:
            policies=POLICIES+("lag","lag+cap","weighted_lag","unit_weight") if name=="lag_example" else POLICIES
            sched={}
            for policy in policies:
                row,h=simulate(name,m,tasks,policy,tie,trace if tie=="index" else None)
                summ.append(row)
                results[name,policy,tie]=row
                sched[policy]=h
                if name.startswith("below97") or name=="unrestricted_n":
                    if policy in ("LTS","LTS+cap"):
                        require(row["outcome"]=="miss" and row["stop"]==(8 if m==2 else 6)
                                and row["idle_units"]==0 and row["first_active_lead_ge_one"]=="",row)
                    else:
                        require(row["outcome"]=="pass",row)
                if name=="idle_240" and policy in ("LTS","LTS+cap"):
                    require(row["idle_times"]=="11 107 227" and row["stop"]==240
                            and row["outcome"]=="miss" and row["max_active_lead"]=="5/6",row)
                if name in ("cap_helps","cap_hurts") and policy in ("LTS","LTS+cap"):
                    ok=(name=="cap_helps")== (policy=="LTS+cap")
                    require(row["outcome"]==("pass" if ok else "miss"),row)
            if name=="lag_example":
                require(sched["lag"]==sched["lag+cap"],"rank mismatch")
            if name=="cap_hurts" and tie=="index":
                first=next(j for j,(a,b) in enumerate(zip(sched["LTS"],sched["LTS+cap"])) if a!=b)
                require(first==20 and results[name,"LTS+cap",tie]["idle_times"]=="39","cap case")
        if name in ("idle_240","short_idle","cap_helps","cap_hurts","tie_sensitive","lag_example"):
            for policy in ("LTS","LTS+cap"):
                all_ties.extend(explore_all_ties(name,m,tasks,policy))
    require(results["lag_example","lag","index"]["stop"]==40,"paper lag case")
    require(results["idle_240","LTS","index"]["affected"]=="4","index miss")
    grid=check_family()
    for fname,rows in [("cases.csv",task_rows),("summary.csv",summ),
                       ("trace_index.csv",trace),("all_ties.csv",all_ties)]:
        dump(arg.out/fname,rows)
    print(f"Verified {len(CASES)} specified cases, {len(summ)} trajectories, {grid} additional family members.")
    print("CSV output:",arg.out)
if __name__=="__main__":
    main()
