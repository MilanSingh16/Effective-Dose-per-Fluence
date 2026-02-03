#!/usr/bin/env python3
import sys
import re
import math
import os

# --- ICRP 103 Tissue Weighting Factors (wT) ---
WT_FACTORS = {
    "Stomach": 0.12, "Colon": 0.12, "Lung": 0.12, "Bone Marrow": 0.12,
    "Breast": 0.12, "Gonads": 0.08, "Bladder": 0.04, "Oesophagus": 0.04,
    "Liver": 0.04, "Thyroid": 0.04, "Skin": 0.01, "Bone Surface": 0.01,
    "Brain": 0.01, "Salivary Glands": 0.01, "Remainder": 0.12,
}

# --- Organ Groupings (ICRP 145 IDs mapped to ICRP 103 Tissues) ---
ORGAN_MAP = {
    # --- wT = 0.12 ---
    7203: "Stomach",
    7602: "Colon", 7802: "Colon", 8002: "Colon", 8202: "Colon", 8402: "Colon",
    9700: "Lung", 9900: "Lung",
    1400: "Bone Marrow", 1700: "Bone Marrow", 2000: "Bone Marrow", 2300: "Bone Marrow",
    2500: "Bone Marrow", 2700: "Bone Marrow", 2900: "Bone Marrow", 3200: "Bone Marrow",
    3500: "Bone Marrow", 3800: "Bone Marrow", 4000: "Bone Marrow", 4200: "Bone Marrow",
    4400: "Bone Marrow", 4600: "Bone Marrow", 4800: "Bone Marrow", 5000: "Bone Marrow",
    5200: "Bone Marrow", 5400: "Bone Marrow", 5600: "Bone Marrow",
    6300: "Breast", 6500: "Breast",

    # --- wT = 0.08 ---
    12900: "Gonads", 13000: "Gonads", # Testes (Male)
    11900: "Gonads", 12000: "Gonads", # Ovaries (Female)

    # --- wT = 0.04 ---
    13701: "Bladder",
    11002: "Oesophagus",
    9500: "Liver",
    13200: "Thyroid",

    # --- wT = 0.01 ---
    12201: "Skin", 12301: "Skin", 12401: "Skin", 12501: "Skin",
    1300: "Bone Surface", 1600: "Bone Surface", 1900: "Bone Surface", 2200: "Bone Surface",
    2400: "Bone Surface", 2600: "Bone Surface", 2800: "Bone Surface", 3100: "Bone Surface",
    3400: "Bone Surface", 3700: "Bone Surface", 3900: "Bone Surface", 4100: "Bone Surface",
    4300: "Bone Surface", 4500: "Bone Surface", 4700: "Bone Surface", 4900: "Bone Surface",
    5100: "Bone Surface", 5300: "Bone Surface", 5500: "Bone Surface",
    6100: "Brain",
    12000: "Salivary Glands", 12100: "Salivary Glands",

    # --- wT = 0.12 (Remainder Tissues) ---
    100: "Remainder", 200: "Remainder",           # Adrenals
    303: "Remainder", 405: "Remainder",           # Extrathoracic (ET) region
    7000: "Remainder",                            # Gall bladder wall
    8700: "Remainder",                            # Heart wall
    8900: "Remainder", 9000: "Remainder", 9100: "Remainder", # Kidney Left
    9200: "Remainder", 9300: "Remainder", 9400: "Remainder", # Kidney Right
    10300: "Remainder",                           # Lymphatic nodes
    10600: "Remainder", 10700: "Remainder", 10800: "Remainder", 10900: "Remainder", # Muscle
    11300: "Remainder",                           # Pancreas
    11500: "Remainder",                           # Prostate
    7403: "Remainder",                            # Small intestine wall
    12700: "Remainder",                           # Spleen
    13100: "Remainder",                           # Thymus
    13900: "Remainder"                            # Uterus (Female)
}

def parse_header(file_content):
    match = re.search(r"Number of event processed : (\d+)", file_content)
    if not match: raise ValueError("Could not find number of events in file header.")
    return int(match.group(1))

def parse_phantom_data(file_content):
    organ_data = {}
    data_section = re.search(r"organ ID\|.*?Relative Error\n(.*)", file_content, re.DOTALL)
    if not data_section: raise ValueError("Could not find organ data table in phantom output.")
    for line in data_section.group(1).strip().split('\n'):
        if "====" in line: continue
        try:
            parts = line.split('|'); organ_id = int(parts[0].strip()); values = parts[1].split()
            organ_data[organ_id] = {'mass': float(values[0]), 'dose': float(values[1]), 'err': float(values[2])}
        except (ValueError, IndexError): continue
    return organ_data

# =============================================================================
# === NIST Calculation Engine ===
# =============================================================================
def get_theoretical_kerma_per_fluence(energy_mev):
    """
    Calculates K_air/Phi using NIST Mass Energy-Absorption Coefficients (mu_en/rho).
    Formula: (K/Phi) = E * (mu_en/rho) * 1.6021766e-10 Gy*cm^2
    Interpolation: Log-Log.
    """
    # NIST DATA: Energy (MeV) -> mu_en/rho (cm^2/g)
    NIST_DATA = {
        0.001: 3.599E+03, 0.0015: 1.188E+03, 0.002: 5.262E+02, 
        0.003: 1.614E+02, 0.004: 7.636E+01,  0.005: 4.027E+01,
        0.006: 2.341E+01, 0.008: 9.921E+00,  0.010: 4.639E+00,
        0.015: 1.289E+00, 0.020: 5.352E-01,  0.030: 1.503E-01,
        0.040: 6.702E-02, 0.050: 4.102E-02,  0.060: 3.036E-02,
        0.080: 2.404E-02, 0.100: 2.325E-02,  0.150: 2.494E-02,
        0.200: 2.670E-02, 0.300: 2.870E-02,  0.400: 2.954E-02,
        0.500: 2.964E-02, 0.600: 2.949E-02,  0.800: 2.879E-02,
        1.000: 2.789E-02, 1.250: 2.668E-02,  1.500: 2.547E-02, 
        2.000: 2.339E-02, 3.000: 2.053E-02,  4.000: 1.867E-02, 
        5.000: 1.737E-02, 6.000: 1.643E-02,  8.000: 1.517E-02, 
        10.00: 1.446E-02, 15.00: 1.346E-02,  20.00: 1.298E-02
    }

    energies = sorted(NIST_DATA.keys())
    
    if energy_mev in NIST_DATA:
        mu_en_rho = NIST_DATA[energy_mev]
    elif energy_mev < energies[0]:
        e1, e2 = energies[0], energies[1]
        y1, y2 = NIST_DATA[e1], NIST_DATA[e2]
        slope = math.log(y2/y1) / math.log(e2/e1)
        mu_en_rho = y1 * math.pow(energy_mev/e1, slope)
    elif energy_mev > energies[-1]:
        e1, e2 = energies[-2], energies[-1]
        y1, y2 = NIST_DATA[e1], NIST_DATA[e2]
        slope = math.log(y2/y1) / math.log(e2/e1)
        mu_en_rho = y2 * math.pow(energy_mev/e2, slope)
    else:
        for i in range(len(energies) - 1):
            if energies[i] < energy_mev < energies[i+1]:
                e1, e2 = energies[i], energies[i+1]
                y1, y2 = NIST_DATA[e1], NIST_DATA[e2]
                slope = math.log(y2/y1) / math.log(e2/e1)
                mu_en_rho = y1 * math.pow(energy_mev/e1, slope)
                break
    
    k_air_per_flu = energy_mev * mu_en_rho * 1.602176634e-10
    return k_air_per_flu
# ===========================================================================

def get_beam_area_from_macro(macro_file_path):
    """
    Parses dimensions from macro.
    FIX: Now accepts EITHER halfy OR halfz for the second dimension.
    """
    if not os.path.exists(macro_file_path):
        raise FileNotFoundError(f"Macro file not found: {macro_file_path}")
    with open(macro_file_path, 'r') as f: content = f.read()
    
    halfx = re.search(r"/gps/pos/halfx\s+([\d.]+)\s+cm", content)
    
    # Check for halfy OR halfz (to handle different rotation setups)
    half_dim2 = re.search(r"/gps/pos/half[yz]\s+([\d.]+)\s+cm", content)
    
    if not halfx or not half_dim2:
        raise ValueError(f"Could not determine beam area from {macro_file_path}. Found halfx={halfx}, half2={half_dim2}")
    
    # Area = Width * Height = (2*halfx) * (2*half_dim2)
    return (2 * float(halfx.group(1))) * (2 * float(half_dim2.group(1)))

def calculate_effective_dose(organ_data):
    tissue_doses = {t: {'dose': 0.0, 'mass': 0.0, 'err_sq_sum': 0.0} for t in WT_FACTORS}
    for org_id, data in organ_data.items():
        t_name = ORGAN_MAP.get(org_id)
        if t_name:
            tissue_doses[t_name]['dose'] += data['dose'] * data['mass']
            tissue_doses[t_name]['mass'] += data['mass']
            tissue_doses[t_name]['err_sq_sum'] += (data['dose'] * data['err'] * data['mass'])**2
    
    avg_tissue_doses = {}
    for t, d in tissue_doses.items():
        if d['mass'] > 0:
            avg_dose = d['dose'] / d['mass']
            abs_err = math.sqrt(d['err_sq_sum']) / d['mass']
            rel_err = abs_err / avg_dose if avg_dose > 0 else 1.0
            avg_tissue_doses[t] = {'dose': avg_dose, 'err': rel_err}
        else:
            avg_tissue_doses[t] = {'dose': 0.0, 'err': 1.0}
    
    e_dose = sum(d['dose'] * WT_FACTORS.get(t, 0) for t, d in avg_tissue_doses.items())
    e_dose_err_sq = sum((d['dose'] * WT_FACTORS.get(t, 0) * d['err'])**2 for t, d in avg_tissue_doses.items())
    e_dose_abs_err = math.sqrt(e_dose_err_sq)
    e_dose_rel_err = e_dose_abs_err / e_dose if e_dose > 0 else 1.0
    
    return e_dose, e_dose_rel_err

def main():
    if len(sys.argv) != 4:
        print(f"Usage: python {sys.argv[0]} <phantom_out> <phantom_mac> <energy_MeV>")
        sys.exit(1)
    
    phantom_file, phantom_macro, energy_str = sys.argv[1:4]
    
    try:
        energy_mev = float(energy_str)
    except ValueError:
        print(f"Error: Energy must be a number, got '{energy_str}'")
        sys.exit(1)

    try:
        # 1. Parse Simulation Results
        with open(phantom_file, 'r') as f:
            phantom_content = f.read()
        num_events = parse_header(phantom_content)
        organ_data = parse_phantom_data(phantom_content)
        effective_dose, e_dose_rel_err = calculate_effective_dose(organ_data)

        # 2. Get Theoretical Air Kerma (Interpolated)
        kerma_per_fluence = get_theoretical_kerma_per_fluence(energy_mev)
        
        # 3. Calculate Final Result
        phantom_area_cm2 = get_beam_area_from_macro(phantom_macro)
        e_dose_per_fluence = (effective_dose * phantom_area_cm2)
        conversion_coeff = e_dose_per_fluence / kerma_per_fluence
        
        total_rel_err = e_dose_rel_err 

        # 4. Output Results
        print("\n" + "="*80)
        print(f"--- Analysis Report: {energy_mev} MeV ---")
        print(f"Effective Dose per Particle: {effective_dose:.4e} Sv/source")
        print(f"Theoretical K_air/Phi:       {kerma_per_fluence:.4e} Gy*cm^2")
        print(f"Effective Dose per Air Kerma (E/K): {conversion_coeff:.4e} Sv/Gy")
        print(f"Uncertainty:                        {total_rel_err:.2%}")
        print("="*80)

    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
