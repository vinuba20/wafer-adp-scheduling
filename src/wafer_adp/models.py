from dataclasses import dataclass, field
from typing import Dict, Tuple, Optional

@dataclass(frozen=True)
class Equipment:
    id: str
    chambers: Tuple[str, ...]
    cassette_modules: Tuple[str, ...]

@dataclass(frozen=True)
class Chamber:
    id: str
    equipment_id: str
    eligible_recipes: Tuple[str, ...]
    processing_times: Dict[str, float]  # recipe -> time per bundle (paper P_ci)
    setup_times: Dict[str, float] = field(default_factory=dict) # previous_recipe -> setup time
    def eligible(self, recipe: str) -> bool:
        return recipe in self.eligible_recipes
    def process_time(self, recipe: str) -> float:
        return float(self.processing_times[recipe])
    def setup_time(self, previous_recipe: Optional[str], recipe: str) -> float:
        if previous_recipe is None or previous_recipe == recipe:
            return 0.0
        return float(self.setup_times.get(previous_recipe, 0.0))

@dataclass(frozen=True)
class Lot:
    id: str
    equipment_id: str
    process_step: str
    release_time: float
    recipe: str
    wafer_count: int

@dataclass(frozen=True)
class Bundle:
    id: str
    lot_id: str
    process_step: str
    recipe: str
    quantity: int
    release_time: float

@dataclass
class Instance:
    horizon: float
    equipment: Dict[str, Equipment]
    chambers: Dict[str, Chamber]
    lots: Dict[str, Lot]
    bundles: Dict[str, Bundle]
    targets: Dict[str, int]
    cassette_to_equipment: Dict[str, str] = field(default_factory=dict)
    def __post_init__(self):
        if not self.cassette_to_equipment:
            self.cassette_to_equipment = {
                b: e.id for e in self.equipment.values() for b in e.cassette_modules
            }
        self.lot_bundles = {l: tuple(i for i,b in self.bundles.items() if b.lot_id == l)
                            for l in self.lots}
        self.step_bundles = {k: tuple(i for i,b in self.bundles.items() if b.process_step == k)
                             for k in self.targets}
        self.chamber_ids = tuple(self.chambers)
        self.bundle_ids = tuple(self.bundles)
        self.module_ids = tuple(self.cassette_to_equipment)

@dataclass(frozen=True)
class Action:
    chamber_id: str
    bundle_id: str

@dataclass(frozen=True)
class State:
    # Paper state S_t=(a,u,m,p,r,l), plus immutable schedule history for bounds/reporting.
    a: Tuple[float, ...]
    u: Tuple[float, ...]
    m: Tuple[Optional[str], ...]
    p: Tuple[int, ...]
    r: Tuple[int, ...]
    last_bundle: Tuple[Optional[str], ...]
    history: Tuple[Action, ...] = ()
    contribution: int = 0

@dataclass
class ADPConfig:
    kappa: int = 50
    eta: float = 0.2
    delta: float = 0.01
    beta: int = 6
    upper_bound: str = "lp"   # lp or nf
    max_states: int = 10000
    selection_strategy: str = "diverse"  # paper: value-only top-k; diverse: bundle-set diversity first
