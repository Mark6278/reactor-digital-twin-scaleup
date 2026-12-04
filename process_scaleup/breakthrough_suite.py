import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.optimize import curve_fit


def run_breakthrough_suite(
    excel_path,
    D_m,
    Z_m,
    mass_g,
    Q_mL_min,
    C0_mg_L,
    tb_ratio=0.05,
    te_ratio=0.95,
    out_plot="results_figures/breakthrough_models_fit.png",
):
    # 1. Read Excel data (expects columns: Time_min, C_mg_L)
    df = pd.read_excel(excel_path)
    t = df["Time_min"].to_numpy(dtype=float)
    C = df["C_mg_L"].to_numpy(dtype=float)
    C_C0 = np.clip(C / C0_mg_L, 0.0, 1.2)

    # 2. Geometric & Hydrodynamic Parameters
    D_cm = D_m * 100.0
    Z_cm = Z_m * 100.0
    area_cm2 = np.pi * ((D_cm / 2.0) ** 2)
    V_bed_mL = area_cm2 * Z_cm
    EBCT_min = V_bed_mL / Q_mL_min
    U0_cm_min = Q_mL_min / area_cm2
    bulk_density_kg_m3 = (mass_g / 1000.0) / (V_bed_mL * 1e-6)

    # 3. Graphical Integration -> Total Capacity Qe
    q_total_mg = (Q_mL_min / 1000.0) * C0_mg_L * (getattr(np, "trapezoid", None) or getattr(np, "trapz"))(1.0 - np.minimum(C_C0, 1.0), t)
    Qe_exp = q_total_mg / mass_g
    t_span = float(t.max() - t.min()) if len(t) > 1 else float(t.max())
    m_total_fed_mg = (Q_mL_min / 1000.0) * C0_mg_L * t_span
    removal_pct = (q_total_mg / m_total_fed_mg) * 100.0 if m_total_fed_mg > 0 else 0.0

    def calc_metrics(y_obs, y_pred):
        residuals = y_obs - y_pred
        ss_res = np.sum(residuals ** 2)
        ss_tot = np.sum((y_obs - np.mean(y_obs)) ** 2)
        r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 0 else 0.0
        rmse = np.sqrt(np.mean(residuals ** 2))
        return r2, rmse, residuals

    # 4. Thomas Model (C0 converted from mg/L to mg/mL to match Q in mL/min)
    C0_mg_mL = C0_mg_L / 1000.0
    def thomas(time_arr, k_Th, q_e):
        exp_val = (k_Th * q_e * mass_g / Q_mL_min) - (k_Th * C0_mg_mL * time_arr)
        return 1.0 / (1.0 + np.exp(np.clip(exp_val, -100, 100)))

    t_mid_guess = t[np.argmin(np.abs(C_C0 - 0.5))]
    qe_guess = max(Qe_exp, (C0_mg_L * Q_mL_min * t_mid_guess) / (1000.0 * mass_g), 0.1)
    k_th_guess = 50.0 / max(C0_mg_L * max(t.max(), 1.0), 1.0)
    popt_th, _ = curve_fit(thomas, t, C_C0, p0=[k_th_guess, qe_guess], bounds=(0, np.inf))
    k_Th, Qe_th = popt_th
    y_pred_th = thomas(t, *popt_th)
    r2_th, rmse_th, residuals_th = calc_metrics(C_C0, y_pred_th)

    # 5. Yoon-Nelson Model
    def yoon_nelson(time_arr, k_YN, tau):
        exp_val = k_YN * (tau - time_arr)
        return 1.0 / (1.0 + np.exp(np.clip(exp_val, -100, 100)))

    t_mid = t[np.argmin(np.abs(C_C0 - 0.5))]
    popt_yn, _ = curve_fit(yoon_nelson, t, C_C0, p0=[0.05, max(t_mid, 1.0)], bounds=(0, np.inf))
    k_YN, tau_yn = popt_yn
    Qe_yn = (C0_mg_L * Q_mL_min * tau_yn) / (1000.0 * mass_g)
    r2_yn, _, _ = calc_metrics(C_C0, yoon_nelson(t, *popt_yn))

    # 6. Bohart-Adams Model & Bed Depth Service Time (BDST) Parameters
    def bohart_adams(time_arr, k_BA, N0):
        exp_val = (k_BA * N0 * Z_cm / U0_cm_min) - (k_BA * C0_mg_L * time_arr)
        return 1.0 / (1.0 + np.exp(np.clip(exp_val, -100, 100)))

    k_BA_guess = max(k_YN / C0_mg_L, 1e-7)
    N0_guess = max((k_YN * tau_yn * U0_cm_min) / (k_BA_guess * Z_cm), 1.0)
    popt_ba, _ = curve_fit(bohart_adams, t, C_C0, p0=[k_BA_guess, N0_guess], bounds=(0, np.inf))
    k_BA, N0_ba = popt_ba
    r2_ba, _, _ = calc_metrics(C_C0, bohart_adams(t, *popt_ba))

    # BDST Linear Equation: tb(Z) = slope_bdst * Z - intercept_bdst
    # slope_bdst = N0 / (C0 * U0)  [min/cm]
    # intercept_bdst = (1 / (k_BA * C0)) * ln((C0 / Cb) - 1)  [min]
    if k_BA > 0 and N0_ba > 0 and U0_cm_min > 0:
        bdst_slope = N0_ba / (C0_mg_L * U0_cm_min)
        bdst_intercept = (1.0 / (k_BA * C0_mg_L)) * np.log((1.0 / tb_ratio) - 1.0)
        Z0_crit_cm = bdst_intercept / bdst_slope
    else:
        bdst_slope, bdst_intercept, Z0_crit_cm = 0.0, 0.0, 0.0

    # 7. Breakthrough (tb, Vb, qb) & Exhaustion (te, Ve) Design Parameters
    t_grid = np.linspace(0.0, max(t.max() * 1.5, tau_yn * 2.5), 5000)
    c_grid = thomas(t_grid, *popt_th)

    tb_min = float(np.interp(tb_ratio, c_grid, t_grid))
    te_min = float(np.interp(te_ratio, c_grid, t_grid))
    Vb_mL = Q_mL_min * tb_min
    Ve_mL = Q_mL_min * te_min

    mask_tb = t_grid <= tb_min
    if np.sum(mask_tb) > 1:
        q_b_total_mg = (Q_mL_min / 1000.0) * C0_mg_L * (getattr(np, "trapezoid", None) or getattr(np, "trapz"))(1.0 - c_grid[mask_tb], t_grid[mask_tb])
    else:
        q_b_total_mg = (Q_mL_min / 1000.0) * C0_mg_L * tb_min * (1.0 - tb_ratio / 2.0)
    qb_mg_g = q_b_total_mg / mass_g
    m_b_fed_mg = (Q_mL_min / 1000.0) * C0_mg_L * tb_min
    removal_b_pct = (q_b_total_mg / m_b_fed_mg) * 100.0 if m_b_fed_mg > 0 else 0.0

    mtz_cm = Z_cm * (1.0 - (tb_min / te_min)) if te_min > 0 else 0.0
    bed_utilization_pct = (qb_mg_g / Qe_th) * 100.0 if Qe_th > 0 else 0.0

    # 8. Internal Dictionary + Clean CSV Export
    results_row = pd.DataFrame([{
        "Dataset": os.path.basename(excel_path),
        "D_cm": round(D_cm, 3),
        "Z_cm": round(Z_cm, 3),
        "Mass_g": round(mass_g, 4),
        "Bulk_Density_kg_m3": round(bulk_density_kg_m3, 2),
        "Q_mL_min": round(Q_mL_min, 4),
        "C0_mg_L": round(C0_mg_L, 4),
        "V_bed_mL": round(V_bed_mL, 3),
        "EBCT_min": round(EBCT_min, 3),
        "U0_cm_min": round(U0_cm_min, 4),
        "tb_min": round(tb_min, 2),
        "te_min": round(te_min, 2),
        "Vb_mL": round(Vb_mL, 2),
        "Ve_mL": round(Ve_mL, 2),
        "qb_mg_g": round(qb_mg_g, 4),
        "Qe_exp_mg_g": round(Qe_exp, 4),
        "MTZ_cm": round(mtz_cm, 3),
        "BDST_Slope_min_cm": round(bdst_slope, 3),
        "BDST_Critical_Z0_cm": round(Z0_crit_cm, 3),
        "Bed_Utilization_pct": round(bed_utilization_pct, 2),
        "Removal_pct": round(removal_pct, 2),
        "Breakthrough_Removal_pct": round(removal_b_pct, 2),
        "Model_RMSE": round(rmse_th, 5),
        "Thomas_Qe_mg_g": round(Qe_th, 4),
        "Thomas_kTh_mL_mg_min": round(k_Th, 6),
        "Thomas_R2": round(r2_th, 5),
        "YoonNelson_tau_min": round(tau_yn, 3),
        "YoonNelson_kYN_1_min": round(k_YN, 6),
        "YoonNelson_Qe_mg_g": round(Qe_yn, 4),
        "YoonNelson_R2": round(r2_yn, 5),
        "BohartAdams_N0_mg_L": round(N0_ba, 3),
        "BohartAdams_kBA_L_mg_min": float(f"{k_BA:.6e}"),
        "BohartAdams_R2": round(r2_ba, 5),
    }])

    # 9. Three-Panel Diagnostic Plot:
    #    Panel 1: Breakthrough Curves | Panel 2: Fit Residuals | Panel 3: BDST Scale-Up Line
    t_smooth = np.linspace(t.min(), max(t.max(), te_min * 1.05), 300)
    fig, (ax1, ax2, ax3) = plt.subplots(
        3, 1, figsize=(9.5, 9.5), gridspec_kw={"height_ratios": [3.0, 1.1, 1.8]}
    )

    # Panel 1: Breakthrough S-Curve
    ax1.fill_between(
        t_smooth, thomas(t_smooth, *popt_th), 1.0, where=(thomas(t_smooth, *popt_th) <= 1.0),
        color="#2ca02c", alpha=0.14, label=f"Adsorbed Capacity (Qₑ={Qe_th:.2f} mg/g, qᵦ={qb_mg_g:.2f} mg/g, R={removal_pct:.1f}%)"
    )
    ax1.scatter(t, C_C0, color="#111111", s=36, zorder=4, label="Experimental Data (Excel)")
    ax1.plot(t_smooth, thomas(t_smooth, *popt_th), "r-", lw=2.2,
             label=f"Thomas (Qₑ={Qe_th:.2f} mg/g, kₜₕ={k_Th:.4f}, R²={r2_th:.3f})")
    ax1.plot(t_smooth, yoon_nelson(t_smooth, *popt_yn), "b--", lw=2.0,
             label=f"Yoon–Nelson (τ={tau_yn:.1f} min, kᵧₙ={k_YN:.4f}, R²={r2_yn:.3f})")
    ax1.plot(t_smooth, bohart_adams(t_smooth, *popt_ba), "m:", lw=2.2,
             label=f"Bohart–Adams (N₀={N0_ba:.1f} mg/L, kᵦₐ={k_BA:.2e})")

    ax1.axvline(tb_min, color="#ff7f0e", linestyle="-.", lw=1.3, label=f"tᵦ (5%)={tb_min:.1f} min | Vᵦ={Vb_mL:.0f} mL")
    ax1.axvline(te_min, color="#8c564b", linestyle="-.", lw=1.3, label=f"tₑ (95%)={te_min:.1f} min | Vₑ={Ve_mL:.0f} mL")
    ax1.axhline(1.0, color="gray", linestyle="--", lw=0.9, alpha=0.6)
    ax1.set_xlabel("Time, t (min)")
    ax1.set_ylabel("Normalized Concentration (C / C₀)")
    ax1.set_ylim(-0.05, 1.12)
    ax1.set_title(f"Fixed-Bed Breakthrough & Kinetics (Q={Q_mL_min} mL/min, MTZ={mtz_cm:.2f} cm, R={removal_pct:.1f}%, Rᵦ={removal_b_pct:.1f}%)")
    ax1.grid(True, alpha=0.3)
    ax1.legend(loc="lower right", fontsize=7.6)

    # Panel 2: Fit Residuals (Observed - Predicted vs. Time)
    ax2.axhline(0.0, color="black", linestyle="--", lw=1.0)
    ax2.stem(t, residuals_th, linefmt="#1f77b4", markerfmt="o", basefmt=" ")
    ax2.set_xlabel("Time, t (min)")
    ax2.set_ylabel("Residuals\n(Obs − Pred)")
    ax2.set_title("Model Fit Residuals vs. Time", fontsize=9.5)
    ax2.grid(True, alpha=0.3)

    # Panel 3: Bed Depth Service Time (BDST) Scale-Up Curve (tb vs. Bed Depth Z)
    Z_range = np.linspace(0.0, Z_cm * 2.0, 200)
    tb_bdst = bdst_slope * Z_range - bdst_intercept
    ax3.plot(Z_range, tb_bdst, color="#2ca02c", lw=2.2,
             label=f"BDST Line: tᵦ = {bdst_slope:.2f}·Z − {bdst_intercept:.1f}")
    ax3.scatter([Z_cm], [tb_min], color="#d62728", s=55, zorder=5,
                label=f"Operating Point (Z={Z_cm:.1f} cm, tᵦ={tb_min:.1f} min)")
    if 0 < Z0_crit_cm < Z_cm * 2.0:
        ax3.scatter([Z0_crit_cm], [0.0], color="#ff7f0e", marker="D", s=50, zorder=5,
                    label=f"Critical Bed Depth Z₀ = {Z0_crit_cm:.2f} cm (tᵦ = 0)")
    ax3.axhline(0.0, color="black", linestyle=":", lw=1.0)
    ax3.set_xlabel("Packed Bed Depth, Z (cm)")
    ax3.set_ylabel("Service Time, tᵦ (min)")
    ax3.set_title("Bed Depth Service Time (BDST) Linear Scale-Up Curve", fontsize=9.5)
    ax3.grid(True, alpha=0.3)
    ax3.legend(loc="upper left", fontsize=8.0)
    plt.tight_layout()
    plt.savefig(out_plot, dpi=300)
    plt.close(fig)
    print(f"[SAVED] 3-panel breakthrough, residuals & BDST plot saved to: {out_plot}")
    return next(iter(results_row.to_dict(orient="records")))