# Updated notes for slides 11–12

These replace the earlier slide 12 explanation of overlapping curves and logarithmic axes.

Slide 11 now lists compute bore ranges by rack group, the open C18 path, and the approximately 1.44 mm switch bores. These are model-calculated dimensions, not validated manufacturing tolerances.

Slide 12, left: x is total rack flow; y is actual pump electricity in watts. Each curve holds its own physical bores fixed. Dotted curves have insufficient cooling. Dots are the minimum thermal operating flows: no orifices 114.1 L/min and 229 W; optimized fixed 94.9 L/min and 187 W. Adding orifices raises resistance at the SAME total flow, so the green curve can lie above blue. The benefit comes from needing LESS flow to meet the SAME temperature limits. Compare the dots, not the curves at equal flow.

Slide 12, right: change one branch's opening area by −25% or +25%, hold all other areas fixed, then recalculate the minimum total flow that restores cooling. The four bars summarize all 27 individually tested branches. Labels give the smallest and largest extra pumping requirement within each tray class. Compute area −25% costs 1.6–9.3% extra pump power. Switch area −25% costs 133.6–133.8%, because the small switch opening starves that tray and forces higher total flow. Increasing area by 25% has little effect: 0–0.06% compute, 0.19–0.20% switch. These thermal-restoration cases may exceed the assumed pump envelope and are sensitivity results, not recommended operating points. Area change is not diameter change; diameter scales with the square root of area. The no-plate C18 opening is capped at full pipe bore.

Takeaway: sizing should allocate adequate cooling with minimum total pump power. Smaller openings are not inherently more efficient, and this optimum is much more sensitive to undersizing than to modest oversizing in the tested cases.
