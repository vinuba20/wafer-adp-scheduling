from .environment import feasible_actions, transition, action_contribution

def chamber_order(inst, state):
    # Paper: ascending processing times and ascending number of recipes handled.
    def key(cid):
        ch=inst.chambers[cid]
        vals=list(ch.processing_times.values())
        return (sum(vals)/len(vals) if vals else float("inf"),
                len(ch.eligible_recipes), cid)
    return sorted(inst.chamber_ids,key=key)

def bundle_order(inst, state, candidates, criterion):
    # Appendix C: release asc; then one of the four stated secondary/tertiary rules.
    def key(wid):
        b=inst.bundles[wid]
        step_index=list(inst.targets).index(b.process_step)
        rem=state.r[step_index]
        ch_times=[ch.process_time(b.recipe) for ch in inst.chambers.values()
                  if ch.eligible(b.recipe)]
        pt=min(ch_times) if ch_times else float("inf")
        if criterion==1: tail=(-pt,-rem)
        elif criterion==2: tail=(pt,-rem)
        elif criterion==3: tail=(-rem,-pt)
        else: tail=(-rem,pt)
        return (b.release_time,*tail,wid)
    return sorted(candidates,key=key)

def rollout(inst, start_state, criterion=None):
    criteria=[criterion] if criterion else [1,2,3,4]
    best=None
    for rule in criteria:
        s=start_state
        candidates={wid for i,wid in enumerate(inst.bundle_ids) if not s.p[i]}
        trajectory=[]
        while candidates:
            actions=feasible_actions(inst,s)
            if not actions: break
            ordered_ch=chamber_order(inst,s)
            ordered_b=bundle_order(inst,s,candidates,rule)
            chosen=None
            for c in ordered_ch:
                for wid in ordered_b:
                    if any(a.chamber_id==c and a.bundle_id==wid for a in actions):
                        chosen=next(a for a in actions if a.chamber_id==c and a.bundle_id==wid)
                        break
                if chosen: break
            if chosen is None: break
            s=transition(inst,s,chosen); trajectory.append(chosen); candidates.remove(chosen.bundle_id)
        result=(s.contribution,tuple(trajectory),s)
        if best is None or result[0]>best[0]:
            best=result
    return best
