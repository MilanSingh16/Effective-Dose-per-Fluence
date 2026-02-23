#!/usr/bin/env python3
import sys
import re
import math
import os

# --- ICRP 103 Tissue Weighting Factors ---
WT_FACTORS = {
    "Stomach": 0.12, "Colon": 0.12, "Lung": 0.12, "Bone Marrow": 0.12,
    "Breast": 0.12, "Gonads": 0.08, "Bladder": 0.04, "Oesophagus": 0.04,
    "Liver": 0.04, "Thyroid": 0.04, "Skin": 0.01, "Bone Surface": 0.01,
    "Brain": 0.01, "Salivary Glands": 0.01, "Remainder": 0.12,
}

# --- Detailed Organ Mapping ---
ORGAN_MAP = {
    7203: "Stomach", 7602: "Colon", 7802: "Colon", 8002: "Colon", 8202: "Colon", 8402: "Colon",
    9700: "Lung", 9900: "Lung",
    1400: "Bone Marrow", 1700: "Bone Marrow", 2000: "Bone Marrow", 2300: "Bone Marrow",
    2500: "Bone Marrow", 2700: "Bone Marrow", 2900: "Bone Marrow", 3200: "Bone Marrow",
    3500: "Bone Marrow", 3800: "Bone Marrow", 4000: "Bone Marrow", 4200: "Bone Marrow",
    4400: "Bone Marrow", 4600: "Bone Marrow", 4800: "Bone Marrow", 5000: "Bone Marrow",
    5200: "Bone Marrow", 5400: "Bone Marrow", 5600: "Bone Marrow",
    6300: "Breast", 6500: "Breast",
    12900: "Gonads", 13000: "Gonads", 11900: "Gonads", 12000: "Gonads",
    13701: "Bladder", 11002: "Oesophagus", 9500: "Liver", 13200: "Thyroid",
    12201: "Skin", 12301: "Skin", 12401: "Skin", 12501: "Skin",
    1300: "Bone Surface", 1600: "Bone Surface", 1900: "Bone Surface", 2200: "Bone Surface",
    2400: "Bone Surface", 2600: "Bone Surface", 2800: "Bone Surface", 3100: "Bone Surface",
    3400: "Bone Surface", 3700: "Bone Surface", 3900: "Bone Surface", 4100: "Bone Surface",
    4300: "Bone Surface", 4500: "Bone Surface", 4700: "Bone Surface", 4900: "Bone Surface",
    5100: "Bone Surface", 5300: "Bone Surface", 5500: "Bone Surface", 6100: "Brain",
    12000: "Salivary Glands", 12100: "Salivary Glands",
    # Remainder Tissues
    100: "Remainder_Adrenals", 200: "Remainder_Adrenals",
    303: "Remainder_ET", 405: "Remainder_ET", 7000: "Remainder_GallBladder",
    8700: "Remainder_Heart", 8900: "Remainder_Kidney", 9000: "Remainder_Kidney", 
    9100: "Remainder_Kidney", 9200: "Remainder_Kidney", 9300: "Remainder_Kidney", 
    9400: "Remainder_Kidney", 10300: "Remainder_LymphNodes",
    10600: "Remainder_Muscle", 10700: "Remainder_Muscle", 10800: "Remainder_Muscle", 
    10900: "Remainder_Muscle", 11300: "Remainder_Pancreas", 11500: "Remainder_Prostate",
    13900: "Remainder_Uterus", 7403: "Remainder_SmallIntestine", 12700: "Remainder_Spleen",
    13100: "Remainder_Thymus"
}

# --- NIST AIR MASS ENERGY-ABSORPTION COEFFICIENTS ---
# Energy (MeV) : mu_en/rho (cm^2/g) for Air
# List format handles identical boundary conditions (e.g. edge at 3.2029 keV) 
NIST_AIR_MU_EN_RHO = [
    (1.00000E-03, 3.599E+03),
    (1.50000E-03, 1.188E+03),
    (2.00000E-03, 5.262E+02),
    (3.00000E-03, 1.614E+02),
    (3.20290E-03, 1.330E+02),
    (3.20290E-03, 1.460E+02),
    (4.00000E-03, 7.636E+01),
    (5.00000E-03, 3.931E+01),
    (6.00000E-03, 2.270E+01),
    (8.00000E-03, 9.446E+00),
    (1.00000E-02, 4.742E+00),
    (1.50000E-02, 1.334E+00),
    (2.00000E-02, 5.389E-01),
    (3.00000E-02, 1.537E-01),
    (4.00000E-02, 6.833E-02),
    (5.00000E-02, 4.098E-02),
    (6.00000E-02, 3.041E-02),
    (8.00000E-02, 2.407E-02),
    (1.00000E-01, 2.325E-02),
    (1.50000E-01, 2.496E-02),
    (2.00000E-01, 2.672E-02),
    (3.00000E-01, 2.872E-02),
    (4.00000E-01, 2.949E-02),
    (5.00000E-01, 2.966E-02),
    (6.00000E-01, 2.953E-02),
    (8.00000E-01, 2.882E-02),
    (1.00000E+00, 2.789E-02),
    (1.25000E+00, 2.666E-02),
    (1.50000E+00, 2.547E-02),
    (2.00000E+00, 2.345E-02),
    (3.00000E+00, 2.057E-02),
    (4.00000E+00, 1.870E-02),
    (5.00000E+00, 1.740E-02),
    (6.00000E+00, 1.647E-02),
    (8.00000E+00, 1.525E-02),
    (1.00000E+01, 1.450E-02),
    (1.50000E+01, 1.353E-02),
    (2.00000E+01, 1.311E-02)
]

def get_air_mu_en_rho(energy_MeV):
    # Boundary logic
    if energy_MeV <= NIST_AIR_MU_EN_RHO[0][0]: return NIST_AIR_MU_EN_RHO[0][1]
    if energy_MeV >= NIST_AIR_MU_EN_RHO[-1][0]: return NIST_AIR_MU_EN_RHO[-1][1]
    
    # Log-log interpolation
    for i in range(len(NIST_AIR_MU_EN_RHO)-1):
        e1, v1 = NIST_AIR_MU_EN_RHO[i]
        e2, v2 = NIST_AIR_MU_EN_RHO[i+1]
        
        # If it falls between these two energies
        if e1 <= energy_MeV <= e2:
            # Check edge cases specifically (like identical energy boundaries for absorption edges)
            if e1 == e2:
                # If you hit an edge exactly, it defaults to returning the higher edge parameter
                return v2 
            
            l_e = math.log(energy_MeV)
            l_e1 = math.log(e1)
            l_e2 = math.log(e2)
            l_v1 = math.log(v1)
            l_v2 = math.log(v2)
            
            slope = (l_v2 - l_v1) / (l_e2 - l_e1)
            l_v = l_v1 + slope * (l_e - l_e1)
            return math.exp(l_v)
            
    return 0.0

def calculate_air_kerma_per_fluence(energy_MeV):
    """
    Calculates Ka/Phi in Gy*cm^2
    Ka/Phi = E [MeV] * mu_en/rho [cm^2/g] * 1.602176634e-10
    """
    mu_en_rho = get_air_mu_en_rho(energy_MeV)
    return energy_MeV * mu_en_rho * 1.602176634e-10

def parse_header(file_content):
    match = re.search(r"Number of event processed : (\d+)", file_content)
    if not match: return 1
    return int(match.group(1))

def parse_phantom_data(file_content):
    organ_data = {}
    data_section = re.search(r"organ ID\|.*?Relative Error\n(.*)", file_content, re.DOTALL)
    if not data_section: return {}
    
    for line in data_section.group(1).strip().split('\n'):
        if "====" in line: continue
        try:
            parts = line.split('|')
            organ_id = int(parts[0].strip())
            vals = parts[1].split()
            # vals[0]: mass (g), vals[1]: energy (MeV), vals[2]: relative error
            mass_g = float(vals[0])
            energy_MeV = float(vals[1])
            rel_error = float(vals[2]) if len(vals) > 2 else 0.0

            organ_data[organ_id] = {
                'mass_g': mass_g,
                'energy_MeV': energy_MeV,
                'rel_error': rel_error
            }
        except: continue
    return organ_data

def get_beam_area_from_macro(macro_path):
    try:
        with open(macro_path, 'r') as f: content = f.read()

        # 1. Check for Plane Source (AP / PA)
        halfx = re.search(r"/gps/pos/halfx\s+([\d.]+)\s+([a-zA-Z]+)", content)
        halfy = re.search(r"/gps/pos/halfy\s+([\d.]+)\s+([a-zA-Z]+)", content)
        if halfx and halfy:
            val_x = float(halfx.group(1))
            val_y = float(halfy.group(1))
            if "mm" in halfx.group(2): val_x /= 10.0
            if "mm" in halfy.group(2): val_y /= 10.0
            return (2.0 * val_x) * (2.0 * val_y)

        # 2. Check for Spherical Source (ISO)
        radius = re.search(r"/gps/pos/radius\s+([\d.]+)\s+([a-zA-Z]+)", content)
        if radius:
            val_r = float(radius.group(1))
            if "mm" in radius.group(2): val_r /= 10.0
            # Fluence normalization area for an inward cosine sphere is pi * r^2
            return math.pi * (val_r ** 2)

    except: pass
    return 1.0

def calculate_effective_dose(organ_data, num_events):
    temp_doses = {}
    # Structure: tissue_name -> {'energy': total_MeV, 'mass': total_g, 'abs_err_sq': sum_sq_abs_error_MeV}

    for org_id, data in organ_data.items():
        t_name = ORGAN_MAP.get(org_id)
        if t_name:
            if t_name not in temp_doses: 
                temp_doses[t_name] = {'energy': 0.0, 'mass': 0.0, 'abs_err_sq': 0.0}

            e_val = data['energy_MeV']
            rel_err = data['rel_error']
            # Absolute Error in Energy = Energy * Relative Error
            abs_err = e_val * rel_err

            temp_doses[t_name]['energy'] += e_val
            temp_doses[t_name]['mass'] += data['mass_g']
            # Error Propagation: Sum of squares of absolute errors (assuming independent)
            temp_doses[t_name]['abs_err_sq'] += abs_err * abs_err

    final_doses = {} # Stores (Dose_Gy_per_Particle, Abs_Error_Gy_per_Particle)
    J_PER_MEV = 1.602176634e-13
    KG_PER_G = 1e-3
    
    for t, d in temp_doses.items():
        if d['mass'] > 0:
            total_J = d['energy'] * J_PER_MEV
            total_kg = d['mass'] * KG_PER_G

            # Dose per particle
            dose_Gy_total = total_J / total_kg # Total dose over all events
            dose_per_particle = dose_Gy_total / num_events

            # Error propagation for dose
            # Abs Err (J) = sqrt(sum_sq_abs_err_MeV) * J_PER_MEV
            abs_err_J = math.sqrt(d['abs_err_sq']) * J_PER_MEV
            abs_err_Gy_total = abs_err_J / total_kg
            abs_err_per_particle = abs_err_Gy_total / num_events

            final_doses[t] = (dose_per_particle, abs_err_per_particle)

    # Handle Remainder Tissues
    remainder_keys = [k for k in final_doses.keys() if k.startswith("Remainder_")]
    if remainder_keys:
        # Remainder is arithmetic mean of its components
        sum_dose = 0.0
        sum_err_sq = 0.0
        for k in remainder_keys:
            d_val, d_err = final_doses[k]
            sum_dose += d_val
            sum_err_sq += d_err * d_err

        rem_dose = sum_dose / len(remainder_keys)
        # Error of mean: sqrt(sum(errors^2)) / N
        rem_err = math.sqrt(sum_err_sq) / len(remainder_keys)
        final_doses["Remainder"] = (rem_dose, rem_err)
    else:
        final_doses["Remainder"] = (0.0, 0.0)

    e_dose = 0.0
    e_dose_err_sq = 0.0

    for t in WT_FACTORS:
        dose_data = final_doses.get(t, (0.0, 0.0))
        d_val = dose_data[0]
        d_err = dose_data[1]
        wt = WT_FACTORS[t]

        e_dose += d_val * wt
        # Error propagation: (Wt * err)^2
        e_dose_err_sq += (d_err * wt) ** 2

    e_dose_err = math.sqrt(e_dose_err_sq)
        
    return e_dose, e_dose_err

def main():
    if len(sys.argv) < 4:
        print("Usage: script.py <out_file> <macro> <energy_MeV>")
        sys.exit(1)
        
    phantom_file, macro_file, energy_str = sys.argv[1:4]
    energy_mev = float(energy_str)
    
    try:
        with open(phantom_file, 'r') as f: content = f.read()
        num_events = parse_header(content)
        organ_data = parse_phantom_data(content)
        
        # Effective Dose per Particle (E) and Absolute Error
        e_dose_per_particle, e_dose_abs_err = calculate_effective_dose(organ_data, num_events)
        
        # Beam Area (A)
        area = get_beam_area_from_macro(macro_file)
        
        # --- CALCULATION: E/Phi = E * Area ---
        e_phi = e_dose_per_particle * area
        e_phi_err = e_dose_abs_err * area # Absolute error scaled by constant area
        
        # --- CALCULATION: Air Kerma per Fluence ---
        ka_phi = calculate_air_kerma_per_fluence(energy_mev)
        
        # --- FINAL: Effective Dose per Air Kerma ---
        if ka_phi > 0:
            conversion = e_phi / ka_phi
            # Relative Error of Result = Relative Error of E_Phi
            # (Assuming negligible error in ka_phi and area)
            if e_phi > 0:
                final_rel_err = e_phi_err / e_phi
            else:
                final_rel_err = 0.0
        else:
            conversion = 0.0
            final_rel_err = 0.0
            
        print(f"Effective Dose per Fluence (E/Phi): {e_phi:.6e} Sv*cm2")
        print(f"Effective Dose per Air Kerma (E/Ka): {conversion:.6f} Sv/Gy")
        print(f"Relative Error: {final_rel_err:.6f}")
        # Print for run.py regex parsing
        print(f"BATCH_RESULT: {energy_mev} {conversion} {final_rel_err}")
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()
