from pathlib import Path
from wafer_adp.io import load_instance
from wafer_adp.environment import initial_state, feasible_actions, transition, action_contribution

DATA = Path(__file__).parents[1] / "data" / "sample_instance.json"

def test_initial_state_and_transition():
    inst=load_instance(DATA)
    s=initial_state(inst)
    assert len(s.a)==len(inst.chambers)
    acts=feasible_actions(inst,s)
    assert acts
    a=acts[0]
    value=action_contribution(inst,s,a)
    s2=transition(inst,s,a)
    assert sum(s2.p)==1
    assert s2.contribution==value
