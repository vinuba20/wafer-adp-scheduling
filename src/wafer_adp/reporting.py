from .environment import indices

def schedule_timeline(inst, actions):
    """Replay actions and attach start, finish, setup, and processing timestamps."""
    ci, bi, wi, _ = indices(inst)
    chamber_ready = {c: 0.0 for c in inst.chamber_ids}
    module_ready = {m: 0.0 for m in inst.module_ids}
    module_lot = {m: None for m in inst.module_ids}
    last_recipe = {c: None for c in inst.chamber_ids}
    lot_remaining = {l: len(inst.lot_bundles[l]) for l in inst.lots}
    rows = []
    for seq, action in enumerate(actions, 1):
        c, w = action.chamber_id, action.bundle_id
        b = inst.bundles[w]; lot = inst.lots[b.lot_id]; ch = inst.chambers[c]
        modules = [m for m in inst.module_ids if inst.cassette_to_equipment[m] == lot.equipment_id]
        own = next((m for m in modules if module_lot[m] == lot.id), None)
        loading = own is None
        if loading:
            m = min((m for m in modules if module_lot[m] is None), key=lambda x: module_ready[x])
            module_lot[m] = lot.id
        else:
            m = own
        setup = ch.setup_time(last_recipe[c], b.recipe)
        start = max(chamber_ready[c], lot.release_time, module_ready[m] if loading else 0.0)
        process_start = start + setup
        finish = process_start + ch.process_time(b.recipe)
        chamber_ready[c] = finish; last_recipe[c] = b.recipe
        module_ready[m] = finish
        lot_remaining[lot.id] -= 1
        if lot_remaining[lot.id] == 0:
            module_lot[m] = None
        rows.append({"sequence": seq, "lot": lot.id, "bundle": w, "chamber": c,
                    "recipe": b.recipe, "quantity": b.quantity, "setup": setup,
                    "start_time": start, "process_start": process_start,
                    "finish_time": finish})
    return rows
