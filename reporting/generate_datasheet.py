from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
pdfmetrics.registerFont(TTFont("DejaVuSans", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DejaVuSans-Bold", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"))
import os
import re
from datetime import datetime
from fpdf import FPDF


SYMBOL_MAP = {"Δ": "D", "ρ": "r", "ε": "e", "τ": "t", "σ": "s", "θ": "q"}


def _sanitize_for_core_fonts(text):
    text = text.replace("€", "EUR")
    return "".join(ch if (ch in SYMBOL_MAP or ord(ch) < 256) else "?" for ch in text)


def draw_rich_text(pdf, x, y, text, base_size=8.5, bold=False):
    """Renders text with real <sub>, <sup>, and Greek symbols via built-in Symbol font."""
    style = "B" if bold else ""
    pdf.set_xy(x, y)
    for tok in re.split(r"(<sub>.*?</sub>|<sup>.*?</sup>)", text):
        if not tok:
            continue
        if tok.startswith("<sub>") and tok.endswith("</sub>"):
            pdf.char_vpos, size, content = "SUB", base_size * 0.75, tok[5:-6]
        elif tok.startswith("<sup>") and tok.endswith("</sup>"):
            pdf.char_vpos, size, content = "SUP", base_size * 0.75, tok[5:-6]
        else:
            pdf.char_vpos, size, content = "LINE", base_size, tok
        for part in re.split(r"([Δρετσθ])", content):
            if not part:
                continue
            if part in SYMBOL_MAP:
                pdf.set_font("Symbol", "", size)
                pdf.write(5, SYMBOL_MAP[part])
            else:
                pdf.set_font("Arial", style, size)
                pdf.write(5, part)
    pdf.char_vpos = "LINE"
    pdf.set_font("Arial", style, base_size)


def export_datasheet_pdf(
    md_lines,
    breakthrough_plot="results_figures/breakthrough_models_fit.png",
    rtd_plot="results_figures/rtd_analysis.png",
    opt_plot="results_figures/scaleup_optimization.png",
    batch_plot="",
    out_pdf="results_reports/Engineering_Design_Report.pdf",
):
    pdf = FPDF()
    pdf.set_margins(left=14, top=14, right=14)
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)

    # Title Banner
    pdf.set_font("Arial", "B", 14)
    pdf.set_x(pdf.l_margin)
    pdf.cell(pdf.epw, 10, "Industrial Reactor Digital Twin & Scale-Up Datasheet", ln=True)

    col_w = (95, 52, 35)  # Total = 182 mm
    row_h = 6.5

    for line in md_lines[2:]:
        raw = line.replace("**", "").replace("`", "").strip()
        raw = _sanitize_for_core_fonts(raw)
        if not raw or raw.startswith("| :---") or raw.startswith("![") or raw == "---":
            continue

        if raw.startswith("## "):
            if pdf.get_y() > 235:
                pdf.add_page()
            pdf.ln(3)
            pdf.set_x(pdf.l_margin)
            pdf.set_font("Arial", "B", 11)
            pdf.cell(pdf.epw, 7, raw.replace("## ", ""), ln=True)
        elif raw.startswith("|"):
            parts = [p.strip() for p in raw.strip("|").split("|")]
            while len(parts) < 3:
                parts.append("-")
            is_header = parts[0] in ("Parameter", "Metric", "Design / Kinetic Metric", "RTD Diagnostic Metric", "Commercial Plant Specification")

            if pdf.get_y() + row_h > 278:
                pdf.add_page()

            x0 = pdf.l_margin
            y0 = pdf.get_y()
            if is_header:
                pdf.set_fill_color(235, 240, 245)
            else:
                pdf.set_fill_color(255, 255, 255)

            for c_idx in range(3):
                cx = x0 + sum(col_w[:c_idx])
                pdf.rect(cx, y0, col_w[c_idx], row_h, style="DF")
                draw_rich_text(pdf, cx + 2, y0 + 1.0, parts[c_idx], base_size=8.5, bold=is_header)

            pdf.set_xy(x0, y0 + row_h)
        else:
            pdf.set_x(pdf.l_margin)
            draw_rich_text(pdf, pdf.l_margin, pdf.get_y(), raw, base_size=9)
            pdf.ln(6)

    has_fig1 = any("Breakthrough Kinetic Curve" in l for l in md_lines)
    has_fig2 = os.path.exists(rtd_plot)

    if has_fig1 and os.path.exists(breakthrough_plot):
        if pdf.get_y() > 115:
            pdf.add_page()
        pdf.ln(4)
        pdf.set_x(pdf.l_margin)
        pdf.set_font("Arial", "B", 10)
        pdf.cell(pdf.epw, 6, "Figure 1: Fixed-Bed Breakthrough & Kinetic Model Fit", ln=True)
        pdf.image(breakthrough_plot, w=175)

    if os.path.exists(rtd_plot):
        if pdf.get_y() > 140:
            pdf.add_page()
        pdf.ln(4)
        pdf.set_x(pdf.l_margin)
        pdf.set_font("Arial", "B", 10)
        fig_num = 2 if (has_fig1 and os.path.exists(breakthrough_plot)) else 1
        pdf.cell(pdf.epw, 6, f"Figure {fig_num}: Dimensionless Residence Time Distribution (RTD)", ln=True)
        pdf.image(rtd_plot, w=175)

    has_opt_fig = any("Scale-Up Optimization Trade-Off" in l for l in md_lines)
    if batch_plot and os.path.exists(batch_plot):
        if pdf.get_y() > 155:
            pdf.add_page()
        pdf.ln(4)
        pdf.set_x(pdf.l_margin)
        pdf.set_font("Arial", "B", 10)
        fig_b = 1 + int(has_fig1) + int(has_fig2) + int(has_opt_fig)
        pdf.cell(pdf.epw, 6, f"Figure {fig_b}: Batch Adsorption Isotherm & Kinetic Model Fit", ln=True)
        pdf.image(batch_plot, w=175)

    if has_opt_fig and os.path.exists(opt_plot):
        if pdf.get_y() > 155:
            pdf.add_page()
        pdf.ln(4)
        pdf.set_x(pdf.l_margin)
        pdf.set_font("Arial", "B", 10)
        fig_count = 1 + int(has_fig1 and os.path.exists(breakthrough_plot)) + int(has_fig2 and os.path.exists(rtd_plot))
        pdf.cell(pdf.epw, 6, f"Figure {fig_count}: Multi-Scenario Aspect Ratio Optimization Trade-Off", ln=True)
        pdf.image(opt_plot, w=175)

    pdf.output(out_pdf)
    print(f"[PDF] Generated structured engineering schedule PDF with real subscripts: {out_pdf}")


def _pdf_sym(s): return str(s).replace('Δ', '<font name="Symbol">D</font>')

def _fmt_pdf_symbols(text):
    s = str(text)
    replacements = [
        ("Δ", '<font name="Symbol">D</font>'),
        ("ε", '<font name="Symbol">e</font>'),
        ("ρ", '<font name="Symbol">r</font>'),
        ("μ", '<font name="Symbol">m</font>'),
        ("τ", '<font name="Symbol">t</font>'),
        ("π", '<font name="Symbol">p</font>'),
        ("σ", '<font name="Symbol">s</font>'),
        ("≤", '<font name="Symbol">&#163;</font>'),
        ("≥", '<font name="Symbol">&#179;</font>'),
        ("±", "&#177;"),
        ("·", "&#183;"),
        ("²", "<super>2</super>"),
        ("³", "<super>3</super>"),
    ]
    for k, v in replacements:
        s = s.replace(k, v)
    return s


def _P(text, style):
    return Paragraph(_fmt_pdf_symbols(text), style)

def generate_engineering_datasheet(
    mode,
    geom_info,
    cfd_info=None,
    kinetics_res=None,
    rtd_res=None,
    plant_res=None,
    bubble_info=None,
    opt_res=None,
    batch_res=None,
    run_id=None,
    breakthrough_plot="results_figures/breakthrough_models_fit.png",
    rtd_plot="results_figures/rtd_analysis.png",
    out_md="results_reports/Engineering_Design_Report.md",
    out_pdf="results_reports/Engineering_Design_Report.pdf",
):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    sec_idx = 0 if mode == "batch" else 1
    lines = [
        "# Industrial Reactor Digital Twin & Process Scale-Up Datasheet",
        f"**Generated:** {timestamp} | **Operating Mode:** `{mode.upper()}`" + (f" | **Run ID:** `{run_id}`" if run_id else ""),
        "",
        "---",
        "",
        *([] if mode == "batch" else [f"## {sec_idx}. Reactor Geometry & Hydrodynamic Operating Conditions",
        "| Parameter | Value | Unit |",
        "| :--- | :--- | :--- |",
        f"| Column Internal Diameter (D) | {geom_info['D_cm']:.2f} | cm |",
        f"| Total Column Height (H) | {geom_info['H_cm']:.2f} | cm |",
        f"| Active Bed / Liquid Height (Z) | {geom_info['Z_cm']:.2f} | cm |",
        f"| Active Volume (V) | {geom_info['V_mL']:.2f} | mL |",
        *(
            [
                f"| Packed Bulk Density (ρ<sub>bulk</sub>) | {geom_info['bulk_density']:.1f} | kg/m<sup>3</sup> |",
                f"| Bed Void Fraction / Porosity (ε) | {geom_info['porosity']:.3f} | - |",
            ]
            if geom_info.get("bulk_density", 0.0) > 0
            else []
        ),
        f"| Volumetric Flow Rate (Q) | {geom_info['Q_mL_min']:.2f} | mL/min |",
        f"| {'Empty Bed Contact Time (EBCT / τ)' if (mode == 'fixed-bed' and geom_info.get('bulk_density', 0.0) > 0) else ('Hydraulic Space Time (τ)' if mode == 'empty-column' else 'Liquid Hydraulic Space Time (τ)')} | {geom_info['ebct_min']:.2f} | min |",
        f"| Inlet Nozzle Velocity (U<sub>inlet</sub>) | {geom_info['U_inlet']:.5f} | m/s |",
        f"| Superficial Velocity (U<sub>0</sub>) | {geom_info['U0']:.6f} | m/s |",
        *([
            f"| Interstitial Pore Velocity (U<sub>i</sub>) | {geom_info['Ui']:.6f} | m/s |",
            f"| Particle Reynolds Number (Re<sub>p</sub>) | {geom_info.get('Re_p', 0.0):.3f} | - |",
        ] if geom_info.get("bulk_density", 0.0) > 0 else []),
        f"| Operating Fluid Temperature (T) | {geom_info.get('temp_C', 20.0):.1f} | °C |",
        "",
    ])
    ]

    if bubble_info:
        sec_idx += 1
        lines.extend([
            f"## {sec_idx}. Bubble-Column Multiphase Hydrodynamics & Mass Transfer",
            "| Multiphase Metric | Value | Unit |",
            "| :--- | :--- | :--- |",
            f"| Flow Regime Classification | {bubble_info['regime'].split()[0]} (U<sub>0,G</sub>={bubble_info.get('U0_gas', 0.0):.4f}) | - |",
            f"| Gas Holdup Fraction (ε<sub>g</sub>) | {bubble_info['eps_g']:.4f} ({bubble_info['eps_g']*100:.2f}%) | - |",
            f"| Sauter Bubble Size / Area (d<sub>32</sub> / a) | {bubble_info.get('d32_mm', 0.0):.2f} mm / {bubble_info.get('a_interfacial', 0.0):.1f} m<sup>-1</sup> | - |",
            f"| Expanded Aerated Height (H<sub>exp</sub>) | {bubble_info['H_exp_cm']:.2f} | cm |",
            f"| Volumetric Mass Transfer (k<sub>L</sub>a) | {bubble_info['kLa_s']:.5f} ({bubble_info['kLa_h']:.1f} h<sup>-1</sup>) | s<sup>-1</sup> |",
            f"| Hydrostatic Liquid Head (ΔP<sub>static</sub>) | {bubble_info['dp_hydro_pa']:.1f} | Pa |",
            "",
        ])

    if cfd_info and cfd_info.get("dp_cfd") is not None:
        sec_idx += 1
        lines.extend([
            f"## {sec_idx}. 3D OpenFOAM CFD vs. Analytical Ergun Validation",
            "| Metric | Value | Unit |",
            "| :--- | :--- | :--- |",
            f"| OpenFOAM Simulated Pressure Drop (ΔP<sub>CFD</sub>) | {cfd_info['dp_cfd']:.2f} | Pa |",
            f"| Analytical Ergun Pressure Drop (ΔP<sub>Ergun</sub>) | {cfd_info['dp_ergun']:.2f} | Pa |",
            f"| Relative Deviation | {cfd_info['err_pct']:.2f} | % |",
            "",
        ])

    if batch_res:
        sec_idx += 1
        lines.extend([
            f"## {sec_idx}. Batch Equilibrium Isotherm & Kinetic Characterization",
            "| Batch Adsorption Metric | Value | Unit |",
            "| :--- | :--- | :--- |",
            f"| Langmuir Monolayer Capacity (q<sub>max</sub> / K<sub>L</sub>) | {batch_res['Langmuir_qmax_mg_g']:.2f} mg/g / {batch_res['Langmuir_KL_L_mg']:.4f} (R<sup>2</sup>={batch_res['Langmuir_R2']:.4f}) | L/mg |",
            f"| Freundlich Constants (K<sub>F</sub> / n) | {batch_res['Freundlich_KF']:.3f} / {batch_res['Freundlich_n']:.2f} (R<sup>2</sup>={batch_res['Freundlich_R2']:.4f}) | - |",
            *(
                [
                    f"| Pseudo-First-Order Kinetics (q<sub>e,1</sub> / k<sub>1</sub>) | {batch_res['PFO_qe_mg_g']:.2f} mg/g / {batch_res['PFO_k1_1_min']:.4f} (R<sup>2</sup>={batch_res['PFO_R2']:.4f}) | 1/min |",
                    f"| Pseudo-Second-Order Kinetics (q<sub>e,2</sub> / k<sub>2</sub>) | {batch_res['PSO_qe_mg_g']:.2f} mg/g / {batch_res['PSO_k2_g_mg_min']:.4f} (R<sup>2</sup>={batch_res['PSO_R2']:.4f}) | g/(mg*min) |",
                ]
                if "PSO_qe_mg_g" in batch_res
                else []
            ),
            "",
            f"![Batch Isotherm & Kinetic Fit]({batch_res['plot']})",
            "",
        ])

    if kinetics_res:
        sec_idx += 1
        lines.extend([
            f"## {sec_idx}. Fixed-Bed Breakthrough & Kinetic Model Parameters",
            "| Design / Kinetic Metric | Value | Unit |",
            "| :--- | :--- | :--- |",
            f"| Breakthrough Time (t<sub>b</sub> at 5% C/C<sub>0</sub>) | {kinetics_res['tb_min']:.2f} | min |",
            f"| Exhaustion Time (t<sub>e</sub> at 95% C/C<sub>0</sub>) | {kinetics_res['te_min']:.2f} | min |",
            f"| Breakthrough Volume (V<sub>b</sub>) | {kinetics_res['Vb_mL']:.1f} | mL |",
            f"| Exhaustion Volume (V<sub>e</sub>) | {kinetics_res['Ve_mL']:.1f} | mL |",
            f"| Breakthrough Capacity (Q<sub>b</sub>) | {kinetics_res['qb_mg_g']:.2f} | mg/g |",
            f"| Equilibrium Capacity (Q<sub>e,exp</sub> / Q<sub>e,Thomas</sub>) | {kinetics_res['Qe_exp_mg_g']:.2f} / {kinetics_res['Thomas_Qe_mg_g']:.2f} | mg/g |",
            f"| Mass Transfer Zone (MTZ) | {kinetics_res['MTZ_cm']:.2f} | cm |",
            f"| BDST Critical Bed Depth (Z<sub>0</sub>) | {kinetics_res.get('BDST_Critical_Z0_cm', 0.0):.2f} | cm |",
            f"| Bed Utilization Efficiency | {kinetics_res['Bed_Utilization_pct']:.1f} | % |",
            f"| Column Removal Efficiency (R%) | {kinetics_res.get('Removal_pct', 0.0):.1f} | % |",
            f"| Breakthrough Removal Efficiency (R<sub>b</sub>% up to t<sub>b</sub>) | {kinetics_res.get('Breakthrough_Removal_pct', 0.0):.1f} | % |",
            f"| Thomas Rate Constant (k<sub>Th</sub>) | {kinetics_res['Thomas_kTh_mL_mg_min']:.5f} (R<sup>2</sup>={kinetics_res['Thomas_R2']:.4f}) | mL/(mg*min) |",
            f"| Yoon-Nelson Rate Constant (k<sub>YN</sub> / τ) | {kinetics_res['YoonNelson_kYN_1_min']:.5f} / {kinetics_res['YoonNelson_tau_min']:.1f} min (R<sup>2</sup>={kinetics_res['YoonNelson_R2']:.4f}) | 1/min |",
            f"| Bohart-Adams Capacity (N<sub>0</sub> / k<sub>BA</sub>) | {kinetics_res['BohartAdams_N0_mg_L']:.1f} mg/L / {kinetics_res['BohartAdams_kBA_L_mg_min']:.2e} (R<sup>2</sup>={kinetics_res['BohartAdams_R2']:.4f}) | L/(mg*min) |",
            "",
        ])
        if os.path.exists(breakthrough_plot):
            lines.extend([
                f"![Breakthrough Kinetic Curve]({breakthrough_plot})",
                "",
            ])

    if rtd_res:
        sec_idx += 1
        lines.extend([
            f"## {sec_idx}. Residence Time Distribution (RTD) & Hydrodynamic Dispersion",
            "| RTD Diagnostic Metric | Value | Unit |",
            "| :--- | :--- | :--- |",
            f"| Ideal Space Time (τ) | {rtd_res['Ideal_Tau_min']:.2f} | min |",
            f"| Experimental Mean Residence Time (t<sub>m</sub>) | {rtd_res['Mean_Residence_Time_tm_min']:.2f} | min |",
            f"| Dimensionless Variance (σ<sub>θ</sub><sup>2</sup>) | {rtd_res['Dimensionless_Variance']:.4f} | - |",
            f"| Tanks-in-Series Number (N) | {rtd_res['Tanks_In_Series_N']:.2f} | CSTRs |",
            f"| Stagnant Dead-Zone Fraction | {rtd_res['Dead_Zone_Fraction_pct']:.1f} | % |",
            f"| Axial Peclet Number / Dispersion (Pe / D<sub>ax</sub>) | {rtd_res.get('Peclet_Pe', 0.0):.2f} / {rtd_res.get('Axial_Dispersion_Dax', 0.0):.2e} | m<sup>2</sup>/s |",
            "",
        ])
        if os.path.exists(rtd_plot):
            lines.extend([
                f"![RTD Tracer Analysis]({rtd_plot})",
                "",
            ])


    if plant_res:
        sec_idx += 1
        lines.extend([
            f"## {sec_idx}. Industrial Plant Scale-Up & OPEX Sizing",
            "| Commercial Plant Specification | Value | Unit |",
            "| :--- | :--- | :--- |",
            f"| Target Industrial Flow Rate (Q<sub>plant</sub>) | {plant_res['Q_plant_m3_h']:.1f} | m<sup>3</sup>/h |",
            f"| Commercial Vessel Diameter (D<sub>plant</sub>) | {plant_res['Plant_Diameter_m']:.2f} | m |",
            f"| Commercial Active Height (Z<sub>plant</sub>) | {plant_res['Plant_Bed_Height_m']:.2f} | m |",
            *(
                [
                    f"| Commercial Slurry Tank Volume (V<sub>tank</sub>) | {plant_res['Plant_Tank_Vol_m3']:.2f} | m<sup>3</sup> |",
                    f"| Required Adsorbent Dosage ({plant_res['Target_Removal_pct']:.0f}% Removal) | {plant_res['Batch_Dose_g_m3']:.1f} g/m<sup>3</sup> ({plant_res['Batch_Dose_kg_h']:.2f} kg/h) | kg/h |",
                    f"| Agitated Batch Contact Time (t<sub>90%</sub>) | {plant_res['Contact_Time_min']:.1f} | min |",
                ]
                if plant_res.get("Is_Batch_Plant")
                else [
                    f"| Commercial Slurry Tank Volume (V<sub>tank</sub>) | {plant_res['Plant_Tank_Vol_m3']:.2f} | m<sup>3</sup> |",
                    f"| Required Adsorbent Dosage ({plant_res['Target_Removal_pct']:.0f}% Removal) | {plant_res['Batch_Dose_g_m3']:.1f} g/m<sup>3</sup> ({plant_res['Batch_Dose_kg_h']:.2f} kg/h) | kg/h |",
                    f"| Agitated Batch Contact Time (t<sub>90%</sub>) | {plant_res['Contact_Time_min']:.1f} | min |",
                ]
                if plant_res.get("Is_Batch_Plant")
                else [
                    f"| Required Media Inventory | {plant_res['Media_Inventory_kg']:.1f} | kg |",
                    f"| Continuous Breakthrough Service Cycle | {plant_res['Breakthrough_Cycle_h']*60:.1f} | min |" if plant_res['Breakthrough_Cycle_h'] < 1.0 else f"| Continuous Breakthrough Service Cycle | {plant_res['Breakthrough_Cycle_h']:.2f} | hours |",
                    f"| Full Saturation Cycle | {plant_res['Saturation_Cycle_h']*60:.1f} | min |" if plant_res['Saturation_Cycle_h'] < 1.0 else f"| Full Saturation Cycle | {plant_res['Saturation_Cycle_h']:.2f} | hours |",
                    f"| Continuous Lead-Lag Vessel Train | {plant_res.get('N_Vessels_Train', 2)} parallel vessels (2h regen) | units |",
                ]
                if plant_res.get("Media_Inventory_kg", 0.0) > 0
                else [
                    f"| Expanded Aerated Vessel Height (H<sub>exp,plant</sub>) | {plant_res['Plant_Expanded_Height_m']:.2f} | m |",
                    f"| Industrial Superficial Velocity (U<sub>0,plant</sub>) | {plant_res['Plant_U0_m_s']:.4f} ({plant_res['Plant_Regime']}) | m/s |",
                    f"| Plant Gas Holdup / Mass Transfer (ε<sub>g</sub> / k<sub>L</sub>a) | {plant_res['Plant_eps_g']:.3f} / {plant_res['Plant_kLa_h']:.1f} h<sup>-1</sup> | - |",
                ]
            ),
            *([] if plant_res.get("Is_Batch_Plant") else [f"| Industrial Pressure Drop (ΔP / Gradient) | {plant_res['Plant_DeltaP_kPa']:.2f} kPa ({plant_res.get('Plant_DeltaP_per_m_kPa', 0.0):.2f} kPa/m) | kPa |"]),
            f"| Hydraulic / Sparging Power | {plant_res['Pump_Power_kW']:.3f} | kW |",
            f"| Estimated Annual Power OPEX | {plant_res.get('Annual_Pumping_OPEX', 0.0):.2f} | {plant_res.get('Currency', 'EUR')}/yr |",
            "",
        ])
    # Automated Engineering Design Verification & Recommendations
    checks = []
    if mode == "fixed-bed" and geom_info.get("dp_m", 0) > 0:
        d_over_dp = (geom_info["D_cm"] / 100.0) / geom_info["dp_m"]
        status = "PASS" if d_over_dp >= 15.0 else "WARN"
        msg = "Low wall channeling" if status == "PASS" else "Channeling risk (D/dp<15)"
        checks.append((f"[{status}] Column-to-Particle Ratio (D/d<sub>p</sub>)", f"{d_over_dp:.1f} (>=15)", msg))

    if bubble_info:
        fill_pct = (bubble_info["H_exp_cm"] / max(geom_info["H_cm"], 1e-6)) * 100.0
        status = "PASS" if fill_pct <= 90.0 else "WARN"
        msg = "Safe freeboard (<90%)" if status == "PASS" else "Foaming/overflow risk"
        checks.append((f"[{status}] Aerated Freeboard Fill (H<sub>exp</sub>/H)", f"{fill_pct:.1f}% (<=90%)", msg))

    if rtd_res:
        n_cstr = rtd_res.get("Tanks_In_Series_N", 1.0)
        dz = rtd_res.get("Dead_Zone_Fraction_pct", 0.0)
        flow_cls = "Plug-Flow Dominant" if n_cstr > 10 else ("Dispersed Plug-Flow" if n_cstr >= 3 else "High Backmixing")
        status = "PASS" if dz < 10.0 else "WARN"
        checks.append((f"[{status}] Hydrodynamic Mixing Quality", f"N={n_cstr:.1f}, DZ={dz:.1f}%", flow_cls))

    if batch_res and mode == "batch":
        rl = 1.0 / (1.0 + batch_res["Langmuir_KL_L_mg"] * max(plant_res.get("C0_mg_L", 50.0) if plant_res else 50.0, 1e-6))
        checks.append(("[PASS] Langmuir Separation Factor (RL)", f"RL = {rl:.3f} (0<RL<1)", "Favorable adsorption"))
        if "PSO_R2" in batch_res:
            dom = "Chemisorption (PSO)" if batch_res["PSO_R2"] >= batch_res["PFO_R2"] else "Physisorption (PFO)"
            checks.append(("[INFO] Dominant Batch Kinetics", f"R2 = {max(batch_res['PSO_R2'], batch_res['PFO_R2']):.4f}", dom))

    if plant_res and not plant_res.get("Is_Batch_Plant"):
        grad = plant_res.get("Plant_DeltaP_per_m_kPa", 0.0)
        status = "PASS" if grad <= 10.0 else "WARN"
        msg = "Safe hydraulic limit" if status == "PASS" else "High dP/Z (>10 kPa/m)"
        checks.append((f"[{status}] Commercial Pressure Gradient", f"{grad:.2f} kPa/m", msg))

    if opt_res and opt_res.get("best"):
        b = opt_res["best"]
        checks.append((
            "[OPT] Recommended Aspect Ratio",
            f"Ratio = {b['ratio']:.1f} (D={b['Plant_Diameter_m']}m)",
            f"Z={b['Plant_Bed_Height_m']}m ({b['Plant_DeltaP_per_m_kPa']} kPa/m)"
        ))

    if checks:
        sec_idx += 1
        lines.extend([
            f"## {sec_idx}. Automated Design Verification & Engineering Diagnostics",
            "| Verification Check | Measured / Target | Engineering Assessment |",
            "| :--- | :--- | :--- |",
        ])
        for chk_name, chk_val, chk_msg in checks:
            lines.append(f"| {chk_name} | {chk_val} | {chk_msg} |")
        lines.append("")

    if opt_res and os.path.exists(opt_res.get("plot", "")):
        lines.extend([
            f"![Scale-Up Optimization Trade-Off]({opt_res['plot']})",
            "",
        ])

    with open(out_md, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"[REPORT] Generated Markdown engineering datasheet: {out_md}")

    export_datasheet_pdf(
        md_lines=lines,
        breakthrough_plot=breakthrough_plot,
        rtd_plot=rtd_plot,
        opt_plot=opt_res.get("plot", "results_figures/scaleup_optimization.png") if opt_res else "results_figures/scaleup_optimization.png",
        batch_plot=batch_res.get("plot", "") if batch_res else "",
        out_pdf=out_pdf,
    )
