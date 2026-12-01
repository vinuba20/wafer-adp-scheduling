import math
import numpy as np
from scipy.optimize import linprog
from .environment import indices

def relaxed_lp_bound(inst, s):
    # Implements the paper's relaxed LP (4.34)-(4.42), with prior state actions fixed.
    ci,bi,wi,ki=indices(inst)
    bundles=list(inst.bundle_ids); chambers=list(inst.chamber_ids)
    lots=list(inst.lots); equip=list(inst.equipment)
    zkeys=[(c,w) for c in chambers for w in bundles]
    ykeys=[(e,l) for e in equip for l in lots]
    gkeys=list(inst.targets)
    # variable order: z, y, g
    nz,ny,ng=len(zkeys),len(ykeys),len(gkeys); n=nz+ny+ng
    zi={x:i for i,x in enumerate(zkeys)}
    yi={x:nz+i for i,x in enumerate(ykeys)}
    gi={x:nz+ny+i for i,x in enumerate(gkeys)}
    cobj=np.zeros(n)
    for k in gkeys: cobj[gi[k]]=-1.0
    A=[]; B=[]
    def add(row,rhs): A.append(row); B.append(rhs)
    # each bundle at most once
    for w in bundles:
        row=np.zeros(n)
        for c in chambers: row[zi[c,w]]=1
        add(row,1)
    # each lot at most one equipment
    for l in lots:
        row=np.zeros(n)
        for e in equip: row[yi[e,l]]=1
        add(row,1)
    # eligibility and lot-equipment linkage
    for c in chambers:
        ch=inst.chambers[c]; e=ch.equipment_id
        for w in bundles:
            b=inst.bundles[w]; lot=inst.lots[b.lot_id]
            row=np.zeros(n); row[zi[c,w]]=1
            if ch.eligible(b.recipe) and lot.equipment_id==e:
                row[yi[e,lot.id]]=-1
            add(row,0)
    # Eq 4.39 workload time by later-released lots; RHS U_cl from state.
    for c in chambers:
        ch=inst.chambers[c]
        for l0 in lots:
            rel=inst.lots[l0].release_time
            row=np.zeros(n)
            for w in bundles:
                b=inst.bundles[w]
                if b.release_time >= rel-1e-9 and ch.eligible(b.recipe) and inst.lots[b.lot_id].equipment_id==ch.equipment_id:
                    row[zi[c,w]]=ch.process_time(b.recipe)
            rhs=max(0.0,inst.horizon-max(s.a[ci[c]],rel))
            add(row,rhs)
    # target fulfillment
    for k in gkeys:
        row=np.zeros(n); row[gi[k]]=1
        for c in chambers:
            ch=inst.chambers[c]
            for w in inst.step_bundles[k]:
                if ch.eligible(inst.bundles[w].recipe):
                    row[zi[c,w]]-=inst.bundles[w].quantity
        add(row,0)
    bounds=[]
    for c,w in zkeys:
        fixed=next((a for a in s.history if a.chamber_id==c and a.bundle_id==w),None)
        if fixed: bounds.append((1,1))
        elif s.p[wi[w]]: bounds.append((0,0))
        else:
            b=inst.bundles[w]; lot=inst.lots[b.lot_id]
            bounds.append((0,1 if inst.chambers[c].eligible(b.recipe) and inst.chambers[c].equipment_id==lot.equipment_id else 0))
    for e,l in ykeys:
        bounds.append((1,1) if any(inst.lots[a.bundle_id and inst.bundles[a.bundle_id].lot_id].equipment_id==e for a in s.history if inst.bundles[a.bundle_id].lot_id==l) else (0,1))
    for k in gkeys: bounds.append((0,float(inst.targets[k])))
    res=linprog(cobj,A_ub=np.asarray(A),b_ub=np.asarray(B),bounds=bounds,method="highs")
    if not res.success:
        # A failed relaxation must not be advertised as a valid finite bound.
        return float(sum(s.r)), {}
    return int(math.ceil(-res.fun-1e-8)), {key:res.x[idx] for key,idx in zi.items()}

def network_flow_bound(inst, s):
    # Paper Algorithm 4.2: max-flow capacity then min-cost flow allocation.
    # scipy.optimize.linprog expresses the min-cost flow LP on the same bipartite graph.
    from scipy.optimize import linprog
    ci,bi,wi,ki=indices(inst)
    workloads={}
    for wid in inst.bundle_ids:
        if s.p[wi[wid]]: continue
        b=inst.bundles[wid]; k=b.process_step
        if s.r[ki[k]]<=0: continue
        key=(k,b.recipe)
        workloads.setdefault(key,[]).append(wid)
    # Aggregate bundle workload nodes by (step, recipe), with wafer processing-time capacity.
    wnodes=list(workloads)
    edges=[]
    for u in wnodes:
        ws=workloads[u]
        eligible_ch={c for c,ch in inst.chambers.items()
                     if any(ch.eligible(inst.bundles[w].recipe) for w in ws)}
        for c in eligible_ch:
            ch=inst.chambers[c]
            max_time=max(ch.process_time(inst.bundles[w].recipe) for w in ws)
            cap=min(sum(inst.bundles[w].quantity*ch.process_time(inst.bundles[w].recipe)
                        for w in ws),max(0,inst.horizon-s.a[ci[c]]))
            edges.append((u,c,cap,max_time))
    if not edges: return 0, {}
    # A source->workload capacity equals maximum time required over eligible chambers.
    source_caps=[]
    for u in wnodes:
        vals=[cap for uu,c,cap,cost in edges if uu==u]
        source_caps.append(max(vals) if vals else 0)
    chamber_caps={c:max(0,inst.horizon-s.a[ci[c]]) for c in inst.chamber_ids}
    # maximum flow via LP
    ne=len(edges); A=[]; B=[]
    for u,cap in zip(wnodes,source_caps):
        row=np.zeros(ne)
        for j,e in enumerate(edges):
            if e[0]==u: row[j]=1
        A.append(row); B.append(cap)
    for c,cap in chamber_caps.items():
        row=np.zeros(ne)
        for j,e in enumerate(edges):
            if e[1]==c: row[j]=1
        A.append(row); B.append(cap)
    maxres=linprog(-np.ones(ne),A_ub=np.asarray(A),b_ub=np.asarray(B),bounds=[(0,None)]*ne,method="highs")
    if not maxres.success: return 0, {}
    fmax=-maxres.fun
    # Min-cost flow of exactly fmax time, costs are processing times.
    Aeq=[np.ones(ne)]; beq=[fmax]
    minres=linprog(np.array([e[3] for e in edges]),A_ub=np.asarray(A),b_ub=np.asarray(B),
                   A_eq=np.asarray(Aeq),b_eq=np.asarray(beq),bounds=[(0,None)]*ne,method="highs")
    if not minres.success: return 0, {}
    z=0.0; transition={}
    for flow,(u,c,cap,cost) in zip(minres.x,edges):
        z += flow/cost if cost else 0
        transition[(u,c)] = float(flow)
    return int(math.floor(z+1e-9)), transition

def compute_upper_bound(inst,s,method):
    if method == "lp":
        return relaxed_lp_bound(inst, s)
    if method == "nf":
        # The current NF relaxation can underestimate achievable target fulfillment
        # when heterogeneous bundle times are aggregated. Never expose that as
        # an upper bound: the sum of remaining targets is a universally valid
        # (though possibly loose) fallback bound.
        nf_value, info = network_flow_bound(inst, s)
        safe_target_bound = int(sum(max(0, int(x)) for x in s.r))
        return max(int(nf_value), safe_target_bound), info
    raise ValueError("upper-bound method must be lp or nf")
