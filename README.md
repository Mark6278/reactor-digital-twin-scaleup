# Industrial Reactor Digital Twin & Process Scale-Up Engine

[![Python 3.10+](https://shields.io)](https://python.org)
[![OpenFOAM v14](https://shields.io)](https://openfoam.org)
[![License: MIT](https://shields.io)](https://opensource.org)
[![Platform: Linux | WSL2](https://shields.io)](https://openfoam.org)



An end-to-end, modular **3D CAD/CFD (OpenFOAM 14) + Chemical Reaction Engineering + Industrial Plant Scale-Up** pipeline supporting fixed-bed, batch, and bubble-column reactors via a unified CLI (`./run.sh`).

---

## 📊 3D Hydrodynamic & Process Modeling Showcase

The digital twin pipeline automatically generates 3D meshes (`snappyHexMesh`), extracts boundary-fitted subsets (`-cellSet`), maps structural fields inside ParaView, and exports automated engineering datasheets:

| 3D Boundary-Fitted CFD (ParaView) | Industrial Scale-Up & Reaction Kinetics |
| :---: | :---: |
| ![Fixed-Bed CFD](results/fixed_bed/fixed_bed_cfd.png) | ![Fixed-Bed Breakthrough & BDST](results/fixed_bed/breakthrough_models_fit.png) |
| *A. Fixed-Bed Porous Plug-Flow Field* | *B. Fixed-Bed Breakthrough & BDST Modeling* |
| ![Batch CFD](results/batch/batch_cfd.png) | ![Batch Isotherms](results/batch/batch_isotherms_kinetics.png) |
| *C. Baffled Tank Multi-Impeller Mixing* | *D. Batch Sorption Isotherms & Kinetic Fit* |
| ![Bubble Column CFD](results/bubble/bubble_column_cfd.png) | ![Bubble Scaleup](results/bubble/scaleup_optimization.png) |
| *E. Two-Phase Euler-Lagrange Gas Plume Dispersal* | *F. Bubble Column Tower Sizing & OPEX* |

---

## 🧪 Chemical Reaction Engineering (CRE) Integration

Every generated `Engineering_Design_Report.pdf` integrates fundamental CRE metrics calculated directly from experimental data:

* **Adsorption Isotherm Equilibria (Sorption Thermodynamics):** Automated regression of Langmuir and Freundlich models to define monolayer capacities $q_{max}$, separation factors $R_L$, and intensity parameters (n), quantifying thermodynamic affinity.
* **Transient Kinetic Fit & Mechanisms:** Least-squares optimization of Pseudo-First-Order (PFO), Pseudo-Second-Order (PSO), Thomas, Yoon–Nelson, and Bohart–Adams column breakthrough models to distinguish between diffusion-limited transport and activation-energy-controlled chemisorption.
* **Non-Ideal Reactor Hydrodynamics (RTD Tracking):** Analysis of continuous tracer inputs using the Tanks-in-Series (TIS) model to extract dimensionless variance $\sigma_\theta^2$, axial dispersion Peclet number (Pe), and active macro-mixing volume fraction vs. stagnant dead-zones $V_{\text{dead}}$.

---

## ⚡ Quickstart & Environment Verification

### 1. Install Dependencies & Check OpenFOAM 14
```bash
# Install Python core libraries
pip install -r requirements.txt

# Verify OpenFOAM 14 installation (Optional if running with --skip-cfd)
blockMesh -help
snappyHexMesh -help
foamRun -help
foamToVTK -help
```

### 2. Unified CLI Sizing Examples

**1. Fixed-Bed Sizing Run (Downflow Adsorption)**
```bash
./run.sh --mode fixed-bed --flow-direction downflow --D 0.03 --H 0.40 --Z 0.20 --dp 0.8 --id fb_downflow
```

**2. Optimized Batch Tank Run (Dual-Staged Axial Mixing + Kinetics)**
```bash
./run.sh --mode batch --D 0.15 --H 0.20 --rpm 300 --impeller-ratio 0.35 --clearance-ratio 0.25 --id batch_reactor
```

**3. Bubble-Column Multiphase Sizing (Euler-Lagrange Plume)**
```bash
./run.sh --mode bubble-column --D 0.05 --H 0.40 --H-liquid 0.25 --Q-gas 600 --id bubble_column
```
*(Tip: Append `--skip-cfd` to any command to bypass 3D OpenFOAM meshing/solving and generate rapid k<sub>L</sub>a, RTD, and CAPEX/OPEX engineering reports in seconds.)*

### 3. Multi-Run Reactor Comparison (`--compare`)
Compare hydrodynamics, mass transfer, and plant OPEX across saved runs (outputs a Markdown summary, multi-panel bar chart, and single-page landscape PDF inside `results_comparison/`):
```bash
# Compare all saved runs using default metrics
./run.sh --compare

# Compare specific runs and custom metrics
./run.sh --compare --ids fb_downflow batch_reactor bubble_column --metrics porosity Q-gas C0 EBCT dP OPEX
```

---

## 📁 Repository Architecture

```text
reactor-digital-twin-scaleup/
├── run.sh                          # Unified CLI entrypoint (--mode fixed-bed | batch | bubble-column)
├── requirements.txt                # Fixed Python dependency tree
├── data/                           # Sample experimental Excel (.xlsx) templates
├── cad_cfd/
│   ├── fixed_bed/                  # Porous bed Darcy-Forchheimer CFD + 3D breakthrough solver
│   ├── batch/                      # Baffled tank + dual-staged 45° PBT MRF k-ε foamRun engine
│   └── bubble_column/              # Two-phase Euler-Lagrange collidingCloud solver with 8-hole sparger
├── process_scaleup/                # Sorption kinetics (Thomas, PSO), RTD variance, kLa, and OPEX subroutines
├── reporting/                      # Automated Markdown & cross-platform FPDF Engineering Design Report generator
├── results/                        # Extracted VTK time-steps, validation plots, and engineering PDFs
└── results_comparison/             # Multi-run comparison tables (MD), landscape PDFs, and charts
```

---

## 📋 Required Formats for Experimental Data

The reaction engineering and scale-up engines expect specific column headers inside your Excel (`.xlsx`) files. Sample templates are provided in `data/` and auto-generated if missing.

### 1. Fixed-Bed Breakthrough Data (`--mode fixed-bed`)
* **File Flag:** `--excel data/sample_breakthrough.xlsx`
* **Sheet Name:** First sheet (default).
* **Required Columns:** `Time_min` (elapsed time in minutes) and `C_mg_L` (effluent concentration in mg/L).

| Time_min | C_mg_L |
| :--- | :--- |
| 0.0 | 0.00 |
| 10.0 | 1.05 |

### 2. Batch Isotherm & Kinetics Data (`--mode batch`)
* **File Flag:** `--batch-excel data/sample_batch.xlsx`
* **Sheet 1 (`Isotherm`):** `Ce_mg_L` (equilibrium liquid concentration in mg/L) and `qe_mg_g` (solid-phase capacity in mg/g).
* **Sheet 2 (`Kinetics`):** `Time_min` (contact time in minutes) and `qt_mg_g` (solid-phase capacity at time $t$ in mg/g).

| Isotherm: Ce_mg_L | Isotherm: qe_mg_g | | Kinetics: Time_min | Kinetics: qt_mg_g |
| :--- | :--- | :--- | :--- | :--- |
| 2.0 | 0.31 | | 0.0 | 0.00 |
| 5.0 | 0.62 | | 5.0 | 0.54 |

### 3. Residence Time Distribution Data (RTD Tracker)
* **File Flag:** `--rtd-excel data/sample_rtd.xlsx`
* **Sheet Name:** `RTD` (or the first sheet).
* **Required Columns:** `Time_min` (sampling intervals in minutes) and `C_tracer` (exit tracer concentration profile).

| Time_min | C_tracer |
| :--- | :--- |
| 0.0 | 0.00 |
| 2.0 | 14.50 |
