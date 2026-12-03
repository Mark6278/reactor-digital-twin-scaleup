# Industrial Reactor Digital Twin & Process Scale-Up Engine

An end-to-end, modular **3D CAD/CFD (OpenFOAM 14) + Chemical Reaction Engineering + Industrial Plant Scale-Up** pipeline supporting three core reactor configurations via a unified CLI (`./run.sh`).

---

### 🧪 Chemical Reaction Engineering (CRE) Integration in Reports

Every generated `Engineering_Design_Report.pdf` integrates fundamental Chemical Reaction Engineering (CRE) metrics calculated directly from experimental data:

* **Adsorption Isotherm Equilibria (Sorption Thermodynamics):** Automated regression of Langmuir and Freundlich models to define monolayer capacities ($q_{max}$), separation factors ($R_L$), and intensity parameters ($n$), quantifying the thermodynamic affinity between phase components.
  
* **Transient Kinetic Fit & Mechanisms:** Least-squares optimization of Pseudo-First-Order (PFO) and Pseudo-Second-Order (PSO) rate laws, plotting the kinetic approach to equilibrium to distinguish between diffusion-limited transport and activation-energy-controlled chemisorption.
  
* **Non-Ideal Reactor Hydrodynamics (RTD Tracking):** Analysis of continuous tracer inputs using the Tanks-in-Series (TIS) model to extract the dimensionless variance ($\sigma_\theta^2$), the dispersion Peclet number ($Pe$), and the active macro-mixing volume fraction vs. stagnant fluid dead-zones ($V_{\text{dead}}$).


## 🚀 Environment Verification & Quick Check

Before launching the simulations, ensure all system requirements and Python dependencies are properly mapped:

```bash
# 1. Install Python core libraries
pip install -r requirements.txt

# 2. Check OpenFOAM 14 installation and availability
blockMesh -help
snappyHexMesh -help
simpleFoam -help
foamToVTK -help
```

---

## 📊 3D Hydrodynamic & Concentration Field Visualizations

The digital twin pipeline automatically extracts boundary-fitted subsets (`-cellSet`) and maps structural variables (Velocity, Pressure, and Species Transport) inside ParaView:

| 3D Boundary-Fitted CFD (ParaView) | Industrial Plant Scale-Up Engineering & Adsorption Kinetics + Modeling |
| :---: | :---: |
| ![Fixed-Bed CFD](results/fixed_bed/fixed_bed_cfd.png) | ![Fixed-Bed breakthrough & BDST](results/fixed_bed/breakthrough_models_fit.png) |
| *A. Fixed-Bed Porous Plug-Flow Field* | *B. Fixed-Bed chemical adsorption* |
| ![Batch CFD](results/batch/batch_cfd.png) | ![Batch isotherms](results/batch/batch_isotherms_kinetics.png) |
| *C. Baffled Tank Multi-Impeller Mixing* | *D. Batch Sorption Kinetic Fit* |
| ![Bubble Column CFD](results/bubble/bubble_column_cfd.png) | ![Bubble Scaleup](results/bubble/scaleup_optimization.png) |
| *E. Euler-Lagrange Gas Plume Dispersal* | *F. Bubble Column Tower Sizing & OPEX* |


###  Multi-Run Reactor Comparison (`--compare`)
Compare performance, hydrodynamics, and scale-up OPEX across saved runs (generates a Markdown summary, multi-panel bar chart, and single-page landscape PDF inside `results_comparaison/`):
```bash
# Compare all saved runs using default metrics
./run.sh --compare

# Compare specific runs and custom metrics (including porosity, Q-gas, or any report key)
./run.sh --compare --ids fb_downflow batch_reactor bubble_column --metrics porosity Q-gas C0 EBCT dP OPEX
```

---

## 📁 Repository Architecture

```text
reactor-digital-twin-scaleup/
├── run.sh                          # Unified CLI entrypoint (--mode fixed-bed | batch | bubble-column)
├── requirements.txt                # Fixed python dependency tree
├── cad_cfd/
│   ├── fixed_bed/                  # Porous bed CFD, 3D breakthrough & scalarTransport solver
│   ├── batch/                      # Baffled tank + dual étaged PBT MRF k-ε simpleFoam engine
│   └── bubble_column/              # Two-phase Euler-Lagrange multiphase solver with perforated sparger plate
├── process_scaleup/                # Sorption kinetics (Thomas, PSO), RTD variance, and sizing subroutines
├── reporting/                      # Automated Markdown & FPDF Engineering Design Report generator
└── results/                        # Extracted VTK time-steps, validation plots, and engineering PDFs
└── results_comparison/            # Multi-run comparison tables (MD), landscape PDFs, and charts


```

## 📊 Required Formats for Experimental Data

The scale-up and reaction engineering engines expect specific structures inside your Excel (.xlsx) files. Sample templates are available in the `data/` directory.

### 1. Fixed-Bed Breakthrough Data (`--mode fixed-bed`)
* **File Flag:** `--excel data/sample_breakthrough.xlsx`
* **Sheet Name:** Must contain a sheet named `Breakthrough` (or be the first sheet).
* **Columns Required:**
  * `Time (min)`: Elapsed time from the start of the continuous run.
  * `C/C0`: Normalized concentration ratio (dimensionless, values ranging from `0.0` to `1.0`).

| Time (min) | C/C0 |
| :--- | :--- |
| 0.0 | 0.00 |
| 10.0 | 0.02 |
| ... | ... |

---

### 2. Batch Isotherm & Kinetics Data (`--mode batch`)
* **File Flag:** `--batch-excel data/sample_batch.xlsx`
* **Sheet 1 Name:** `Isotherm`
  * `Ce (mg/L)`: Equilibrium liquid-phase concentration.
  * `qe (mg/g)`: Corresponding solid-phase adsorption capacity.
* **Sheet 2 Name:** `Kinetics`
  * `Time (min)`: Contact time during the batch test.
  * `qt (mg/g)`: Solid-phase capacity at that specific time.

| Isotherm: Ce (mg/L) | Isotherm: qe (mg/g) | | Kinetics: Time (min) | Kinetics: qt (mg/g) |
| :--- | :--- | :--- | :--- | :--- |
| 1.2 | 0.35 | | 0.0 | 0.00 |
| 5.4 | 0.82 | | 5.0 | 0.56 |

---

### 3. Residence Time Distribution Data (RTD Tracker)
* **File Flag:** `--rtd-excel data/sample_rtd.xlsx`
* **Sheet Name:** Must contain a sheet named `RTD`.
* **Columns Required:**
  * `Time (min)`: Sampling time intervals.
  * `C (mg/L)`: Exit tracer concentration profile (Pulse or Step injection).

| Time (min) | C (mg/L) |
| :--- | :--- |
| 0.0 | 0.00 |
| 2.0 | 14.50 |
| ... | ... |

---

## ⚙️ Unified CLI Sizing Examples

### 1. Fixed-Bed Sizing Run (Downflow Adsorption)
```bash
./run.sh --mode fixed-bed --flow-direction downflow --D 0.03 --H 0.40 --Z 0.20 --dp 0.8 --id fb_downflow
```

### 2. Optimized Tank Run (Dual Axial Mixing + Kinetics)
```bash
./run.sh --mode batch --D 0.15 --H 0.20 --rpm 300 --impeller-ratio 0.35 --clearance-ratio 0.25 --id batch_reactor
```

### 3. Bubble-Column Multiphase Sizing
```bash
./run.sh --mode bubble-column --D 0.05 --H 0.40 --H-liquid 0.25 --Q-gas 600 --id bubble_column
```
