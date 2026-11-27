# Results and analysis package — November 16, 2026

This guide supersedes the earlier descriptions of slides 11–12. The edited working deck currently contains the four results/analysis slides below, followed by the existing B.1–B.3 appendix slides. The website and physics code were not modified.

## Results 1: Design-variable effects

Graph A compares no plates with individually sized fixed plates. Each curve holds its own bores constant and varies total rack flow. Dots identify the minimum flow satisfying equivalent-solid ≤80°C and coolant-outlet ≤65°C. Dotted portions fail cooling. Compare the dots, not equal-flow points: added restrictions cost power at equal flow, but permit lower flow through better allocation. The target is J≤1.782672 W/kW, 10% below the no-plate reference. The green band is the target-achieving flow interval with optimized bores.

Graph B consists of compute and switch panels. Every tray opening is varied separately, with all other openings held fixed; total flow is re-minimized to restore cooling. Many curves overlap. The plots show the local 0.70–1.30 area ratio range. Area ratio is not diameter ratio. Missing lower-area points have no thermal solution at or below130 L/min; red crosses identify pump-envelope failures. The analysis table extends beyond the plotted local range. Low J is desirable only when the constraints pass.

## Results 2: Selected design

The editable table gives every bore in millimeters. Open C18 has no plate; do not interpret open as a zero-diameter opening. Three decimal places describe calculated values, not manufacturing tolerance or calibrated accuracy. The metric table uses each design's own minimum thermal flow. The small figures come from the model's exported tray data: coolant outlet temperature and branch supply-to-return differential pressure. The pressure plot is not orifice-only loss or total rack head. Switch trays are shaded.

## Analysis 1: Target-achieving ranges

All reported ranges require J≤1.782672 W/kW, equivalent solid≤80°C, coolant outlet≤65°C, total flow≤130 L/min, and the assumed pump envelope. Optional HX/chip screens are excluded and remain failed. These are conditional sizing ranges, not fully qualified operating ranges.

- Optimized bores fixed: rack flow94.898505–97.970411 L/min.
- All nine switch bores varied together, compute bores fixed, flow re-minimized: common switch bore1.418669–2.353678 mm.
- Per-tray table: ONE bore changes, the other26 stay fixed, and flow is re-minimized. The upper endpoint8 mm for compute or6 mm for switch means no plate.

The individual switch intervals extend to an open branch because opening only one of nine switch paths has a smaller energy effect than opening all nine. Do not combine these individual intervals as simultaneous manufacturing tolerances. Numerical intervals have no uncertainty or safety-margin allowance. Displayed lower bore limits are rounded upward and common upper limits downward to stay within computed bounds.

## Analysis 2: Simpler manufacturing

Removing the17 compute plates while retaining all9 sized switch plates changes minimum flow from94.8985 to95.3674 L/min and pump power from187.38995 to188.35076 W. This simpler design is not reoptimized. It retains17.71% savings versus no plates, compared with18.13% for the individual solution. Its0.96081 W penalty is8.41669 kWh/year if this full-load condition persists24/7.

Manufacturing claims are conditional on using separate inserts. Plate count falls26→9, a65.4% reduction;17 make/deburr/inspect/install sequences are avoided. That percentage is NOT a measured reduction in total manifold cost or total production time. Integrated machined restrictions would save operations rather than separate parts. Rounded calculated dimensions are not necessarily distinct production SKUs; standardization should be separately validated.

Let c be direct non-labor cost per plate, t aggregate variable labor minutes per plate, r labor cost/hour, and N rack quantity. Avoided variable cost/rack is17c+17rt/60; avoided time is17t minutes. For N racks, multiply both by N, then add any separately quoted one-time setup/tooling savings to cost. Do not include labor in c and count it again. Actual dollars and minutes need supplier quotes/process measurements; none are invented. Annual energy penalty cost is8.41669 times the electricity price per kWh under the stated duty assumption.

## Reproduction

- `range_study.py`: individual-area sweeps and target-boundary solves.
- `common_bore_check.py`: all-switch common-bore interval.
- `verify_ranges.py`: independent interior/end-point sampling of all27 individual intervals.
- `results_package_plots.py`: graphs from solver outputs.
- `fixed_sizing/ranges.json`, `common_bore_range.json`, `range_interval_verification.json`: numerical evidence.
- `fixed_sizing/no_compute_plates_check.json`: simultaneous removal of compute plates.

All plate designs remain subject to uncalibrated component losses/Cd, assumed thermal resistance, zero thermal margin at minimum flow, and unresolved optional HX/chip screens.
