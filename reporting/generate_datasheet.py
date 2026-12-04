import os
import re
from datetime import datetime
from fpdf import FPDF

SYMBOL_MAP = {"Δ": "D", "ρ": "r", "ε": "e", "τ": "t", "σ": "s", "θ": "q"}
HEADERS = {
    "Parameter", "Metric", "Design / Kinetic Metric", "RTD Diagnostic Metric",
    "Commercial Plant Specification", "Multiphase Metric", "Batch Adsorption Metric", "Verification Check",
}


def _sanitize(text):
    return "".join(ch if (ch in SYMBOL_MAP or ord(ch) < 256) else "?" for ch in text.replace("€", "EUR"))


def draw_rich_text(pdf, x, y, text, size=8.5, bold=False):
    style = "B" if bold else ""
    pdf.set_xy(x, y)
    for tok in re.split(r"(<sub>.*?</sub>|<sup>.*?</sup>)", text):
        if not tok:
            continue
        is_sub, is_sup = tok.startswith("<sub>"), tok.startswith("<sup>")
        pdf.char_vpos = "SUB" if is_sub else ("SUP" if is_sup else "LINE")
        sz = size * 0.75 if (is_sub or is_sup) else size
        content = tok[5:-6] if (is_sub or is_sup) else tok
        for part in re.split(r"([Δρετσθ])", content):
            if part in SYMBOL_MAP:
                pdf.set_font("Symbol", "", sz)
                pdf.write(5, SYMBOL_MAP[part])
            elif part:
                pdf.set_font("Arial", style, sz)
                pdf.write(5, part)
    pdf.char_vpos = "LINE"
    pdf.set_font("Arial", style, size)


def export_datasheet_pdf(md_lines, plots, out_pdf):
    pdf = FPDF()
    pdf.set_margins(14, 14, 14)
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.set_font("Arial", "B", 14)
    pdf.cell(pdf.epw, 10, "Industrial Reactor Digital Twin & Scale-Up Datasheet", ln=True)

    col_w, row_h = (95, 52, 35), 6.5
    for line in md_lines[2:]:
        raw = _sanitize(line.replace("**", "").replace("`", "").strip())
        if not raw or raw.startswith(("| :---", "![")) or raw == "---":
            continue
        if raw.startswith("## "):
            if pdf.get_y() > 235:
                pdf.add_page()
            pdf.ln(3)
            pdf.set_font("Arial", "B", 11)
            pdf.cell(pdf.epw, 7, raw[3:], ln=True)
        elif raw.startswith("|"):
            parts = ([p.strip() for p in raw.strip("|").split("|")] + ["-", "-"])[:3]
            is_hdr = parts[0] in HEADERS
            if pdf.get_y() + row_h > 278:
                pdf.add_page()
            x0, y0 = pdf.l_margin, pdf.get_y()
            pdf.set_fill_color(*(235, 240, 245) if is_hdr else (255, 255, 255))
            for i, w in enumerate(col_w):
                cx = x0 + sum(col_w[:i])
                pdf.rect(cx, y0, w, row_h, style="DF")
                draw_rich_text(pdf, cx + 2, y0 + 1.0, parts[i], bold=is_hdr)
            pdf.set_xy(x0, y0 + row_h)
        else:
            draw_rich_text(pdf, pdf.l_margin, pdf.get_y(), raw, size=9)
            pdf.ln(6)

    for idx, (title, path, y_lim) in enumerate([(t, p, y) for t, p, y in plots if p and os.path.exists(p)], 1):
        if pdf.get_y() > y_lim:
            pdf.add_page()
        pdf.ln(4)
        pdf.set_font("Arial", "B", 10)
        pdf.cell(pdf.epw, 6, f"Figure {idx}: {title}", ln=True)
        pdf.image(path, w=175)

    pdf.output(out_pdf)
    print(f"[PDF] Generated engineering datasheet PDF: {out_pdf}")


def generate_engineering_datasheet(
    mode, geom_info, cfd_info=None, kinetics_res=None, rtd_res=None, plant_res=None,
    bubble_info=None, opt_res=None, batch_res=None, run_id=None,
    breakthrough_plot="results_figures/breakthrough_models_fit.png",
    rtd_plot="results_figures/rtd_analysis.png",
    out_md="results_reports/Engineering_Design_Report.md",
    out_pdf="results_reports/Engineering_Design_Report.pdf",
):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [
        "# Industrial Reactor Digital Twin & Process Scale-Up Datasheet",
        f"**Generated:** {ts} | **Operating Mode:** `{mode.upper()}`" + (f" | **Run ID:** `{run_id}`" if run_id else ""),
        "", "---", "",
    ]
    sec = 0

    def add_section(title, col1, rows, img_tag=None):
        nonlocal sec
        sec += 1
        lines.extend([f"## {sec}. {title}", f"| {col1} | Value | Unit |", "| :--- | :--- | :--- |"] + [f"| {a} | {b} | {c} |" for a, b, c in rows] + [""])
        if img_tag and os.path.exists(img_tag[1]):
            lines.extend([f"![{img_tag[0]}]({img_tag[1]})", ""])

    if mode != "batch":
        packed = geom_info.get("bulk_density", 0.0) > 0
        tau_lbl = "Empty Bed Contact Time (EBCT / τ)" if (mode == "fixed-bed" and packed) else ("Hydraulic Space Time (τ)" if mode == "empty-column" else "Liquid Hydraulic Space Time (τ)")
        g_rows = [
            ("Column Internal Diameter (D)", f"{geom_info['D_cm']:.2f}", "cm"),
            ("Total Column Height (H)", f"{geom_info['H_cm']:.2f}", "cm"),
            ("Active Bed / Liquid Height (Z)", f"{geom_info['Z_cm']:.2f}", "cm"),
            ("Active Volume (V)", f"{geom_info['V_mL']:.2f}", "mL"),
            *([("Packed Bulk Density (ρ<sub>bulk</sub>)", f"{geom_info['bulk_density']:.1f}", "kg/m<sup>3</sup>"), ("Bed Void Fraction / Porosity (ε)", f"{geom_info['porosity']:.3f}", "-")] if packed else []),
            ("Volumetric Flow Rate (Q)", f"{geom_info['Q_mL_min']:.2f}", "mL/min"),
            (tau_lbl, f"{geom_info['ebct_min']:.2f}", "min"),
            ("Inlet Nozzle Velocity (U<sub>inlet</sub>)", f"{geom_info['U_inlet']:.5f}", "m/s"),
            ("Superficial Velocity (U<sub>0</sub>)", f"{geom_info['U0']:.6f}", "m/s"),
            *([("Interstitial Pore Velocity (U<sub>i</sub>)", f"{geom_info['Ui']:.6f}", "m/s"), ("Particle Reynolds Number (Re<sub>p</sub>)", f"{geom_info.get('Re_p', 0.0):.3f}", "-")] if packed else []),
            ("Operating Fluid Temperature (T)", f"{geom_info.get('temp_C', 20.0):.1f}", "°C"),
        ]
        add_section("Reactor Geometry & Hydrodynamic Operating Conditions", "Parameter", g_rows)

    if bubble_info:
        add_section("Bubble-Column Multiphase Hydrodynamics & Mass Transfer", "Multiphase Metric", [
            ("Flow Regime Classification", f"{bubble_info['regime'].split()[0]} (U<sub>0,G</sub>={bubble_info.get('U0_gas', 0.0):.4f})", "-"),
            ("Gas Holdup Fraction (ε<sub>g</sub>)", f"{bubble_info['eps_g']:.4f} ({bubble_info['eps_g']*100:.2f}%)", "-"),
            ("Sauter Bubble Size / Area (d<sub>32</sub> / a)", f"{bubble_info.get('d32_mm', 0.0):.2f} mm / {bubble_info.get('a_interfacial', 0.0):.1f} m<sup>-1</sup>", "-"),
            ("Expanded Aerated Height (H<sub>exp</sub>)", f"{bubble_info['H_exp_cm']:.2f}", "cm"),
            ("Volumetric Mass Transfer (k<sub>L</sub>a)", f"{bubble_info['kLa_s']:.5f} ({bubble_info['kLa_h']:.1f} h<sup>-1</sup>)", "s<sup>-1</sup>"),
            ("Hydrostatic Liquid Head (ΔP<sub>static</sub>)", f"{bubble_info['dp_hydro_pa']:.1f}", "Pa"),
        ])

    if cfd_info and cfd_info.get("dp_cfd") is not None:
        add_section("3D OpenFOAM CFD vs. Analytical Ergun Validation", "Metric", [
            ("OpenFOAM Simulated Pressure Drop (ΔP<sub>CFD</sub>)", f"{cfd_info['dp_cfd']:.2f}", "Pa"),
            ("Analytical Ergun Pressure Drop (ΔP<sub>Ergun</sub>)", f"{cfd_info['dp_ergun']:.2f}", "Pa"),
            ("Relative Deviation", f"{cfd_info['err_pct']:.2f}", "%"),
        ])

    if batch_res:
        b_rows = [
            ("Langmuir Monolayer Capacity (q<sub>max</sub> / K<sub>L</sub>)", f"{batch_res['Langmuir_qmax_mg_g']:.2f} mg/g / {batch_res['Langmuir_KL_L_mg']:.4f} (R<sup>2</sup>={batch_res['Langmuir_R2']:.4f})", "L/mg"),
            ("Freundlich Constants (K<sub>F</sub> / n)", f"{batch_res['Freundlich_KF']:.3f} / {batch_res['Freundlich_n']:.2f} (R<sup>2</sup>={batch_res['Freundlich_R2']:.4f})", "-"),
            *([
                ("Pseudo-First-Order Kinetics (q<sub>e,1</sub> / k<sub>1</sub>)", f"{batch_res['PFO_qe_mg_g']:.2f} mg/g / {batch_res['PFO_k1_1_min']:.4f} (R<sup>2</sup>={batch_res['PFO_R2']:.4f})", "1/min"),
                ("Pseudo-Second-Order Kinetics (q<sub>e,2</sub> / k<sub>2</sub>)", f"{batch_res['PSO_qe_mg_g']:.2f} mg/g / {batch_res['PSO_k2_g_mg_min']:.4f} (R<sup>2</sup>={batch_res['PSO_R2']:.4f})", "g/(mg*min)"),
            ] if "PSO_qe_mg_g" in batch_res else []),
        ]
        add_section("Batch Equilibrium Isotherm & Kinetic Characterization", "Batch Adsorption Metric", b_rows, ("Batch Isotherm & Kinetic Fit", batch_res["plot"]))

    if kinetics_res:
        k = kinetics_res
        add_section("Fixed-Bed Breakthrough & Kinetic Model Parameters", "Design / Kinetic Metric", [
            ("Breakthrough Time (t<sub>b</sub> at 5% C/C<sub>0</sub>)", f"{k['tb_min']:.2f}", "min"),
            ("Exhaustion Time (t<sub>e</sub> at 95% C/C<sub>0</sub>)", f"{k['te_min']:.2f}", "min"),
            ("Breakthrough Volume (V<sub>b</sub>)", f"{k['Vb_mL']:.1f}", "mL"),
            ("Exhaustion Volume (V<sub>e</sub>)", f"{k['Ve_mL']:.1f}", "mL"),
            ("Breakthrough Capacity (Q<sub>b</sub>)", f"{k['qb_mg_g']:.2f}", "mg/g"),
            ("Equilibrium Capacity (Q<sub>e,exp</sub> / Q<sub>e,Thomas</sub>)", f"{k['Qe_exp_mg_g']:.2f} / {k['Thomas_Qe_mg_g']:.2f}", "mg/g"),
            ("Mass Transfer Zone (MTZ)", f"{k['MTZ_cm']:.2f}", "cm"),
            ("BDST Critical Bed Depth (Z<sub>0</sub>)", f"{k.get('BDST_Critical_Z0_cm', 0.0):.2f}", "cm"),
            ("Bed Utilization Efficiency", f"{k['Bed_Utilization_pct']:.1f}", "%"),
            ("Column Removal Efficiency (R%)", f"{k.get('Removal_pct', 0.0):.1f}", "%"),
            ("Breakthrough Removal Efficiency (R<sub>b</sub>% up to t<sub>b</sub>)", f"{k.get('Breakthrough_Removal_pct', 0.0):.1f}", "%"),
            ("Thomas Rate Constant (k<sub>Th</sub>)", f"{k['Thomas_kTh_mL_mg_min']:.5f} (R<sup>2</sup>={k['Thomas_R2']:.4f})", "mL/(mg*min)"),
            ("Yoon-Nelson Rate Constant (k<sub>YN</sub> / τ)", f"{k['YoonNelson_kYN_1_min']:.5f} / {k['YoonNelson_tau_min']:.1f} min (R<sup>2</sup>={k['YoonNelson_R2']:.4f})", "1/min"),
            ("Bohart-Adams Capacity (N<sub>0</sub> / k<sub>BA</sub>)", f"{k['BohartAdams_N0_mg_L']:.1f} mg/L / {k['BohartAdams_kBA_L_mg_min']:.2e} (R<sup>2</sup>={k['BohartAdams_R2']:.4f})", "L/(mg*min)"),
        ], ("Breakthrough Kinetic Curve", breakthrough_plot))

    if rtd_res:
        add_section("Residence Time Distribution (RTD) & Hydrodynamic Dispersion", "RTD Diagnostic Metric", [
            ("Ideal Space Time (τ)", f"{rtd_res['Ideal_Tau_min']:.2f}", "min"),
            ("Experimental Mean Residence Time (t<sub>m</sub>)", f"{rtd_res['Mean_Residence_Time_tm_min']:.2f}", "min"),
            ("Dimensionless Variance (σ<sub>θ</sub><sup>2</sup>)", f"{rtd_res['Dimensionless_Variance']:.4f}", "-"),
            ("Tanks-in-Series Number (N)", f"{rtd_res['Tanks_In_Series_N']:.2f}", "CSTRs"),
            ("Stagnant Dead-Zone Fraction", f"{rtd_res['Dead_Zone_Fraction_pct']:.1f}", "%"),
            ("Axial Peclet Number / Dispersion (Pe / D<sub>ax</sub>)", f"{rtd_res.get('Peclet_Pe', 0.0):.2f} / {rtd_res.get('Axial_Dispersion_Dax', 0.0):.2e}", "m<sup>2</sup>/s"),
        ], ("RTD Tracer Analysis", rtd_plot))

    if plant_res:
        p = plant_res
        if p.get("Is_Batch_Plant"):
            spec_rows = [
                ("Commercial Slurry Tank Volume (V<sub>tank</sub>)", f"{p['Plant_Tank_Vol_m3']:.2f}", "m<sup>3</sup>"),
                (f"Required Adsorbent Dosage ({p['Target_Removal_pct']:.0f}% Removal)", f"{p['Batch_Dose_g_m3']:.1f} g/m<sup>3</sup> ({p['Batch_Dose_kg_h']:.2f} kg/h)", "kg/h"),
                ("Agitated Batch Contact Time (t<sub>90%</sub>)", f"{p['Contact_Time_min']:.1f}", "min"),
            ]
        elif p.get("Media_Inventory_kg", 0.0) > 0:
            tb, te = p["Breakthrough_Cycle_h"], p["Saturation_Cycle_h"]
            spec_rows = [
                ("Required Media Inventory", f"{p['Media_Inventory_kg']:.1f}", "kg"),
                ("Continuous Breakthrough Service Cycle", f"{tb*60:.1f}" if tb < 1 else f"{tb:.2f}", "min" if tb < 1 else "hours"),
                ("Full Saturation Cycle", f"{te*60:.1f}" if te < 1 else f"{te:.2f}", "min" if te < 1 else "hours"),
                ("Continuous Lead-Lag Vessel Train", f"{p.get('N_Vessels_Train', 2)} parallel vessels (2h regen)", "units"),
            ]
        else:
            spec_rows = [
                ("Expanded Aerated Vessel Height (H<sub>exp,plant</sub>)", f"{p['Plant_Expanded_Height_m']:.2f}", "m"),
                ("Industrial Superficial Velocity (U<sub>0,plant</sub>)", f"{p['Plant_U0_m_s']:.4f} ({p['Plant_Regime']})", "m/s"),
                ("Plant Gas Holdup / Mass Transfer (ε<sub>g</sub> / k<sub>L</sub>a)", f"{p['Plant_eps_g']:.3f} / {p['Plant_kLa_h']:.1f} h<sup>-1</sup>", "-"),
            ]
        add_section("Industrial Plant Scale-Up & OPEX Sizing", "Commercial Plant Specification", [
            ("Target Industrial Flow Rate (Q<sub>plant</sub>)", f"{p['Q_plant_m3_h']:.1f}", "m<sup>3</sup>/h"),
            ("Commercial Vessel Diameter (D<sub>plant</sub>)", f"{p['Plant_Diameter_m']:.2f}", "m"),
            ("Commercial Active Height (Z<sub>plant</sub>)", f"{p['Plant_Bed_Height_m']:.2f}", "m"),
            *spec_rows,
            *([] if p.get("Is_Batch_Plant") else [("Industrial Pressure Drop (ΔP / Gradient)", f"{p['Plant_DeltaP_kPa']:.2f} kPa ({p.get('Plant_DeltaP_per_m_kPa', 0.0):.2f} kPa/m)", "kPa")]),
            ("Hydraulic / Sparging Power", f"{p['Pump_Power_kW']:.3f}", "kW"),
            ("Estimated Annual Power OPEX", f"{p.get('Annual_Pumping_OPEX', 0.0):.2f}", f"{p.get('Currency', 'EUR')}/yr"),
        ])

    checks = []
    if mode == "fixed-bed" and geom_info.get("dp_m", 0) > 0:
        r = (geom_info["D_cm"] / 100.0) / geom_info["dp_m"]
        checks.append((f"[{'PASS' if r >= 15 else 'WARN'}] Column-to-Particle Ratio (D/d<sub>p</sub>)", f"{r:.1f} (>=15)", "Low wall channeling" if r >= 15 else "Channeling risk (D/dp<15)"))
    if bubble_info:
        fp = (bubble_info["H_exp_cm"] / max(geom_info["H_cm"], 1e-6)) * 100.0
        checks.append((f"[{'PASS' if fp <= 90 else 'WARN'}] Aerated Freeboard Fill (H<sub>exp</sub>/H)", f"{fp:.1f}% (<=90%)", "Safe freeboard (<90%)" if fp <= 90 else "Foaming/overflow risk"))
    if rtd_res:
        nc, dz = rtd_res.get("Tanks_In_Series_N", 1.0), rtd_res.get("Dead_Zone_Fraction_pct", 0.0)
        checks.append((f"[{'PASS' if dz < 10 else 'WARN'}] Hydrodynamic Mixing Quality", f"N={nc:.1f}, DZ={dz:.1f}%", "Plug-Flow Dominant" if nc > 10 else ("Dispersed Plug-Flow" if nc >= 3 else "High Backmixing")))
    if batch_res and mode == "batch":
        rl = 1.0 / (1.0 + batch_res["Langmuir_KL_L_mg"] * max(plant_res.get("C0_mg_L", 50.0) if plant_res else 50.0, 1e-6))
        checks.append(("[PASS] Langmuir Separation Factor (RL)", f"RL = {rl:.3f} (0<RL<1)", "Favorable adsorption"))
        if "PSO_R2" in batch_res:
            checks.append(("[INFO] Dominant Batch Kinetics", f"R2 = {max(batch_res['PSO_R2'], batch_res['PFO_R2']):.4f}", "Chemisorption (PSO)" if batch_res["PSO_R2"] >= batch_res["PFO_R2"] else "Physisorption (PFO)"))
    if plant_res and not plant_res.get("Is_Batch_Plant"):
        g = plant_res.get("Plant_DeltaP_per_m_kPa", 0.0)
        checks.append((f"[{'PASS' if g <= 10 else 'WARN'}] Commercial Pressure Gradient", f"{g:.2f} kPa/m", "Safe hydraulic limit" if g <= 10 else "High dP/Z (>10 kPa/m)"))
    if opt_res and opt_res.get("best"):
        b = opt_res["best"]
        checks.append(("[OPT] Recommended Aspect Ratio", f"Ratio = {b['ratio']:.1f} (D={b['Plant_Diameter_m']}m)", f"Z={b['Plant_Bed_Height_m']}m ({b['Plant_DeltaP_per_m_kPa']} kPa/m)"))

    if checks:
        add_section("Automated Design Verification & Engineering Diagnostics", "Verification Check", [(c[0], c[1], c[2]) for c in checks], ("Scale-Up Optimization Trade-Off", opt_res.get("plot", "") if opt_res else ""))

    with open(out_md, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"[REPORT] Generated Markdown engineering datasheet: {out_md}")

    plots = [
        ("Fixed-Bed Breakthrough & Kinetic Model Fit", breakthrough_plot if kinetics_res else "", 115),
        ("Dimensionless Residence Time Distribution (RTD)", rtd_plot, 140),
        ("Batch Adsorption Isotherm & Kinetic Model Fit", batch_res.get("plot", "") if batch_res else "", 155),
        ("Multi-Scenario Aspect Ratio Optimization Trade-Off", opt_res.get("plot", "") if opt_res else "", 155),
    ]
    export_datasheet_pdf(lines, plots, out_pdf)
