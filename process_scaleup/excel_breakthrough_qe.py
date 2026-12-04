import argparse
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.optimize import curve_fit


def create_sample_excel(filename="data/sample_breakthrough.xlsx"):
    """Creates a synthetic IP-safe Excel sheet for benchmarking."""
    os.makedirs(os.path.dirname(filename) or ".", exist_ok=True)
    np.random.seed(42)
    t = np.linspace(0, 300, 31)
    C0 = 50.0
    c_c0 = 1.0 / (1.0 + np.exp(0.045 * (145.0 - t)))
    c_obs = np.clip((c_c0 + np.random.normal(0, 0.015, size=len(t))) * C0, 0.0, C0)
    df = pd.DataFrame({"Time_min": t, "C_mg_L": np.round(c_obs, 3)})
    df.to_excel(filename, index=False)
    print(f"[INFO] Created synthetic benchmark Excel file: {filename}")


def analyze_excel_breakthrough(
    excel_path,
    Q_mL_min=5.0,
    C0_mg_L=50.0,
    bed_height_cm=15.0,
    col_diameter_cm=2.0,
    adsorbent_mass_g=2.5,
    out_plot="results_figures/breakthrough_Qe_from_excel.png",
):
    os.makedirs(os.path.dirname(out_plot) or ".", exist_ok=True)
    df = pd.read_excel(excel_path)
    t = df["Time_min"].to_numpy(dtype=float)
    C = df["C_mg_L"].to_numpy(dtype=float)
    C_C0 = C / C0_mg_L

    area_cm2 = np.pi * ((col_diameter_cm / 2.0) ** 2)
    V_bed_mL = area_cm2 * bed_height_cm
    EBCT_min = V_bed_mL / Q_mL_min

    # Graphical / numerical integration for Qe
    trapz_fn = getattr(np, "trapezoid", None) or getattr(np, "trapz")
    area_above_curve = trapz_fn(1.0 - C_C0, t)
    q_total_mg = (Q_mL_min / 1000.0) * C0_mg_L * area_above_curve
    Qe_graphical = q_total_mg / adsorbent_mass_g

    def thomas(time_arr, k_Th, q_e):
        exp_term = (k_Th * q_e * adsorbent_mass_g / Q_mL_min) - (k_Th * (C0_mg_L / 1000.0) * time_arr)
        return 1.0 / (1.0 + np.exp(np.clip(exp_term, -100, 100)))

    def yoon_nelson(time_arr, k_YN, tau):
        exp_term = k_YN * (tau - time_arr)
        return 1.0 / (1.0 + np.exp(np.clip(exp_term, -100, 100)))

    popt_th, _ = curve_fit(thomas, t, C_C0, p0=[0.001, max(Qe_graphical, 1.0)], bounds=(0, np.inf))
    k_Th_fit, Qe_thomas = popt_th
    C_C0_fit = thomas(t, *popt_th)
    r2_th = 1.0 - (np.sum((C_C0 - C_C0_fit) ** 2) / np.sum((C_C0 - np.mean(C_C0)) ** 2))

    popt_yn, _ = curve_fit(yoon_nelson, t, C_C0, p0=[0.04, np.median(t)], bounds=(0, np.inf))
    k_YN_fit, tau_fit = popt_yn
    Qe_yn = (C0_mg_L * Q_mL_min * tau_fit) / (1000.0 * adsorbent_mass_g)

    print("\n" + "=" * 58)
    print(f"BREAKTHROUGH ANALYSIS REPORT: {os.path.basename(excel_path)}")
    print("=" * 58)
    print(f"Flow Rate (Q)                  : {Q_mL_min:.2f} mL/min")
    print(f"Inlet Concentration (C0)       : {C0_mg_L:.2f} mg/L")
    print(f"Bed Volume (V)                 : {V_bed_mL:.2f} mL (cm³)")
    print(f"Empty Bed Contact Time (EBCT)  : {EBCT_min:.2f} min")
    print("-" * 58)
    print(f"Total Captured Mass (q_total)  : {q_total_mg:.2f} mg")
    print(f"Experimental Qe (Area Method)  : {Qe_graphical:.2f} mg/g")
    print(f"Thomas Model Qe                : {Qe_thomas:.2f} mg/g (k_Th={k_Th_fit:.5f}, R²={r2_th:.4f})")
    print(f"Yoon-Nelson Model Qe           : {Qe_yn:.2f} mg/g (tau={tau_fit:.1f} min, k_YN={k_YN_fit:.4f})")
    print("=" * 58 + "\n")

    t_smooth = np.linspace(t.min(), t.max(), 300)
    plt.figure(figsize=(8.5, 5.2))
    plt.fill_between(
        t, C_C0, 1.0, where=(C_C0 <= 1.0),
        color="#2ca02c", alpha=0.18,
        label=f"Captured Capacity Area -> Qe = {Qe_graphical:.2f} mg/g",
    )
    plt.scatter(t, C_C0, color="#1f77b4", s=35, zorder=3, label="Excel Data (C/C0)")
    plt.plot(
        t_smooth, thomas(t_smooth, *popt_th), "r-", lw=2,
        label=f"Thomas Fit (Qe = {Qe_thomas:.2f} mg/g, R² = {r2_th:.3f})",
    )
    plt.plot(
        t_smooth, yoon_nelson(t_smooth, *popt_yn), "g--", lw=1.6,
        label=f"Yoon-Nelson Fit (tau = {tau_fit:.1f} min)",
    )
    plt.axhline(1.0, color="black", linestyle="--", lw=1, alpha=0.6)
    plt.title(f"Column Breakthrough Curve & Qe Inference (Q={Q_mL_min} mL/min, C0={C0_mg_L} mg/L)")
    plt.xlabel("Time, t (min)")
    plt.ylabel("Normalized Concentration (C / C0)")
    plt.ylim(-0.05, 1.10)
    plt.grid(True, alpha=0.3)

    info_text = (
        f"Bed Volume (V): {V_bed_mL:.1f} mL\n"
        f"EBCT: {EBCT_min:.1f} min\n"
        f"Qe (Integrated): {Qe_graphical:.2f} mg/g\n"
        f"Qe (Thomas): {Qe_thomas:.2f} mg/g"
    )
    plt.text(
        0.03, 0.70, info_text, transform=plt.gca().transAxes, fontsize=9.5,
        bbox=dict(boxstyle="round,pad=0.4", fc="white", ec="gray", alpha=0.9),
    )
    plt.legend(loc="lower right")
    plt.tight_layout()
    plt.savefig(out_plot, dpi=300)
    plt.close()
    print(f"[SAVED] Plot exported to: {out_plot}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Infer Qe, V, and EBCT from Excel Breakthrough Data")
    parser.add_argument("--excel", type=str, default="data/sample_breakthrough.xlsx", help="Path to .xlsx file")
    parser.add_argument("--create-sample", action="store_true", help="Generate sample_breakthrough.xlsx first")
    parser.add_argument("--Q", type=float, default=5.0, help="Flow rate Q (mL/min)")
    parser.add_argument("--C0", type=float, default=50.0, help="Inlet concentration C0 (mg/L)")
    parser.add_argument("--height", type=float, default=15.0, help="Bed height (cm)")
    parser.add_argument("--diameter", type=float, default=2.0, help="Column diameter (cm)")
    parser.add_argument("--mass", type=float, default=2.5, help="Active solid mass (g)")
    args = parser.parse_args()

    if args.create_sample or not os.path.exists(args.excel):
        create_sample_excel(args.excel)

    analyze_excel_breakthrough(
        excel_path=args.excel,
        Q_mL_min=args.Q,
        C0_mg_L=args.C0,
        bed_height_cm=args.height,
        col_diameter_cm=args.diameter,
        adsorbent_mass_g=args.mass,
    )
