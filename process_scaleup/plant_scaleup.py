import math
import numpy as np

def water_properties(temp_C=20.0):
    T_K = temp_C + 273.15
    rho = 1000.0 * (1.0 - ((temp_C - 3.9863) ** 2) / 508929.2 * (temp_C + 288.9414) / (temp_C + 68.12963))
    mu = 2.414e-5 * (10.0 ** (247.8 / (T_K - 140.0)))
    sig = max(0.0757 - 0.000151 * temp_C, 0.04)
    return float(rho), float(mu), float(sig)

def run_plant_scaleup(Q_plant_m3_h, C0_mg_L, ebct_min, Qe_mg_g, qb_mg_g, bulk_density_kg_m3, dp_mm, porosity, aspect_ratio_Z_D=2.5, pump_efficiency=0.75, electricity_cost=0.12, currency="EUR", temp_C=20.0, regen_time_h=2.0):
    rho, mu, _ = water_properties(temp_C)
    Q_s = Q_plant_m3_h / 3600.0
    V = Q_s * ebct_min * 60.0
    D = ((4.0 * V) / (math.pi * aspect_ratio_Z_D)) ** (1.0 / 3.0)
    Z = aspect_ratio_Z_D * D
    U0 = Q_s / (math.pi * (D / 2.0) ** 2)
    mass = V * bulk_density_kg_m3
    load = (Q_plant_m3_h * C0_mg_L) / 1000.0
    tb = ((mass * qb_mg_g) / 1e3) / load if load > 0 else 0.0
    te = ((mass * Qe_mg_g) / 1e3) / load if load > 0 else 0.0
    nv = 1 + max(1, math.ceil(regen_time_h / tb)) if tb > 0 else 2
    dp_m = dp_mm / 1000.0
    dP = ((150.0 * mu * U0 / dp_m**2) * ((1 - porosity)**2 / porosity**3) + (1.75 * rho * U0**2 / dp_m) * ((1 - porosity) / porosity**3)) * Z
    kw = (Q_s * dP) / (pump_efficiency * 1000.0)
    return {"Q_plant_m3_h": round(Q_plant_m3_h, 2), "Plant_Diameter_m": round(D, 2), "Plant_Bed_Height_m": round(Z, 2), "Media_Inventory_kg": round(mass, 1), "N_Vessels_Train": int(nv), "Breakthrough_Cycle_h": round(tb, 3), "Saturation_Cycle_h": round(te, 3), "Plant_DeltaP_kPa": round(dP / 1000.0, 2), "Plant_DeltaP_per_m_kPa": round((dP / 1000.0) / max(Z, 1e-6), 2), "Pump_Power_kW": round(kw, 3), "Annual_Pumping_OPEX": round(kw * 8760.0 * electricity_cost, 2), "Currency": currency}

def run_bubble_plant_scaleup(Q_plant_m3_h, tau_min, Q_gas_plant_m3_h=None, aspect_ratio_H_D=4.0, pump_efficiency=0.75, electricity_cost=0.12, currency="EUR", temp_C=20.0):
    rho, mu, sig = water_properties(temp_C)
    Ql, Qg = Q_plant_m3_h / 3600.0, (Q_gas_plant_m3_h if Q_gas_plant_m3_h is not None else Q_plant_m3_h) / 3600.0
    V = Ql * tau_min * 60.0
    D = ((4.0 * V) / (np.pi * aspect_ratio_H_D)) ** (1.0 / 3.0)
    Z = aspect_ratio_H_D * D
    U0 = Qg / (np.pi * (D / 2.0) ** 2)
    reg = "Bubbly" if U0 < 0.03 else ("Transition" if U0 < 0.05 else "Churn-Turbulent")
    eg = min(max(0.672 * ((U0 * mu / sig)**0.578) * (((mu**4) * 9.81 / (rho * sig**3))**-0.131) * ((1.205 / rho)**0.062) * ((1.81e-5 / mu)**0.107), 0.0), 0.65)
    dP = rho * 9.81 * Z
    kw = (max(Ql, Qg) * dP) / (pump_efficiency * 1000.0)
    return {"Q_plant_m3_h": round(Q_plant_m3_h, 2), "Plant_Diameter_m": round(D, 2), "Plant_Bed_Height_m": round(Z, 2), "Plant_Expanded_Height_m": round(Z / max(1.0 - eg, 0.1), 2), "Plant_U0_m_s": round(U0, 5), "Plant_Regime": reg, "Plant_eps_g": round(eg, 4), "Plant_kLa_h": round(0.32 * (U0**0.70) * 3600.0, 1), "Plant_DeltaP_kPa": round(dP / 1000.0, 2), "Plant_DeltaP_per_m_kPa": round((dP / 1000.0) / max(Z, 1e-6), 2), "Pump_Power_kW": round(kw, 3), "Annual_Pumping_OPEX": round(kw * 8760.0 * electricity_cost, 2), "Currency": currency}


def run_batch_plant_scaleup(
    Q_plant_m3_h,
    C0_mg_L,
    qmax_mg_g,
    KL_L_mg,
    target_removal_pct=90.0,
    contact_time_min=60.0,
    mixing_power_kw_m3=0.15,
    electricity_cost=0.12,
    currency="EUR",
):
    """Sizes an industrial batch/slurry agitated adsorption tank & PAC dosage from Langmuir isotherm."""
    rem_frac = min(max(target_removal_pct / 100.0, 0.01), 0.999)
    Ce_target = C0_mg_L * (1.0 - rem_frac)
    qe_at_Ce = (qmax_mg_g * KL_L_mg * Ce_target) / (1.0 + KL_L_mg * Ce_target) if (qmax_mg_g * KL_L_mg) > 0 else 0.1
    dose_g_m3 = ((C0_mg_L - Ce_target) / max(qe_at_Ce, 1e-6))
    dose_kg_h = (dose_g_m3 * Q_plant_m3_h) / 1000.0

    V_tank_m3 = (Q_plant_m3_h / 60.0) * contact_time_min
    D_tank_m = ((4.0 * V_tank_m3) / (math.pi * 1.2)) ** (1.0 / 3.0)
    H_tank_m = 1.2 * D_tank_m

    agitator_kw = V_tank_m3 * mixing_power_kw_m3
    annual_opex = agitator_kw * 8760.0 * electricity_cost

    print(f"[BATCH SCALE-UP] Tank D={D_tank_m:.2f} m, H={H_tank_m:.2f} m (V={V_tank_m3:.2f} m3) | Dose={dose_g_m3:.1f} g/m3 ({dose_kg_h:.2f} kg/h) | Power={agitator_kw:.2f} kW | OPEX={currency} {annual_opex:.2f}/yr")
    return {
        "Is_Batch_Plant": True,
        "Q_plant_m3_h": round(Q_plant_m3_h, 2),
        "Plant_Diameter_m": round(D_tank_m, 2),
        "Plant_Bed_Height_m": round(H_tank_m, 2),
        "Plant_Tank_Vol_m3": round(V_tank_m3, 2),
        "Target_Removal_pct": round(target_removal_pct, 1),
        "Batch_Dose_g_m3": round(dose_g_m3, 1),
        "Batch_Dose_kg_h": round(dose_kg_h, 2),
        "Contact_Time_min": round(contact_time_min, 1),
        "Pump_Power_kW": round(agitator_kw, 3),
        "Annual_Pumping_OPEX": round(annual_opex, 2),
        "Currency": currency,
    }
