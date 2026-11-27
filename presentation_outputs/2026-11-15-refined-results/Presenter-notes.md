# Revised slides 10–13: presentation notes

These results use the actual repository’s 27-branch hydraulic solver and the steady equilibrium of its dynamic thermal model. They are a separate presentation study, not a default website run. The website and its physics were not edited.

## Slide 10 — what the equipment represents
The pump sends coolant through a supply header, 27 parallel tray branches, and a return header. Each branch has tubing, quick disconnects, cold plates, and an optional orifice. Changing orifice area changes resistance; changing total rack flow changes pump duty. The schematic groups trays into three sets of nine only to make it readable.

## Slide 11 — changing rack flow
More flow cools better but consumes more pump power. For each set of fixed bores, reduce flow until the hottest equivalent solid node just reaches 80°C. The reference needs 98.805 L/min and 196.538 W; the resized case needs 95.828 L/min and 190.166 W. Divide by 115.56 kW of IT-equivalent load to get 1.700745 and 1.645600 W/kW. This is a 3.24% reduction; the 10% target is 1.530671 W/kW and is not reached.

Dots mark thermal-limit points, not robust operating setpoints: they have no safety margin. Dotted sections violate the thermal or assumed pump limit. The literature line is 11 W / 0.810 kW = 13.58 W/kW from Hnayno et al., Table 10. It describes different hardware and is context, not an apples-to-apples NVL72 comparison.

## Slide 12 — changing all orifice areas
The left plot shows selected curves from 198 combinations of compute and switch areas. The right plot perturbs each of the 27 tray areas independently; all other areas stay at reference. Flow is re-minimized for every candidate. This covers every area variable but is not a global search over all 27 dimensions simultaneously.

For the joint sweep, the best sampled setting has compute branches fully open and switch areas 1.70 mm² (1.47 mm bore). Making switch openings too small starves switches; making them too large diverts excess flow from compute trays. The curve therefore has a minimum. Some sensitivity points are mathematically thermally feasible but exceed the pump/flow envelope.

## Slide 13 — what the results mean
The reference is already reasonably balanced, so steady full-load gains are small. Restricting switches more increases resistance at the same total flow; the improvement comes from being able to reduce total flow. The compute trays still determine the required pump head. A re-sized fixed plate could achieve this steady result; this does not establish a benefit from active actuators.

Best-point checks: head 71.440 kPa; pump envelope about 131.3 kPa at this flow; maximum outlet temperature 64.045°C; maximum solid-node temperature 80.000°C. The individual thermal minimum-flow sum is 95.068 L/min, close to the calculated 95.828 L/min. The difference reflects imperfect flow allocation with one size per tray class and distributed headers. Hydraulic pressure closure is below 0.0021 Pa and relative mass error below 1.6×10^-15. Reconstructed heat removal matches the 115.56 kW input. These numerical checks do not validate assumed hardware properties.

## A simpler way to present the flow diagram
Keep the seven numbered boxes so every appendix slide still has a matching box. Explain them in only three stages:

1. **Resistance (A.1–A.3):** opening area + geometry + coolant properties → pressure loss as a function of flow.
2. **Flow distribution (A.4):** enforce the same pressure difference across every complete path and make branch flows sum to rack flow.
3. **Performance and choice (A.5–A.7):** calculate temperatures and pump electricity, reject hot designs, select the lowest J among tested candidates.

For the audience, emphasize just four relationships:

- Continuity: sum(m_i) = rho_in q_r.
- Pressure balance: Delta p = supply loss_i + branch loss_i + return loss_i, for every tray.
- Thermal screen: T_i = T_in + Q_i/(m_i cp) + R_i Q_i.
- Pump/goal: Ppump = Delta p q_r / eta; J = Ppump / IT_kW.

The full permanent-orifice-loss and friction equations belong in A.1/A.2. They are needed for accuracy but do not need to be narrated symbol by symbol. Use a single full-load scenario (s=1, w=1) when explaining these results; scenario-weighted notation in A.7 generalizes it to multiple loads.

## Scope and submission items
- B.1/B.2 now describe the 27-tray calculation, and the 80°C reference is identified as a project assumption.
- The slide titled “Earlier Three-Tray Checks” preserves the previous assignment’s student-authored checks. Each member must replace their own entry with a check they actually performed on the revised calculation. The automated checks above are available as evidence, not claims of student participation.
- The existing tasks/time slide is unchanged; each member should update it to reflect actual work and time for this assignment.
- The frozen property approximation and R values must be calibrated before treating these results as hardware predictions. Active-valve overhead, finite response, facility/HX power, workload schedules, and reliability require separate analysis.

## Reproduction
From the repository root, run `.venv/bin/python presentation_outputs/2026-11-15-refined-results/study.py`; it imports the repository without changing it and writes results.json into the study folder. Run the same command with `plots.py` to regenerate the graphs.

Reference: Hnayno et al. (2023), Case Studies in Thermal Engineering 45, 102925. https://doi.org/10.1016/j.csite.2023.102925
