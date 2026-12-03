import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from process_scaleup.plant_scaleup import run_plant_scaleup, run_bubble_plant_scaleup


def run_aspect_ratio_optimization(
    mode,
    Q_plant_m3_h,
    ebct_min,
    currency="EUR",
    temp_C=20.0,
    elec_cost=0.12,
    fixed_kwargs=None,
    Q_gas_plant_m3_h=None,
    out_plot="results_figures/scaleup_optimization.png",
):
    ratios = [1.5, 2.0, 2.5, 3.0, 3.5, 4.0]
    records = []
    for r in ratios:
        if mode == "bubble-column":
            res = run_bubble_plant_scaleup(
                Q_plant_m3_h=Q_plant_m3_h,
                tau_min=ebct_min,
                Q_gas_plant_m3_h=Q_gas_plant_m3_h,
                aspect_ratio_H_D=r,
                electricity_cost=elec_cost,
                currency=currency,
                temp_C=temp_C,
            )
        else:
            kw = dict(fixed_kwargs or {})
            res = run_plant_scaleup(
                Q_plant_m3_h=Q_plant_m3_h,
                ebct_min=ebct_min,
                aspect_ratio_Z_D=r,
                electricity_cost=elec_cost,
                currency=currency,
                temp_C=temp_C,
                **kw,
            )
        res["ratio"] = r
        records.append(res)

    # Pick optimal geometry: highest aspect ratio keeping pressure gradient <= 10 kPa/m (or lowest gradient)
    safe = [rec for rec in records if rec["Plant_DeltaP_per_m_kPa"] <= 10.0]
    best = safe[-1] if safe else min(records, key=lambda x: x["Plant_DeltaP_per_m_kPa"])

    # Two-panel trade-off plot
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
    rs = [x["ratio"] for x in records]
    Ds = [x["Plant_Diameter_m"] for x in records]
    Zs = [x["Plant_Bed_Height_m"] for x in records]
    grads = [x["Plant_DeltaP_per_m_kPa"] for x in records]
    opex = [x["Annual_Pumping_OPEX"] for x in records]

    ax1.plot(rs, Ds, "o-", color="#1f77b4", lw=2, label="Vessel Diameter D (m)")
    ax1.plot(rs, Zs, "s--", color="#2ca02c", lw=2, label="Active Height Z (m)")
    ax1.axvline(best["ratio"], color="#d62728", linestyle=":", lw=1.5, label=f"Optimal Ratio = {best['ratio']:.1f}")
    ax1.set_xlabel("Aspect Ratio (Z/D or H/D)")
    ax1.set_ylabel("Vessel Dimension (m)")
    ax1.set_title("Commercial Vessel Geometry Trade-Off", fontsize=9.5)
    ax1.grid(True, alpha=0.3)
    ax1.legend(fontsize=8)

    ax2_t = ax2.twinx()
    p1 = ax2.plot(rs, grads, "o-", color="#ff7f0e", lw=2, label="Pressure Gradient (kPa/m)")
    p2 = ax2_t.plot(rs, opex, "^--", color="#9467bd", lw=2, label=f"Annual OPEX ({currency}/yr)")
    ax2.axhline(10.0, color="#d62728", linestyle="--", lw=1.0, alpha=0.7, label="Max Safe Limit (10 kPa/m)")
    ax2.axvline(best["ratio"], color="#d62728", linestyle=":", lw=1.5)
    ax2.set_xlabel("Aspect Ratio (Z/D or H/D)")
    ax2.set_ylabel("Pressure Gradient (kPa/m)", color="#ff7f0e")
    ax2_t.set_ylabel(f"Annual OPEX ({currency}/yr)", color="#9467bd")
    ax2.set_title("Hydraulic Gradient vs. Power OPEX", fontsize=9.5)
    ax2.grid(True, alpha=0.3)
    lines = p1 + p2
    ax2.legend(lines, [l.get_label() for l in lines], loc="upper left", fontsize=8)

    plt.tight_layout()
    os.makedirs(os.path.dirname(out_plot), exist_ok=True)
    plt.savefig(out_plot, dpi=300)
    plt.close(fig)
    print(f"[OPTIMIZER] Recommended aspect ratio {best['ratio']:.1f} (D={best['Plant_Diameter_m']} m, Z={best['Plant_Bed_Height_m']} m, {best['Plant_DeltaP_per_m_kPa']} kPa/m) -> {out_plot}")
    return {"best": best, "records": records, "plot": out_plot}
