# Presenter guide: no orifices versus individually sized fixed orifices

## The main story

The rack has 18 compute and 9 switch trays releasing115.56 kW into coolant. Without balancing plates, switch branches receive more flow than needed. Individually sized fixed plates reduce this excess, allowing adequate cooling at a lower total rack flow. The model predicts18.1% less pump electricity—not18.1% less total rack electricity. This is a steady-state sizing comparison, not active control or a hardware-qualified design.

| Output | No orifices | Optimized fixed |
|---|---:|---:|
| Rack flow |114.07 L/min|94.90 L/min|
| Required pressure |72.24 kPa|71.09 kPa|
| Pump electricity |228.90 W|187.39 W|
| Goal J |1.981 W/kW|1.622 W/kW|
| Maximum equivalent solid temperature |80°C|80°C|
| Maximum coolant outlet temperature |56.8°C|65°C|

Each design uses its own minimum flow satisfying the primary thermal limits. Heat, inlet temperature, coolant, hardware losses, and limits are otherwise identical. Saving=41.51 W. Earlier~3.2% savings used an already-throttled reference and different property treatment; it is not the same comparison.

## Slides1–10: motivation and method

**1 — Title:** Individually sized passive openings remain fixed during operation.

**2 — System:** Supply header → parallel tray paths → return header → heat rejection. The pump overcomes resistance. Our objective counts pump electricity, excluding facility cooling power.

**3 — Problem:** Parallel paths do not automatically divide flow according to cooling need. Easy paths can take excess flow, forcing higher total flow to cool harder paths.

**4–6 — Previous work:** Explain each source's method and remaining gap as written. These references motivate the project; they do not experimentally validate this rack. The13.6 W/kW immersion-cooling literature result has different hardware and system boundaries, so it is context, not a controlled comparison.

**7 — Differentiation:** We jointly model thermal needs and hydraulic losses and size each branch. The revised study compares no balancing plates against individual fixed plates, with all trays connected and constant full heat. No service events or heat spikes are simulated.

**8 — Goal/variables/constraints:** Minimize J=pump W/IT kW. Choose each opening area and total rack flow. Require equivalent solid≤80°C and outlet coolant≤65°C, within the assumed flow/pump envelope. Target at least10% less pumping than no plates: J≤1.783 W/kW. These are project screening assumptions, not NVIDIA limits.

**9 — Flow diagram:** Areas and geometry → resistance → coupled branch flows/common pressure → temperatures and pump power → feasible design choice. Temperature-dependent fluid properties require iteration. Blue ovals are design variables, transparent ovals fixed inputs, red is temperature constraints, and yellow is the selected design/goal. General scenario index s is retained, but here s=1 and weight=1.

**10 — Equipment variables:** Point to headers, branches, plate openings, heat inputs, supply temperature and rack flow. Header internal diameter is not quick-disconnect size. Pressure losses add along a complete path; flows add across parallel branches.

## Slides11–13: explain the graphs

**11 — Actual model branch-flow comparison.** Blue Reference=no plates; orange Selected candidate=individual fixed plates. C=compute and S=switch. Compute flow stays near4.9 L/min per tray; switch flow falls from roughly2.75 to0.706 L/min. The rack therefore needs94.90 rather than114.07 L/min. Lines connect separate tray values: they are not time histories. Saving comes primarily from avoiding switch over-flow while preserving compute cooling.

**12 — Goal versus every design variable.** Left: rack flow on x and pumping metric J on y, with physical bores held fixed along each curve. Dots mark minimum thermally feasible flows. Dotted portions fail temperature or pump screening. The red line is the10% improvement target; gray literature value is context only. The y-axis is logarithmic. Right: each of27 areas is separately changed to75%,100%,125% of its optimized value; other openings stay fixed and minimum thermal flow is recalculated, giving81 solves. Blue=compute, teal=switch; curves overlap. This is sensitivity, not time or uncertainty. Too small an opening starves its path; too large a switch opening permits excess flow. C18's area cannot exceed its full pipe bore.

**13 — Outlet temperatures and bore practicality.** The plot shows coolant outlet temperature, not chip junction temperature. Optimized compute outlets are56.8°C; switches65°C. Less coolant can remove the same heat by warming more. The assumed solid rises are0.004×5800=23.2 K for compute and0.012×1240=14.88 K for switch, giving80°C and79.88°C. Compute plate bores are6.35–7.90 mm; C18 needs no plate. Switch bores are≈1.44 mm. Clipping small bores to1.5,2 or3 mm and re-minimizing flow gives17.7%,13.2%,5.3% savings. These are sensitivities, not complete new optimizations.

## Appendix: intuition behind every calculation box

**14 / A.1 — Orifice resistance:** a=πd²/4 and β=d/D. The displayed pressure-recovery expression converts area, β, density and assumed Cd=0.62 into kₒ, where Δpₒ=kₒṁ². Smaller openings generally increase loss. This kₒ has units Pa/(kg/s)², unlike dimensionless K in Δp=Kρv²/2. No plate explicitly means zero added balancing loss. The equation is not calibration of the actual manufactured component.

**15 / A.2 — Pipe friction:** Re=ρvD/μ determines the flow regime. The friction relationship gives f, then Δp=f(L/D)ρv²/2. More flow, smaller pipe, greater length or roughness generally increases loss. Local coolant properties vary with temperature.

**16 / A.3 — Complete path loss:** Sum supply-header, branch pipe, fittings/QD, cold plate, orifice and return-header losses along each tray's path. Header flows reflect the relevant sum of branch flows. Do not sum parallel branch pressure drops as if they were in series. Every full path shares the same inlet-to-outlet pressure difference when solved.

**17 / A.4 — Network solution:** Enforce Σṁᵢ=ρin q and Δp=lossᵢ for every branch simultaneously. Adjust branch flows/common pressure until all residuals close. An outer iteration updates temperatures and fluid properties, then resolves hydraulics. Inlet density converts reported inlet volumetric flow to total mass flow; losses use local density.

**18 / A.5 — Thermal balance:** ṁᵢ[h(Tout,i)−h(Tin)]=Qᵢ, so Tout,i=h⁻¹[h(Tin)+Qᵢ/ṁᵢ]. Enthalpy h=∫cp(T)dT accounts for varying heat capacity. Add RᵢQᵢ to estimate equivalent solid temperature. Tin+Q/(ṁcp) is only the constant-cp approximation; the revised results use enthalpy. The assumed R and solid-node interpretation are not measured GPU junction behavior.

**19 / A.6 — Pump electricity:** P=Δp q/η. Use Pa, m³/s and η=0.60; L/min÷60,000 gives m³/s. Pa·m³/s=W. Increased flow also increases resistance, so pumping can rise rapidly. The pump curve is an assumed available-pressure envelope, not a measured efficiency map or a certified pump selection.

**20 / A.7 — Select design:** J=P/(WIT/1000), in W/kW. Choose the lowest J among candidates passing the primary constraints and stated flow/pump envelope. The general weighted equation reduces to this ratio for one steady load. “Optimal” is conditional on assumptions/search constraints, not a guaranteed robust manufactured optimum.

**21 / B.1 — Inputs:**18×5.80+9×1.24=115.56 kW; PG25 enters40°C. Headers38 mm; compute branch8 mm ID×1.5 m; switch6 mm ID×1 m. Preserve configured QD/cold-plate/pipe losses. Use the unmodified website's static solver with temperature-dependent coolant properties. The result has26 plates because C18 stays open.

**22 / B.2 — Assumptions:** All trays connected, steady heat, all assigned heat into coolant, supply maintained40°C, fixed assumed solid thermal resistance. Primary optimization has no manufacturing minimum bore and no thermal safety margin. Optional HX and chip-band screens fail and must be resolved before design qualification.

**23 / B.3 — Checks:** Minimum flow is Q/[h(Tout,limit)−h(Tin)]. Compute needs0.083625 kg/s; switch0.012002 kg/s. Counts give1.613275 kg/s=94.8985 L/min. Heat balance recovers115,560 W. Independently,71,086.9×(94.8985/60,000)/0.60=187.390 W, then187.390/115.56=1.62158 W/kW. Mass/energy relative residuals are below1.4×10⁻¹⁶/1.4×10⁻¹⁵; pressure residual below6×10⁻¹¹ Pa. Small residuals prove equation closure, not accurate physical assumptions. Each student should personally reproduce their assigned check before claiming completion.

**24 — Contributions:** Confirm each member's actual tasks/time; these cannot be inferred from numerical results.

## How the fixed bores are optimized

1. Set each maximum allowed outlet to min(80−RQ,65), then derive minimum mass flow from the enthalpy balance.
2. Optimize27 branch flows and common head. Each flow must exceed its thermal minimum and head must exceed each unthrottled path loss. Minimize Δp q/η.
3. Calculate additional resistance per branch: kadded=(head−path loss)/ṁ²; invert the existing loss law for bore. The limiting path requires no plate.
4. Re-run these physical bores through the original static solver to convergence, checking conservation and temperatures.
5. Independently find the no-plate minimum thermal flow, then compare pump power.
6. Sweep rack flow/every branch area and test larger minimum bores.

## Limitations worth saying aloud

Both runs fail optional HX-capacity and chip-junction-band screens. Modeled HX shortfalls are≈0.54 kW without plates and19.87 kW with optimized plates; optional chip upper estimates80.8°C and86.7°C. These are separate from the80°C equivalent-solid constraint. The HX screen is not a measured equipment rating. The slides demonstrate conditional hydraulic/thermal sizing savings, not full-system feasibility.

The1.44 mm switch bore is small relative to a6 mm branch. Modeled orifice velocity≈7.28 m/s and pressure drop≈64.8 kPa warrant component calibration, cleanliness and tolerance checks. They do not alone prove cavitation. A2 mm minimum is a useful practical candidate:13.2% savings remains in the sensitivity. Do not treat the tiny differences between switch bores as credible machining precision without calibration.

## Best graphs to use from the actual model

1. Branch-flow comparison: best explanation of redistribution; used on11.
2. Outlet-temperature comparison: shows cooling tradeoff; used on13. Label coolant, not chip.
3. Pump/flow/head summary: communicates objective directly; beside11's graph.
4. Per-tray bore plot: physical design; available in fixed_sizing/bores.png. No plate must not be confused with zero diameter.
5. Pressure budget: backup explaining where pressure is spent; model exports are in fixed_sizing/model_graphs.
6. Goal-versus-design sweeps: keep12 for the assignment's requirement to change every design variable. One operating-point screenshot cannot replace it.

The default dashboard heat-proportional target-flow error is not the same as this temperature-derived minimum-flow objective; avoid presenting it as the optimization criterion. The flow and temperature plots in the revised deck are actual model plotting exports.

Reproduce with fixed_sizing.py and fixed_plots.py. Full configurations, JSON outputs, per-tray CSVs, sensitivity data and plots are in fixed_sizing/. Website/model physics were not changed for the presentation. These notes supersede the earlier Presenter-notes.md frozen-property comparison.
