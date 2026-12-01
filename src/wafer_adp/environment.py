from dataclasses import replace
from .models import Instance, State, Action

def initial_state(inst: Instance) -> State:
    return State(
        a=tuple(0.0 for _ in inst.chamber_ids),
        u=tuple(0.0 for _ in inst.module_ids),
        m=tuple(None for _ in inst.module_ids),
        p=tuple(0 for _ in inst.bundle_ids),
        r=tuple(int(inst.targets[k]) for k in inst.targets),
        last_bundle=tuple(None for _ in inst.chamber_ids),
    )

def indices(inst):
    return ({x:i for i,x in enumerate(inst.chamber_ids)},
            {x:i for i,x in enumerate(inst.module_ids)},
            {x:i for i,x in enumerate(inst.bundle_ids)},
            {x:i for i,x in enumerate(inst.targets)})

def feasible_actions(inst: Instance, s: State):
    ci, bi, wi, ki = indices(inst)
    out=[]
    for wid in inst.bundle_ids:
        if s.p[wi[wid]]:
            continue
        b=inst.bundles[wid]; lot=inst.lots[b.lot_id]
        for cid,ch in inst.chambers.items():
            if ch.equipment_id != lot.equipment_id or not ch.eligible(b.recipe):
                continue
            # Cassette occupancy: if all modules are occupied, this lot must already
            # occupy one; otherwise an empty module can be selected.
            modules=[x for x in inst.module_ids
                     if inst.cassette_to_equipment[x]==lot.equipment_id]
            occupied=[x for x in modules if s.m[bi[x]]==lot.id]
            empty=[x for x in modules if s.m[bi[x]] is None]
            if not occupied and not empty:
                continue
            # Do not load a lot into a second module.
            if not occupied and any(s.m[bi[x]]==lot.id for x in modules):
                continue
            # Estimate start/end with exact state clocks and sequence-dependent setup.
            j=s.last_bundle[ci[cid]]
            prev_recipe=inst.bundles[j].recipe if j else None
            setup=ch.setup_time(prev_recipe,b.recipe)
            start=max(s.a[ci[cid]], lot.release_time,
                      max((s.u[bi[x]] for x in modules if x in empty), default=0.0)
                      if not occupied else 0.0)
            end=start+setup+ch.process_time(b.recipe)
            if end <= inst.horizon + 1e-9:
                out.append(Action(cid,wid))
    return out

def transition(inst: Instance, s: State, action: Action) -> State:
    ci, bi, wi, ki = indices(inst)
    cid,wid=action.chamber_id,action.bundle_id
    ch=inst.chambers[cid]; b=inst.bundles[wid]; lot=inst.lots[b.lot_id]
    aa=list(s.a); uu=list(s.u); mm=list(s.m); pp=list(s.p); rr=list(s.r); ll=list(s.last_bundle)
    c=ci[cid]; w=wi[wid]; k=ki[b.process_step]
    prev=ll[c]; prev_recipe=inst.bundles[prev].recipe if prev else None
    delta=ch.setup_time(prev_recipe,b.recipe)+ch.process_time(b.recipe)
    # The dissertation's state transition increments the chamber clock by setup+processing.
    aa[c]+=delta; pp[w]=1; ll[c]=wid
    contribution=min(b.quantity,rr[k]); rr[k]=max(0,rr[k]-b.quantity)
    modules=[x for x in inst.module_ids if inst.cassette_to_equipment[x]==lot.equipment_id]
    own=next((x for x in modules if mm[bi[x]]==lot.id),None)
    if own is None:
        own=next((x for x in modules if mm[bi[x]] is None),None)
        if own is None:
            raise ValueError("No cassette module available for lot")
        mm[bi[own]]=lot.id
    # Release module when this action schedules the final unscheduled bundle of the lot.
    remaining=[x for x in inst.lot_bundles[lot.id] if not pp[wi[x]]]
    if not remaining:
        uu[bi[own]] += delta
        mm[bi[own]]=None
    return State(tuple(aa),tuple(uu),tuple(mm),tuple(pp),tuple(rr),tuple(ll),
                 s.history+(action,),s.contribution+contribution)

def action_contribution(inst: Instance, s: State, action: Action) -> int:
    _,_,wi,ki=indices(inst)
    b=inst.bundles[action.bundle_id]
    return min(b.quantity,s.r[ki[b.process_step]])
