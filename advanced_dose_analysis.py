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
            organ_data[organ_id] = {
                'mass_g': float(vals[0]), 
                'energy_MeV': float(vals[1]),
            }
        except: continue
    return organ_data

def get_theoretical_kerma_per_fluence(energy_mev):
    # NIST Data (Energy in MeV -> mu_en/rho in cm^2/g)
    NIST_DATA = {
        0.001: 3.599E+03, 0.0015: 1.188E+03, 0.002: 5.262E+02, 0.003: 1.614E+02, 
        0.004: 7.636E+01, 0.005: 4.027E+01, 0.006: 2.341E+01, 0.008: 9.921E+00, 
        0.010: 4.639E+00, 0.015: 1.289E+00, 0.020: 5.352E-01, 0.030: 1.503E-01,
        0.040: 6.702E-02, 0.050: 4.102E-02, 0.060: 3.036E-02, 0.080: 2.404E-02, 
        0.100: 2.325E-02, 0.150: 2.494E-02, 0.200: 2.670E-02, 0.300: 2.870E-02, 
        0.400: 2.954E-02, 0.500: 2.964E-02, 0.600: 2.949E-02, 0.800: 2.879E-02,
        1.000: 2.789E-02, 1.250: 2.668E-02, 1.500: 2.547E-02, 2.000: 2.339E-02, 
        3.000: 2.053E-02, 4.000: 1.867E-02, 5.000: 1.737E-02, 6.000: 1.643E-02, 
        8.000: 1.517E-02, 10.00: 1.446E-02, 15.00: 1.346E-02, 20.00: 1.298E-02
    }
    
    sorted_energies = sorted(NIST_DATA.keys())
    
    # --- LOG-LOG INTERPOLATION ---
    if energy_mev in NIST_DATA:
        mu = NIST_DATA[energy_mev]
    elif energy_mev < sorted_energies[0]:
        # Extrapolate from first two points
        e1, e2 = sorted_energies[0], sorted_energies[1]
        y1, y2 = NIST_DATA[e1], NIST_DATA[e2]
        slope = math.log(y2/y1) / math.log(e2/e1)
        mu = y1 * math.pow(energy_mev/e1, slope)
    elif energy_mev > sorted_energies[-1]:
        # Extrapolate from last two points
        e1, e2 = sorted_energies[-2], sorted_energies[-1]
        y1, y2 = NIST_DATA[e1], NIST_DATA[e2]
        slope = math.log(y2/y1) / math.log(e2/e1)
        mu = y2 * math.pow(energy_mev/e2, slope)
    else:
        # Interpolate
        for i in range(len(sorted_energies)-1):
            if sorted_energies[i] < energy_mev < sorted_energies[i+1]:
                e1, e2 = sorted_energies[i], sorted_energies[i+1]
                y1, y2 = NIST_DATA[e1], NIST_DATA[e2]
                slope = math.log(y2/y1) / math.log(e2/e1)
                mu = y1 * math.pow(energy_mev/e1, slope)
                break
                
    # Convert mu_en/rho (cm^2/g) to Energy/Fluence (Gy * cm^2)
    # Unit Conv: MeV * 1.602e-13 J/MeV * 1000 g/kg = 1.602e-10
    return energy_mev * mu * 1.602176634e-10

def get_beam_area_from_macro(macro_path):
    try:
        with open(macro_path, 'r') as f: content = f.read()
        halfx = re.search(r"/gps/pos/halfx\s+([\d.]+)\s+([a-zA-Z]+)", content)
        halfy = re.search(r"/gps/pos/halfy\s+([\d.]+)\s+([a-zA-Z]+)", content)
        if halfx and halfy:
            val_x = float(halfx.group(1))
            val_y = float(halfy.group(1))
            if "mm" in halfx.group(2): val_x /= 10.0
            if "mm" in halfy.group(2): val_y /= 10.0
            return (2.0 * val_x) * (2.0 * val_y)
    except: pass
    return 1.0

def calculate_effective_dose(organ_data, num_events):
    # Sum Energy per Tissue
    temp_doses = {}
    for org_id, data in organ_data.items():
        t_name = ORGAN_MAP.get(org_id)
        if t_name:
            if t_name not in temp_doses: 
                temp_doses[t_name] = {'energy': 0.0, 'mass': 0.0}
            temp_doses[t_name]['energy'] += data['energy_MeV']
            temp_doses[t_name]['mass'] += data['mass_g']

    # Convert to Dose (Sv per particle)
    final_doses = {}
    J_PER_MEV = 1.602176634e-13
    KG_PER_G = 1e-3
    
    for t, d in temp_doses.items():
        if d['mass'] > 0:
            total_J = d['energy'] * J_PER_MEV
            total_kg = d['mass'] * KG_PER_G
            dose_Gy = total_J / total_kg
            final_doses[t] = dose_Gy / num_events

    # Remainder Arithmetic Mean
    remainder_keys = [k for k in final_doses.keys() if k.startswith("Remainder_")]
    if remainder_keys:
        final_doses["Remainder"] = sum(final_doses[k] for k in remainder_keys) / len(remainder_keys)
    else:
        final_doses["Remainder"] = 0.0

    # Weighted Sum (Effective Dose)
    e_dose = 0.0
    for t in WT_FACTORS:
        dose = final_doses.get(t, 0.0)
        e_dose += dose * WT_FACTORS[t]
        
    return e_dose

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
        
        e_dose_per_particle = calculate_effective_dose(organ_data, num_events)
        k_air_per_fluence = get_theoretical_kerma_per_fluence(energy_mev)
        area = get_beam_area_from_macro(macro_file)
        
        conversion = 0.0
        if k_air_per_fluence > 0:
            conversion = (e_dose_per_particle * area) / k_air_per_fluence
            
        print(f"Effective Dose per Air Kerma (E/K): {conversion:.6e} Sv/Gy")
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()
