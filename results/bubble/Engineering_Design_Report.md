# Industrial Reactor Digital Twin & Process Scale-Up Datasheet
**Generated:** 2026-12-02 16:45 | **Operating Mode:** `BUBBLE-COLUMN` | **Run ID:** `bubble`

---

## 1. Reactor Geometry & Hydrodynamic Operating Conditions
| Parameter | Value | Unit |
| :--- | :--- | :--- |
| Column Internal Diameter (D) | 8.00 | cm |
| Total Column Height (H) | 40.00 | cm |
| Active Bed / Liquid Height (Z) | 35.00 | cm |
| Active Volume (V) | 1759.29 | mL |
| Volumetric Flow Rate (Q) | 200.00 | mL/min |
| Liquid Hydraulic Space Time (τ) | 8.80 | min |
| Inlet Nozzle Velocity (U<sub>inlet</sub>) | 0.00143 | m/s |
| Superficial Velocity (U<sub>0</sub>) | 0.000663 | m/s |
| Operating Fluid Temperature (T) | 25.0 | °C |

## 2. Bubble-Column Multiphase Hydrodynamics & Mass Transfer
| Multiphase Metric | Value | Unit |
| :--- | :--- | :--- |
| Flow Regime Classification | Bubbly (U<sub>0,G</sub>=0.0010) | - |
| Gas Holdup Fraction (ε<sub>g</sub>) | 0.0110 (1.10%) | - |
| Sauter Bubble Size / Area (d<sub>32</sub> / a) | 3.50 mm / 18.8 m<sup>-1</sup> | - |
| Expanded Aerated Height (H<sub>exp</sub>) | 35.39 | cm |
| Volumetric Mass Transfer (k<sub>L</sub>a) | 0.00470 (16.9 h<sup>-1</sup>) | s<sup>-1</sup> |
| Hydrostatic Liquid Head (ΔP<sub>static</sub>) | 3423.5 | Pa |

## 3. Industrial Plant Scale-Up & OPEX Sizing
| Commercial Plant Specification | Value | Unit |
| :--- | :--- | :--- |
| Target Industrial Flow Rate (Q<sub>plant</sub>) | 10.0 | m<sup>3</sup>/h |
| Commercial Vessel Diameter (D<sub>plant</sub>) | 0.78 | m |
| Commercial Active Height (Z<sub>plant</sub>) | 3.10 | m |
| Expanded Aerated Vessel Height (H<sub>exp,plant</sub>) | 3.23 | m |
| Industrial Superficial Velocity (U<sub>0,plant</sub>) | 0.0088 (Bubbly) | m/s |
| Plant Gas Holdup / Mass Transfer (ε<sub>g</sub> / k<sub>L</sub>a) | 0.039 / 42.0 h<sup>-1</sup> | - |
| Industrial Pressure Drop (ΔP / Gradient) | 30.35 kPa (9.78 kPa/m) | kPa |
| Hydraulic / Sparging Power | 0.169 | kW |
| Estimated Annual Power OPEX | 177.23 | EUR/yr |

## 4. Automated Design Verification & Engineering Diagnostics
| Verification Check | Measured / Target | Engineering Assessment |
| :--- | :--- | :--- |
| [PASS] Aerated Freeboard Fill (H<sub>exp</sub>/H) | 88.5% (<=90%) | Safe freeboard (<90%) |
| [PASS] Commercial Pressure Gradient | 9.78 kPa/m | Safe hydraulic limit |
| [OPT] Recommended Aspect Ratio | Ratio = 4.0 (D=0.78m) | Z=3.1m (9.78 kPa/m) |

![Scale-Up Optimization Trade-Off](results/bubble/scaleup_optimization.png)
