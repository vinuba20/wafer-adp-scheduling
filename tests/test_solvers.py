from pathlib import Path
from wafer_adp.io import load_instance
from wafer_adp.adp import solve_adp
from wafer_adp.models import ADPConfig

DATA = Path(__file__).parents[1] / "data" / "sample_instance.json"

def test_lp_and_nf_bound_variants_run():
    inst=load_instance(DATA)
    for method in ("lp","nf"):
        result=solve_adp(inst,ADPConfig(kappa=3,eta=.2,delta=.01,beta=6,upper_bound=method,max_states=100))
        assert result.objective >= 0
        assert result.lower_bound == result.objective
        assert result.schedule is not None


def test_diverse_selection_strategy_runs():
    inst=load_instance(DATA)
    result=solve_adp(inst,ADPConfig(kappa=3,eta=.2,delta=.01,beta=6,
                                    upper_bound="nf",max_states=100,
                                    selection_strategy="diverse"))
    assert result.objective >= 0
    assert result.schedule is not None


def test_24_chamber_instance_has_requested_scale():
    large=DATA.parent / "instance_24_chambers.json"
    inst=load_instance(large)
    assert len(inst.chamber_ids) == 24
    assert 20 <= len(inst.chamber_ids) <= 25
