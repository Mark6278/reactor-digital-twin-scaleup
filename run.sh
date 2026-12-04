#!/usr/bin/env bash
set -e
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export PYTHONPATH="$ROOT:$PYTHONPATH"

show_help() {
    cat << 'HELP'
================================================================================
  Industrial Reactor Digital Twin & Process Scale-Up Engine (OpenFOAM 14)
================================================================================
Usage:
  ./run.sh --mode [fixed-bed | batch | bubble-column] [OPTIONS]
  ./run.sh --compare [--ids <id1 id2 ...>] [--metrics <m1 m2 ...>] [--out-dir <path>]

Modes:
  fixed-bed       3D Darcy-Forchheimer packed bed CFD + Breakthrough + RTD + Scale-up
  batch           3D Dual-PBT MRF k-epsilon CFD + Isotherms/Kinetics + Scale-up
  bubble-column   3D Two-Phase Euler-Lagrange 8-Hole Sparger CFD + kLa + RTD + Scale-up
  --compare       Compare saved runs & generate PDF, Markdown, and comparison charts

--------------------------------------------------------------------------------
1. FIXED-BED MODE OPTIONS (--mode fixed-bed)
--------------------------------------------------------------------------------
  --D <float>               Column internal diameter [m]               (default: 0.03)
  --H <float>               Total column height [m]                    (default: 0.40)
  --Z <float>               Packed bed height [m]                      (default: 0.20)
  --dp <float>              Adsorbent particle diameter [mm]           (default: 0.8)
  --porosity <float>        Bed void fraction [-]                      (default: 0.40)
  --mass <float>            Adsorbent mass [g]                         (default: 70.0)
  --Q <float>               Liquid flow rate [mL/min]                  (default: 50.0)
  --C0 <float>              Inlet contaminant concentration [mg/L]     (default: 50.0)
  --flow-direction <str>    upflow (bottom->top) | downflow (top->bottom) (default: downflow)
  --excel <path>            Breakthrough data Excel file               (default: data/sample_breakthrough.xlsx)
  --rtd-excel <path>        Tracer RTD Excel file ("none" to disable)  (default: data/sample_rtd.xlsx)
  --end-time <int>          SIMPLE solver total iterations             (default: 600)

--------------------------------------------------------------------------------
2. BATCH STIRRED-TANK MODE OPTIONS (--mode batch)
--------------------------------------------------------------------------------
  --D <float>               Tank internal diameter [m]                 (default: 0.15)
  --H <float>               Liquid fill height [m]                     (default: 0.20)
  --rpm <float>             Dual-PBT turbine agitation speed [RPM]     (default: 300.0)
  --impeller-ratio <float>  Impeller-to-tank diameter ratio (D_imp/D)  (default: 0.35)
  --clearance-ratio <float> Bottom clearance-to-height ratio (C_imp/H) (default: 0.25)
  --C0 <float>              Initial pollutant concentration [mg/L]     (default: 50.0)
  --target-removal <float>  Target removal efficiency [%]              (default: 90.0)
  --batch-excel <path>      Batch isotherm & kinetics Excel file       (default: data/sample_batch.xlsx)
  --Q <float>               Optional continuous flow rate [mL/min]     (default: 0.0)
  --rtd-excel <path>        Optional tracer RTD Excel (when --Q > 0)   (default: None)
  --end-time <int>          SIMPLE solver total iterations             (default: 600)

--------------------------------------------------------------------------------
3. BUBBLE-COLUMN MODE OPTIONS (--mode bubble-column)
--------------------------------------------------------------------------------
  --D <float>               Column internal diameter [m]               (default: 0.05)
  --H <float>               Total column height [m]                    (default: 0.40)
  --H-liquid <float>        Static liquid pool height [m]              (default: 0.25)
  --Q <float>               Liquid feed flow rate [mL/min]             (default: 150.0)
  --Q-gas <float>           Gas sparging flow rate [mL/min]            (default: 300.0)
  --bubble-mm <float>       Optional Sauter bubble diameter d32 [mm]   (default: auto)
  --high-res-sparger        Use fine 18x18x48 (level 3) sparger mesh   (default: fast 15x15x40)
  --rtd-excel <path>        Optional liquid tracer RTD Excel file      (default: None)
  --end-time <float>        Transient Euler-Lagrange end time [s]      (default: 1.2)

--------------------------------------------------------------------------------
4. COMPARISON OPTIONS (--compare)
--------------------------------------------------------------------------------
  --ids <id1 id2 ...>       Specific run IDs inside results/           (default: all runs)
  --metrics <m1 m2 ...>     Metrics to compare (e.g. porosity Q-gas C0, or 'all')
  --out-dir <path>          Output folder for comparison report        (default: auto)

--------------------------------------------------------------------------------
5. SHARED INDUSTRIAL SCALE-UP & SYSTEM OPTIONS (ALL SIMULATION MODES)
--------------------------------------------------------------------------------
  --Q-plant <float>         Target industrial flow rate [m3/h]         (default: 10.0)
  --temp-C <float>          Operating fluid temperature [deg C]        (default: 20.0 / 25.0)
  --elec-cost <float>       Electricity unit tariff [currency/kWh]     (default: 0.12)
  --currency <str>          Currency code (EUR, USD, DZD, etc.)        (default: EUR)
  --skip-cfd                Skip OpenFOAM 3D CFD & run scale-up only
  --id <str>                Output folder name inside results/         (default: <mode>_run)
  -h, --help                Show this complete help message and exit
================================================================================
HELP
}

MODE="fixed-bed"
COMPARE=false
ARGS=()
while [[ $# -gt 0 ]]; do
    case "$1" in
        -h|--help) show_help; exit 0 ;;
        --mode)    MODE="$2"; shift 2 ;;
        --compare) COMPARE=true; shift ;;
        *)         ARGS+=("$1"); shift ;;
    esac
done

if [[ "$COMPARE" == true ]]; then
    exec python3 "$ROOT/reporting/compare_runs.py" "${ARGS[@]}"
fi

case "$MODE" in
    fixed-bed)     exec python3 "$ROOT/cad_cfd/fixed_bed/process.py" "${ARGS[@]}" ;;
    batch)         exec python3 "$ROOT/cad_cfd/batch/process.py" "${ARGS[@]}" ;;
    bubble-column) exec python3 "$ROOT/cad_cfd/bubble_column/process.py" "${ARGS[@]}" ;;
    *) echo "[ERROR] Unknown mode: '$MODE'"; show_help; exit 1 ;;
esac
