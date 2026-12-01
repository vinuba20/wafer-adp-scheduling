
from .models import Bundle

def split_lot_into_bundles(lot_id, process_step, release_time, recipe_quantities, beta):
    """Create wafer bundles from {recipe: wafer_count}; each bundle has at most beta wafers."""
    if beta <= 0:
        raise ValueError("beta must be positive")
    bundles=[]
    for recipe, quantity in recipe_quantities.items():
        if quantity < 0:
            raise ValueError("wafer quantity cannot be negative")
        left=int(quantity); index=1
        while left:
            q=min(beta,left)
            bundles.append(Bundle(
                id=f"{lot_id}_{recipe}_B{index}", lot_id=lot_id,
                process_step=process_step, recipe=recipe, quantity=q,
                release_time=float(release_time)))
            left-=q; index+=1
    return bundles
