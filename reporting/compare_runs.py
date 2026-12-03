import argparse
import glob
import hashlib
import math
import os
import re
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from fpdf import FPDF
from fpdf.enums import XPos, YPos


# Built-in aliases -> (Short Header, Possible Report Keys, Format, Plot in Chart?)
METRIC_CATALOG = {
    "c0": ("C0", ["Inlet Concentration (C0)", "Feed Concentration (C0)", "Initial Concentration (C0)", "Influent Concentration (C0)", "C0"], "{:.2f}", False),
    "q": ("Q (mL/min)", ["Volumetric Flow Rate (Q)", "Liquid Flow Rate (Q)"], "{:.1f}", False),
    "q_gas": ("Q-gas", ["Gas Flow Rate (Q-gas)", "Gas Flow Rate (Qg)", "Volumetric Gas Flow Rate (Qg)", "Gas Volumetric Flow Rate"], "{:.2f}", True),
    "porosity": ("Porosity", ["Bed Porosity (ε)", "Porosity (ε)", "Void Fraction (ε)", "Bed Voidage", "Porosity"], "{:.3f}", True),
    "ebct": ("EBCT/tau", ["Empty Bed Contact Time (EBCT / τ)", "Liquid Hydraulic Space Time (τ)", "Hydraulic Space Time (τ)"], "{:.2f}", True),
    "tb": ("tb (min)", ["Breakthrough Time (tb at 5% C/C0)", "Breakthrough Time (tb)"], "{:.1f}", False),
    "qe": ("Qe (mg/g)", ["Equilibrium Capacity (Qe,exp / Qe,Thomas)", "Equilibrium Capacity (Qe)"], "{:.2f}", False),
    "r": ("R (%)", ["Column Removal Efficiency (R%)", "Removal Efficiency (R%)"], "{:.1f}", False),
    "kla": ("kLa (1/h)", ["Volumetric Mass Transfer (kLa)"], "{:.1f}", True),
    "n": ("N (CSTR)", ["Tanks-in-Series Number (N)"], "{:.2f}", True),
    "plant_d": ("Plant D (m)", ["Commercial Vessel Diameter (Dplant)"], "{:.2f}", False),
    "plant_z": ("Plant Z (m)", ["Commercial Active Height (Zplant)"], "{:.2f}", False),
    "dp": ("Plant dP (kPa)", ["Industrial Pressure Drop (DeltaP / Gradient)", "Pressure Drop (DeltaP)"], "{:.2f}", True),
    "opex": ("Annual OPEX", ["Estimated Annual Power OPEX"], "raw", True),
}

DEFAULT_METRICS = ["c0", "q", "ebct", "tb", "qe", "r", "kla", "n", "plant_d", "plant_z", "dp", "opex"]
PALETTE = ["#1f77b4", "#2ca02c", "#ff7f0e", "#9467bd", "#d62728", "#17becf", "#8c564b", "#e377c2"]


def extract_number(raw_str, key_hint=""):
    if not raw_str:
        return None
    # Special case: kLa often formatted as "0.012 s-1 (43.2 h-1)"
    if "kla" in key_hint.lower():
        m_kla = re.search(r"\(([\d.]+)\s*h-1\)", raw_str)
        if m_kla:
            return float(m_kla.group(1))
    m = re.search(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?", raw_str)
    return float(m.group(0)) if m else None


def parse_report_md(md_path):
    run_id = os.path.basename(os.path.dirname(md_path))
    with open(md_path, encoding="utf-8") as f:
        text = f.read()

    m_mode = re.search(r"\*\*Operating Mode:\*\* `([^`]+)`", text)
    mode = m_mode.group(1) if m_mode else "-"

    raw_metrics = {}
    for line in text.splitlines():
        if line.startswith("|") and not line.startswith("| :---"):
            parts = [p.strip() for p in line.strip("|").split("|")]
            if len(parts) >= 2:
                key = re.sub(r"<[^>]+>", "", parts[0]).strip()
                val_str = re.sub(r"<[^>]+>", "", parts[1]).strip()
                if key and key.lower() not in ("parameter", "metric", "property", "variable"):
                    raw_metrics[key] = val_str

    return {
        "Run_ID": run_id,
        "Mode": mode,
        "raw": raw_metrics,
    }


def resolve_metric_value(run_data, spec):
    raw_map = run_data["raw"]
    norm = spec.strip().lower().replace("-", "_")

    # 1. Check built-in catalog
    if norm in METRIC_CATALOG:
        header, candidate_keys, fmt, _ = METRIC_CATALOG[norm]
        for k in candidate_keys:
            if k in raw_map:
                raw_val = raw_map[k]
                num_val = extract_number(raw_val, k)
                if fmt == "raw":
                    return header, raw_val, num_val
                return header, (fmt.format(num_val) if num_val is not None else raw_val), num_val
        # Fallback: fuzzy match inside raw_map keys
        for rk, rv in raw_map.items():
            if re.search(rf"(?<![a-z0-9/]){re.escape(norm)}(?![a-z0-9])", rk.lower().replace("-", "_")):
                num_val = extract_number(rv, rk)
                if fmt == "raw":
                    return header, rv, num_val
                return header, (fmt.format(num_val) if num_val is not None else rv), num_val
        return header, "-", None

    # 2. Exact match first, then word match (excluding "mass transfer" when querying "mass")
    spec_clean = spec.strip()
    for rk, rv in raw_map.items():
        if spec_clean.lower() == rk.lower():
            num_val = extract_number(rv, rk)
            disp_val = f"{num_val:.3g}" if (num_val is not None and len(rv) > 14) else rv
            return rk, disp_val, num_val

    token_pattern = re.compile(rf"(?<![a-z0-9/]){re.escape(spec_clean)}(?![a-z0-9])", re.IGNORECASE)
    for rk, rv in raw_map.items():
        if spec_clean.lower() == "mass" and "mass transfer" in rk.lower():
            continue
        if token_pattern.search(rk):
            num_val = extract_number(rv, rk)
            disp_val = f"{num_val:.3g}" if (num_val is not None and len(rv) > 14) else rv
            return rk, disp_val, num_val

    return spec, "-", None


def build_out_dir_name(run_ids, max_len=120):
    joined = "_".join(run_ids)
    if len(joined) <= max_len:
        return joined
    short_hash = hashlib.sha1(joined.encode("utf-8")).hexdigest()[:8]
    preview = "_".join(run_ids[:2])[: max_len - 25]
    return f"{preview}_+{len(run_ids)-2}runs_{short_hash}"


def main():
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    results_dir = os.path.join(project_root, "results")

    parser = argparse.ArgumentParser(description="Compare multiple saved reactor digital twin runs")
    parser.add_argument("--ids", nargs="*", default=None, help="Specific run IDs inside results/ (default: all runs)")
    parser.add_argument(
        "--metrics",
        nargs="+",
        default=None,
        help="Metrics to compare (e.g., porosity Q-gas C0 EBCT N dP OPEX, or 'all', or any report key)",
    )
    parser.add_argument("--out-dir", type=str, default=None, help="Output folder for comparison report & chart")
    args = parser.parse_args()

    if args.ids:
        md_files = []
        for rid in args.ids:
            p = os.path.join(results_dir, rid, "Engineering_Design_Report.md")
            if os.path.exists(p):
                md_files.append(p)
            else:
                print(f"[MISSING] {p}")
    else:
        md_files = sorted(glob.glob(os.path.join(results_dir, "*", "Engineering_Design_Report.md")))

    if not md_files:
        print(f"[WARN] No Engineering_Design_Report.md files found inside {results_dir}/*/")
        return

    runs = [parse_report_md(p) for p in md_files]
    ids = [r["Run_ID"] for r in runs]

    # Resolve selected metrics
    if not args.metrics:
        selected_specs = DEFAULT_METRICS
    elif len(args.metrics) == 1 and args.metrics[0].lower() == "all":
        all_keys = []
        for r in runs:
            for k in r["raw"]:
                if k not in all_keys:
                    all_keys.append(k)
        selected_specs = all_keys
    else:
        selected_specs = args.metrics

    # Build resolved table: headers + per-run display strings & numeric values
    headers = ["Run ID", "Mode"]
    col_numeric = {spec: [] for spec in selected_specs}
    table_rows = []

    for idx, r in enumerate(runs):
        row_disp = [r["Run_ID"], r["Mode"]]
        for spec in selected_specs:
            h, disp, num_v = resolve_metric_value(r, spec)
            if idx == 0:
                headers.append(h)
            row_disp.append(disp)
            col_numeric[spec].append(num_v)
        table_rows.append(row_disp)

    # Exclude metrics that are "-" across all compared runs
    keep_idx = [0, 1] + [
        c for c in range(2, len(headers))
        if any(row[c] != "-" for row in table_rows)
    ]
    headers = [headers[c] for c in keep_idx]
    table_rows = [[row[c] for c in keep_idx] for row in table_rows]
    selected_specs = [selected_specs[c - 2] for c in keep_idx if c >= 2]

    if args.out_dir is None:
        folder_name = build_out_dir_name(ids)
        args.out_dir = os.path.join(project_root, "results_comparaison", folder_name)
    os.makedirs(args.out_dir, exist_ok=True)

    # 1. Generate Dynamic Comparison Chart (numeric metrics only, up to 6 subplots)
    plottable = []
    for i, spec in enumerate(selected_specs):
        vals = col_numeric[spec]
        if any(v is not None and v != 0 for v in vals):
            norm = spec.strip().lower().replace("-", "_")
            prefer_plot = METRIC_CATALOG[norm][3] if norm in METRIC_CATALOG else True
            if prefer_plot or args.metrics is not None:
                plottable.append((headers[i + 2], [v if v is not None else 0.0 for v in vals]))
    plottable = plottable[:6]

    chart_path = None
    if plottable:
        n_plots = len(plottable)
        ncols = min(3, n_plots)
        nrows = math.ceil(n_plots / ncols)
        fig, axes = plt.subplots(nrows, ncols, figsize=(11.5, 2.55 * nrows), squeeze=False)
        flat_axes = axes.flat

        for idx, (title, y_vals) in enumerate(plottable):
            ax = flat_axes[idx]
            ax.bar(ids, y_vals, color=PALETTE[idx % len(PALETTE)])
            ax.set_title(title, fontsize=9.5)
            ax.grid(True, axis="y", alpha=0.3)
            ax.tick_params(axis="x", rotation=20, labelsize=8)

        for unused_idx in range(n_plots, len(flat_axes)):
            flat_axes[unused_idx].set_visible(False)

        plt.tight_layout()
        chart_path = os.path.join(args.out_dir, "Comparison_Chart.png")
        plt.savefig(chart_path, dpi=300)
        plt.close(fig)

    # 2. Generate Markdown Summary
    md_lines = [
        "# Multi-Run Reactor Digital Twin Comparison Report",
        "",
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join([":---"] * len(headers)) + " |",
    ]
    for row in table_rows:
        md_lines.append("| " + " | ".join(row) + " |")

    md_path = os.path.join(args.out_dir, "Comparison_Report.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines))

    # 3. Generate Landscape PDF Summary (auto-scaled widths to fit A4 landscape)
    pdf = FPDF(orientation="L", unit="mm", format="A4")
    pdf.set_margins(10, 12, 10)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(pdf.epw, 8, "Multi-Run Reactor Digital Twin & Scale-Up Comparison", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(2)

    # Proportional column widths summing to pdf.epw (~277 mm)
    raw_weights = [30, 22] + [max(16, min(36, len(h) * 1.6)) for h in headers[2:]]
    scale = pdf.epw / sum(raw_weights)
    widths = [w * scale for w in raw_weights]
    font_size = 8 if len(headers) <= 13 else 6.5
    pdf.set_font("Helvetica", "B", font_size)
    pdf.set_fill_color(235, 240, 245)
    for h, w in zip(headers, widths):
        pdf.cell(w, 6.5, h[:18], border=1, fill=True, new_x=XPos.RIGHT, new_y=YPos.TOP)
    pdf.ln(6.5)
    pdf.set_font("Helvetica", "", font_size)
    for row in table_rows:
        clean_row = [row[0][:18], row[1].replace("EMPTY-COLUMN", "EMPTY-COL")[:14]] + [v[:22] for v in row[2:]]
        for v, w in zip(clean_row, widths):
            pdf.cell(w, 6, v, border=1, new_x=XPos.RIGHT, new_y=YPos.TOP)
        pdf.ln(6)
    if chart_path:
        pdf.ln(4)
        pdf.image(chart_path, w=pdf.epw, h=min(pdf.h - pdf.get_y() - 10, 125), keep_aspect_ratio=True)
        pdf_path = os.path.join(args.out_dir, "Comparison_Report.pdf")
        pdf.output(pdf_path)
        print(f"[COMPARE] Compared {len(runs)} runs ({len(selected_specs)} metrics) -> {pdf_path}")


if __name__ == "__main__":
    main()
    