import json
from .models import Instance, Equipment, Chamber, Lot, Bundle

def load_instance(path):
    d=json.load(open(path,encoding="utf-8"))
    equipment={x["id"]:Equipment(x["id"],tuple(x["chambers"]),tuple(x["cassette_modules"])) for x in d["equipment"]}
    chambers={x["id"]:Chamber(x["id"],x["equipment_id"],tuple(x["eligible_recipes"]),
                              x["processing_times"],x.get("setup_times",{})) for x in d["chambers"]}
    lots={x["id"]:Lot(**x) for x in d["lots"]}
    bundles={x["id"]:Bundle(**x) for x in d["bundles"]}
    return Instance(d["horizon"],equipment,chambers,lots,bundles,d["targets"])

def save_instance(inst,path):
    d={"horizon":inst.horizon,
       "equipment":[{"id":e.id,"chambers":list(e.chambers),"cassette_modules":list(e.cassette_modules)} for e in inst.equipment.values()],
       "chambers":[{"id":c.id,"equipment_id":c.equipment_id,"eligible_recipes":list(c.eligible_recipes),
                    "processing_times":c.processing_times,"setup_times":c.setup_times} for c in inst.chambers.values()],
       "lots":[vars(x) for x in inst.lots.values()],"bundles":[vars(x) for x in inst.bundles.values()],
       "targets":inst.targets}
    json.dump(d,open(path,"w",encoding="utf-8"),indent=2)
