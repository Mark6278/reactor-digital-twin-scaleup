def compute_gas_liquid_kLa(gas_holdup=0.08, bubble_diameter_m=0.003, kL_m_s=2.5e-4):
    """
    Computes specific interfacial area 'a' (1/m) and volumetric mass-transfer
    coefficient 'kLa' (1/s) from simulated gas holdup and Sauter mean bubble diameter.
    """
    interfacial_area = (6.0 * gas_holdup) / bubble_diameter_m
    kLa = kL_m_s * interfacial_area
    return interfacial_area, kLa


if __name__ == "__main__":
    a, kla = compute_gas_liquid_kLa(gas_holdup=0.08, bubble_diameter_m=0.003)
    print(f"Specific Interfacial Area (a): {a:.2f} m^-1 | Volumetric Mass Transfer (kLa): {kla:.4f} s^-1")
