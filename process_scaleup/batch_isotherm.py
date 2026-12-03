import os, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.optimize import curve_fit

def create_sample_batch_excel(filename="data/sample_batch.xlsx"):
    os.makedirs(os.path.dirname(filename) or ".", exist_ok=True)
    np.random.seed(7)
    Ce = np.array((2, 5, 10, 20, 35, 50, 75, 100), dtype=float)
    qe = np.round(np.maximum((2.10 * 0.085 * Ce) / (1 + 0.085 * Ce) + np.random.normal(0, 0.03, len(Ce)), 0.05), 3)
    t = np.array((0, 5, 10, 20, 30, 45, 60, 90, 120, 180), dtype=float)
    qt = np.round(np.maximum((0.045 * (1.85**2) * t) / (1 + 0.045 * 1.85 * t) + np.random.normal(0, 0.025, len(t)), 0.0), 3)
    with pd.ExcelWriter(filename) as w:
        pd.DataFrame({"Ce_mg_L": Ce, "qe_mg_g": qe}).to_excel(w, sheet_name="Isotherm", index=False)
        pd.DataFrame({"Time_min": t, "qt_mg_g": qt}).to_excel(w, sheet_name="Kinetics", index=False)
    print(f"[INFO] Created: {filename}")

def run_batch_isotherm_suite(excel_path, out_plot="results_figures/batch_isotherms_kinetics.png"):
    xl = pd.ExcelFile(excel_path)
    df = pd.read_excel(xl, sheet_name="Isotherm" if "Isotherm" in xl.sheet_names else 0)
    Ce, qe = df["Ce_mg_L"].to_numpy(float), df["qe_mg_g"].to_numpy(float)
    r2 = lambda y, yh: float(1 - np.sum((y - yh)**2) / max(np.sum((y - np.mean(y))**2), 1e-12))
    lang = lambda c, qm, kl: (qm * kl * c) / (1 + kl * c)
    freu = lambda c, kf, ni: kf * (np.maximum(c, 1e-9)**ni)
    pl, _ = curve_fit(lang, Ce, qe, p0=(qe.max()*1.2, 0.05), bounds=(0, np.inf))
    pf, _ = curve_fit(freu, Ce, qe, p0=(0.5, 0.5), bounds=(0, np.inf))
    res = {"Langmuir_qmax_mg_g": round(float(pl[0]), 3), "Langmuir_KL_L_mg": round(float(pl[1]), 5), "Langmuir_R2": round(r2(qe, lang(Ce, *pl)), 4), "Freundlich_KF": round(float(pf[0]), 4), "Freundlich_n": round(round(1/pf[1], 3) if pf[1]>0 else 1.0, 3), "Freundlich_R2": round(r2(qe, freu(Ce, *pf)), 4), "plot": out_plot}
    has_k = "Kinetics" in xl.sheet_names
    fig, axes = plt.subplots(1, 2 if has_k else 1, figsize=(5.2*(2 if has_k else 1), 4.0))
    ax1 = axes[0] if has_k else axes
    cg = np.linspace(0, Ce.max()*1.1, 200)
    ax1.scatter(Ce, qe, color="#111", s=35, label="Data")
    ax1.plot(cg, lang(cg, *pl), "r-", lw=2, label=f"Langmuir (qmax={pl[0]:.2f}, R²={res['Langmuir_R2']:.3f})")
    ax1.plot(cg, freu(cg, *pf), "b--", lw=1.8, label=f"Freundlich (n={res['Freundlich_n']:.2f}, R²={res['Freundlich_R2']:.3f})")
    ax1.set_xlabel("Ce (mg/L)"); ax1.set_ylabel("qe (mg/g)"); ax1.set_title("Batch Isotherms"); ax1.grid(True, alpha=0.3); ax1.legend(fontsize=7.5)
    if has_k:
        dk = pd.read_excel(xl, sheet_name="Kinetics")
        tk, qt = dk["Time_min"].to_numpy(float), dk["qt_mg_g"].to_numpy(float)
        pfo = lambda t, q1, k1: q1*(1 - np.exp(-k1*t))
        pso = lambda t, q2, k2: (k2*(q2**2)*t)/(1 + k2*q2*t)
        p1, _ = curve_fit(pfo, tk, qt, p0=(qt.max(), 0.05), bounds=(0, np.inf))
        p2, _ = curve_fit(pso, tk, qt, p0=(qt.max(), 0.05), bounds=(0, np.inf))
        res.update({"PFO_qe_mg_g": round(float(p1[0]), 3), "PFO_k1_1_min": round(float(p1[1]), 5), "PFO_R2": round(r2(qt, pfo(tk, *p1)), 4), "PSO_qe_mg_g": round(float(p2[0]), 3), "PSO_k2_g_mg_min": round(float(p2[1]), 5), "PSO_R2": round(r2(qt, pso(tk, *p2)), 4)})
        tg = np.linspace(0, tk.max()*1.05, 200)
        axes[1].scatter(tk, qt, color="#111", s=35, label="Data")
        axes[1].plot(tg, pfo(tg, *p1), "g--", lw=1.8, label=f"PFO (qe={p1[0]:.2f}, R²={res['PFO_R2']:.3f})")
        axes[1].plot(tg, pso(tg, *p2), "m-", lw=2, label=f"PSO (qe={p2[0]:.2f}, R²={res['PSO_R2']:.3f})")
        axes[1].set_xlabel("Time (min)"); axes[1].set_ylabel("qt (mg/g)"); axes[1].set_title("Batch Kinetics"); axes[1].grid(True, alpha=0.3); axes[1].legend(fontsize=7.5)
    plt.tight_layout(); os.makedirs(os.path.dirname(out_plot) or ".", exist_ok=True); plt.savefig(out_plot, dpi=300); plt.close(fig)
    return res
