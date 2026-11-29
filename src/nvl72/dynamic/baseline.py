"""Freeze the original two-class reference as physical bores before transients."""
from ..config import load_config
from ..solver import solve


def optimized_reference(root):
    c=load_config(root/'config/optimized_example.yaml')
    c['name']='Fixed reference: approximately 1.789 mm switch orifices; no compute orifices'
    c['branches']['compute']['restriction_K']=0.
    c['branches']['switch']['restriction_K']=180e6
    c['balancing_mode']='auto_equivalent'
    # Restore the original full-load resistance-to-bore conversion once.
    # Physical bores remain unchanged throughout each transient workload.
    return solve(c)['fixed_orifice_config']
