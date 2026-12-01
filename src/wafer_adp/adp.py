from dataclasses import dataclass
from .models import ADPConfig
from .environment import initial_state, feasible_actions, transition
from .heuristics import rollout
from .bounds import compute_upper_bound

@dataclass
class ADPResult:
    objective: int
    schedule: list
    upper_bound: float
    lower_bound: int
    explored_states: int
    pruned_states: int
    gap: float
    method: str
    trace: list

def _transition_priority(method, info, action, inst):
    if method=="lp":
        return info.get((action.chamber_id,action.bundle_id),0.0)
    if method=="nf":
        return info.get((inst.bundles[action.bundle_id].process_step,inst.bundles[action.bundle_id].recipe,action.chamber_id),0.0)
    return 0.0

def solve_adp(inst, config=None):
    cfg=config or ADPConfig()
    if cfg.upper_bound not in {"lp","nf"}: raise ValueError("upper_bound must be lp or nf")
    s0=initial_state(inst)
    ub0,info0=compute_upper_bound(inst,s0,cfg.upper_bound)
    lb0,sol0,_=rollout(inst,s0)
    global_ub=float(ub0); global_lb=int(lb0); incumbent=list(sol0)
    states=[(s0,float(ub0),int(lb0),info0,0.0)]
    explored=pruned=0; trace=[]
    max_stages=len(inst.bundle_ids)
    # Always expose the initial stage, including immediate-convergence cases.
    trace.append({"stage": 0, "states_in": 1, "selected": 1,
                 "global_lb": global_lb, "global_ub": global_ub,
                 "gap": (global_ub-global_lb)/global_lb if global_lb > 0 else float("inf"),
                 "note": "initial state"})
    for stage in range(max_stages+1):
        current_gap=(global_ub-global_lb)/global_lb if global_lb>0 else float("inf")
        if global_lb>0 and 0 <= current_gap <= cfg.delta:
            trace.append({"stage": stage+1, "states_in": len(states), "selected": 0,
                         "global_lb": global_lb, "global_ub": global_ub,
                         "gap": current_gap, "note": "converged"})
            break
        if not states: break
        ranked=[]
        for state,ub,lb,info,priority in states:
            explored+=1
            if ub <= global_lb:
                pruned+=1; continue
            if lb>global_lb:
                global_lb=lb
                _,sol,_=rollout(inst,state)
                incumbent=list(sol)
            value=cfg.eta*ub+(1-cfg.eta)*lb
            ranked.append((value,priority,state,ub,lb))
        ranked.sort(key=lambda x:(x[0],x[1]),reverse=True)
        if cfg.selection_strategy == "diverse":
            # Improvement over paper's value-only top-k selection:
            # first retain the best state for each distinct scheduled-bundle set,
            # then fill remaining beam slots by value. This preserves alternatives
            # that schedule different bundle subsets instead of crowding the beam
            # with near-duplicate states.
            selected=[]
            seen_bundle_sets=set()
            for item in ranked:
                state=item[2]
                bundle_set=tuple(i for i,done in enumerate(state.p) if done)
                if bundle_set not in seen_bundle_sets:
                    selected.append(item)
                    seen_bundle_sets.add(bundle_set)
                    if len(selected)>=cfg.kappa:
                        break
            if len(selected)<cfg.kappa:
                selected_ids={id(item) for item in selected}
                selected.extend(item for item in ranked if id(item) not in selected_ids
                                and len(selected)<cfg.kappa)
        elif cfg.selection_strategy == "paper":
            selected=ranked[:cfg.kappa]
        else:
            raise ValueError("selection_strategy must be 'paper' or 'diverse'")
        trace.append({"stage":stage+1,"states_in":len(states),"selected":len(selected),
                      "global_lb":global_lb,"global_ub":global_ub,
                      "gap": (global_ub-global_lb)/global_lb if global_lb>0 else float("inf"),
                      "note":"expanded"})
        next_states=[]
        for _,_,state,ub,lb in selected:
            for action in feasible_actions(inst,state):
                child=transition(inst,state,action)
                child_lb,child_sol,_=rollout(inst,child)
                child_ub,child_info=compute_upper_bound(inst,child,cfg.upper_bound)
                if child_lb>global_lb:
                    global_lb=child_lb
                    incumbent=list(child_sol)
                global_ub=max(global_ub,float(child_ub))
                if child_ub>global_lb:
                    if cfg.upper_bound=="lp":
                        priority=child_info.get((action.chamber_id,action.bundle_id),0.0)
                    elif cfg.upper_bound=="nf":
                        b=inst.bundles[action.bundle_id]
                        priority=child_info.get((b.process_step,b.recipe,action.chamber_id),0.0)
                    next_states.append((child,float(child_ub),int(child_lb),child_info,priority))
                else: pruned+=1
                if len(next_states)>=cfg.max_states: break
            if len(next_states)>=cfg.max_states: break
        # De-duplicate by state signature, preserving best UB/LB/priority.
        dedup={}
        for item in next_states:
            st=item[0]; key=(st.a,st.u,st.m,st.p,st.r,st.last_bundle)
            old=dedup.get(key)
            if old is None or item[1]>old[1]: dedup[key]=item
        states=list(dedup.values())
    gap=max(0.0, (global_ub-global_lb)/global_lb) if global_lb>0 else float("inf")
    return ADPResult(global_lb,incumbent,global_ub,global_lb,explored,pruned,gap,cfg.upper_bound,trace)
