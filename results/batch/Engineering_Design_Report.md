# Industrial Reactor Digital Twin & Process Scale-Up Datasheet
**Generated:** 2026-12-03 00:13 | **Operating Mode:** `BATCH` | **Run ID:** `batch-reactor`

---

## 1. Batch Equilibrium Isotherm & Kinetic Characterization
| Batch Adsorption Metric | Value | Unit |
| :--- | :--- | :--- |
| Langmuir Monolayer Capacity (q<sub>max</sub> / K<sub>L</sub>) | 2.06 mg/g / 0.0901 (R<sup>2</sup>=0.9981) | L/mg |
| Freundlich Constants (K<sub>F</sub> / n) | 0.433 / 3.00 (R<sup>2</sup>=0.9369) | - |
| Pseudo-First-Order Kinetics (q<sub>e,1</sub> / k<sub>1</sub>) | 1.63 mg/g / 0.0643 (R<sup>2</sup>=0.9831) | 1/min |
| Pseudo-Second-Order Kinetics (q<sub>e,2</sub> / k<sub>2</sub>) | 1.84 mg/g / 0.0454 (R<sup>2</sup>=0.9990) | g/(mg*min) |

![Batch Isotherm & Kinetic Fit](results/batch-reactor/batch_isotherms_kinetics.png)

## 2. Industrial Plant Scale-Up & OPEX Sizing
| Commercial Plant Specification | Value | Unit |
| :--- | :--- | :--- |
| Target Industrial Flow Rate (Q<sub>plant</sub>) | 10.0 | m<sup>3</sup>/h |
| Commercial Vessel Diameter (D<sub>plant</sub>) | 2.67 | m |
| Commercial Active Height (Z<sub>plant</sub>) | 3.20 | m |
| Commercial Slurry Tank Volume (V<sub>tank</sub>) | 17.92 | m<sup>3</sup> |
| Required Adsorbent Dosage (90% Removal) | 70.4 g/m<sup>3</sup> (0.70 kg/h) | kg/h |
| Agitated Batch Contact Time (t<sub>90%</sub>) | 107.5 | min |
| Hydraulic / Sparging Power | 2.688 | kW |
| Estimated Annual Power OPEX | 2825.83 | EUR/yr |

## 3. Automated Design Verification & Engineering Diagnostics
| Verification Check | Measured / Target | Engineering Assessment |
| :--- | :--- | :--- |
| [PASS] Langmuir Separation Factor (RL) | RL = 0.182 (0<RL<1) | Favorable adsorption |
| [INFO] Dominant Batch Kinetics | R2 = 0.9990 | Chemisorption (PSO) |
