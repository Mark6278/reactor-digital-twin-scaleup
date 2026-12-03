# Industrial Reactor Digital Twin & Process Scale-Up Datasheet
**Generated:** 2026-12-02 23:45 | **Operating Mode:** `FIXED-BED` | **Run ID:** `fixed_bed`

---

## 1. Reactor Geometry & Hydrodynamic Operating Conditions
| Parameter | Value | Unit |
| :--- | :--- | :--- |
| Column Internal Diameter (D) | 3.00 | cm |
| Total Column Height (H) | 40.00 | cm |
| Active Bed / Liquid Height (Z) | 20.00 | cm |
| Active Volume (V) | 141.37 | mL |
| Packed Bulk Density (ρ<sub>bulk</sub>) | 495.1 | kg/m<sup>3</sup> |
| Bed Void Fraction / Porosity (ε) | 0.400 | - |
| Volumetric Flow Rate (Q) | 50.00 | mL/min |
| Empty Bed Contact Time (EBCT / τ) | 2.83 | min |
| Inlet Nozzle Velocity (U<sub>inlet</sub>) | 0.02947 | m/s |
| Superficial Velocity (U<sub>0</sub>) | 0.001179 | m/s |
| Interstitial Pore Velocity (U<sub>i</sub>) | 0.002947 | m/s |
| Particle Reynolds Number (Re<sub>p</sub>) | 0.940 | - |
| Operating Fluid Temperature (T) | 20.0 | °C |

## 2. 3D OpenFOAM CFD vs. Analytical Ergun Validation
| Metric | Value | Unit |
| :--- | :--- | :--- |
| OpenFOAM Simulated Pressure Drop (ΔP<sub>CFD</sub>) | 225.32 | Pa |
| Analytical Ergun Pressure Drop (ΔP<sub>Ergun</sub>) | 317.08 | Pa |
| Relative Deviation | 28.94 | % |

## 3. Fixed-Bed Breakthrough & Kinetic Model Parameters
| Design / Kinetic Metric | Value | Unit |
| :--- | :--- | :--- |
| Breakthrough Time (t<sub>b</sub> at 5% C/C<sub>0</sub>) | 80.23 | min |
| Exhaustion Time (t<sub>e</sub> at 95% C/C<sub>0</sub>) | 212.24 | min |
| Breakthrough Volume (V<sub>b</sub>) | 4011.5 | mL |
| Exhaustion Volume (V<sub>e</sub>) | 10612.0 | mL |
| Breakthrough Capacity (Q<sub>b</sub>) | 2.82 | mg/g |
| Equilibrium Capacity (Q<sub>e,exp</sub> / Q<sub>e,Thomas</sub>) | 5.21 / 5.22 | mg/g |
| Mass Transfer Zone (MTZ) | 12.44 | cm |
| BDST Critical Bed Depth (Z<sub>0</sub>) | 9.03 | cm |
| Bed Utilization Efficiency | 54.1 | % |
| Column Removal Efficiency (R%) | 48.6 | % |
| Breakthrough Removal Efficiency (R<sub>b</sub>% up to t<sub>b</sub>) | 98.6 | % |
| Thomas Rate Constant (k<sub>Th</sub>) | 0.89219 (R<sup>2</sup>=0.9992) | mL/(mg*min) |
| Yoon-Nelson Rate Constant (k<sub>YN</sub> / τ) | 0.04461 / 146.2 min (R<sup>2</sup>=0.9992) | 1/min |
| Bohart-Adams Capacity (N<sub>0</sub> / k<sub>BA</sub>) | 2586.0 mg/L / 8.92e-04 (R<sup>2</sup>=0.9992) | L/(mg*min) |

![Breakthrough Kinetic Curve](results/fixed_bed/breakthrough_models_fit.png)

## 4. Industrial Plant Scale-Up & OPEX Sizing
| Commercial Plant Specification | Value | Unit |
| :--- | :--- | :--- |
| Target Industrial Flow Rate (Q<sub>plant</sub>) | 10.0 | m<sup>3</sup>/h |
| Commercial Vessel Diameter (D<sub>plant</sub>) | 0.74 | m |
| Commercial Active Height (Z<sub>plant</sub>) | 1.11 | m |
| Required Media Inventory | 233.3 | kg |
| Continuous Breakthrough Service Cycle | 1.32 | hours |
| Full Saturation Cycle | 2.44 | hours |
| Continuous Lead-Lag Vessel Train | 3 parallel vessels (2h regen) | units |
| Industrial Pressure Drop (ΔP / Gradient) | 10.47 kPa (9.47 kPa/m) | kPa |
| Hydraulic / Sparging Power | 0.039 | kW |
| Estimated Annual Power OPEX | 40.76 | EUR/yr |

## 5. Automated Design Verification & Engineering Diagnostics
| Verification Check | Measured / Target | Engineering Assessment |
| :--- | :--- | :--- |
| [PASS] Column-to-Particle Ratio (D/d<sub>p</sub>) | 37.5 (>=15) | Low wall channeling |
| [PASS] Commercial Pressure Gradient | 9.47 kPa/m | Safe hydraulic limit |
| [OPT] Recommended Aspect Ratio | Ratio = 1.5 (D=0.74m) | Z=1.11m (9.47 kPa/m) |

![Scale-Up Optimization Trade-Off](results/fixed_bed/scaleup_optimization.png)
