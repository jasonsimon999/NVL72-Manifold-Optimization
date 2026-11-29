"""Physical fixed-orifice reference reused unchanged across transient events."""
from ..config import load_config


def optimized_reference(root):
    c=load_config(root/'config/optimized_example.yaml')
    c['name']='Fixed reference: 1.44 mm switch orifices; no compute orifices'
    c['balancing_mode']='resistance'
    c['branches']['compute']['restriction_K']=0.
    c['branches']['compute']['orifice_diameter_m']=None
    c['branches']['switch']['restriction_K']=0.
    c['branches']['switch']['orifice_diameter_m']=.00144
    # Explicit physical bores: no equivalent-resistance sizing or per-event redesign.
    c['branches']['overrides']={}
    return c
