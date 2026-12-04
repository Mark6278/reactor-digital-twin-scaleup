import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def analyze_rtd_from_excel(
    excel_path,
    V_active_mL,
    Q_mL_min,
    L_m=0.25,
    out_plot="results_figures/rtd_analysis.png",
):
    """
    Computes Residence Time Distribution E(t), Mean Residence Time (t_m),
    Variance (sigma^2), Peclet Number (Pe), Axial Dispersion (D_ax), and Dead-Zone Fraction (%)
    from a tracer pulse Excel sheet.
    """
    xl = pd.ExcelFile(excel_path)
    sheet = "RTD" if "RTD" in xl.sheet_names else xl.sheet_names[0]
    df = xl.parse(sheet)

    time_col = "Time_min" if "Time_min" in df.columns else "Time (min)"
    conc_col = "C_tracer" if "C_tracer" in df.columns else "C (mg/L)"

    t = df[time_col].to_numpy(dtype=float)
    C = np.maximum(df[conc_col].to_numpy(dtype=float), 0.0)

    # 1. Theoretical Ideal Space Time (tau = V / Q)
    tau_ideal = V_active_mL / Q_mL_min

    # 2. Exit Age Distribution E(t) = C(t) / integral(C(t) dt)
    area_C = (getattr(np, "trapezoid", None) or getattr(np, "trapz"))(C, t)
    E_t = C / area_C if area_C > 0 else np.zeros_like(C)

    # 3. Mean Residence Time (t_m) & Variance (sigma^2)
    t_mean = (getattr(np, "trapezoid", None) or getattr(np, "trapz"))(t * E_t, t)
    variance = (getattr(np, "trapezoid", None) or getattr(np, "trapz"))(((t - t_mean) ** 2) * E_t, t)
    sigma_theta_sq = variance / (t_mean ** 2) if t_mean > 0 else 0.0

    # 4. Tanks-in-Series (N), Peclet Number (Pe = 2/sigma_theta^2), Axial Dispersion (D_ax)
    N_tanks = (1.0 / sigma_theta_sq) if sigma_theta_sq > 0 else 1.0
    pe = (2.0 / sigma_theta_sq) if sigma_theta_sq > 0 else 0.0
    u_interstitial = L_m / max(t_mean * 60.0, 1e-6)
    d_ax = (u_interstitial * L_m / pe) if pe > 0 else 0.0
    dead_zone_pct = max(0.0, (1.0 - (t_mean / tau_ideal)) * 100.0) if tau_ideal > 0 else 0.0

    # 5. Export RTD Metrics
    row = pd.DataFrame([{
        "Dataset": os.path.basename(excel_path),
        "Ideal_Tau_min": round(tau_ideal, 3),
        "Mean_Residence_Time_tm_min": round(t_mean, 3),
        "Variance_min2": round(variance, 3),
        "Dimensionless_Variance": round(sigma_theta_sq, 4),
        "Tanks_In_Series_N": round(N_tanks, 2),
        "Dead_Zone_Fraction_pct": round(dead_zone_pct, 2),
        "Peclet_Pe": round(pe, 2),
        "Axial_Dispersion_Dax": d_ax,
    }])

    # 6. Plot Dimensionless RTD Curve E(theta) vs theta = t / tau
    theta = t / tau_ideal
    E_theta = tau_ideal * E_t

    plt.figure(figsize=(8.5, 5.0))
    plt.plot(theta, E_theta, "b-o", lw=2, markersize=4, label=f"Reactor RTD Curve (N = {N_tanks:.1f} CSTRs | Pe = {pe:.1f})")
    plt.axvline(1.0, color="green", linestyle="--", lw=1.4, label=f"Ideal Plug Flow (τ = {tau_ideal:.1f} min)")
    plt.axvline(t_mean / tau_ideal, color="red", linestyle="-.", lw=1.4,
                label=f"Actual Mean Time (tm = {t_mean:.1f} min | Dead Zone = {dead_zone_pct:.1f}%)")
    plt.title("Dimensionless Residence Time Distribution (RTD) & Dead-Zone Analysis")
    plt.xlabel("Dimensionless Time, θ = t / τ")
    plt.ylabel("Dimensionless Exit Age Distribution, E(θ)")
    plt.grid(True, alpha=0.3)
    plt.legend(loc="upper right")
    plt.tight_layout()
    if os.path.dirname(out_plot):
        os.makedirs(os.path.dirname(out_plot), exist_ok=True)
    plt.savefig(out_plot, dpi=300)
    plt.close()
    print(f"[RTD] tm={t_mean:.2f} min vs Ideal τ={tau_ideal:.2f} min | N={N_tanks:.1f} tanks | Pe={pe:.1f} | Dead Zone={dead_zone_pct:.1f}%")
    return next(iter(row.to_dict(orient="records")))
    