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

# --- Detailed Organ Mapping (Splits Remainder for Correct Averaging) ---
ORGAN_MAP = {
    7203: "Stomach", 7602: "Colon", 7802: "Colon", 8002: "Colon", 8202: "Colon", 8402: "Colon",
    9700: "Lung", 9900: "Lung",
    1400: "Bone Marrow", 1700: "Bone Marrow", 2000: "Bone Marrow", 2300: "Bone Marrow",
    2500: "Bone Marrow", 2700: "Bone Marrow", 2900: "Bone Marrow", 3200: "Bone Marrow",
    3500: "Bone Marrow", 3800: "Bone Marrow", 4000: "Bone Marrow", 4200: "Bone Marrow",
    4400: "Bone Marrow", 4600: "Bone Marrow", 4800: "Bone Marrow", 5000: "Bone Marrow",
    5200: "Bone Marrow", 5400: "Bone Marrow", 5600: "Bone Marrow",
    6300: "Breast", 6500: "Breast",
    12900: "Gonads", 13000: "Gonads", 11100: "Gonads", 11200: "Gonads",
    13701: "Bladder", 11002: "Oesophagus", 9500: "Liver", 13200: "Thyroid",
    12201: "Skin", 12301: "Skin", 12401: "Skin", 12501: "Skin",
    1300: "Bone Surface", 1600: "Bone Surface", 1900: "Bone Surface", 2200: "Bone Surface",
    2400: "Bone Surface", 2600: "Bone Surface", 2800: "Bone Surface", 3100: "Bone Surface",
    3400: "Bone Surface", 3700: "Bone Surface", 3900: "Bone Surface", 4100: "Bone Surface",
    4300: "Bone Surface", 4500: "Bone Surface", 4700: "Bone Surface", 4900: "Bone Surface",
    5100: "Bone Surface", 5300: "Bone Surface", 5500: "Bone Surface", 6100: "Brain",
    12000: "Salivary Glands", 12100: "Salivary Glands",
    # --- Split Remainder Tissues ---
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

def get_theoretical_kerma_per_fluence(energy_mev):
    # NIST Data for Air
    NIST_DATA = { 
        1.00000E-03: 3.599E+03, 1.00000E-02: 4.742E+00, 0.06: 3.041E-02, 
        0.1: 2.325E-02, 1.0: 2.789E-02, 5.0: 1.740E-02, 10.0: 1.450E-02 
    }
    # Interpolation logic
    sorted_energies = sorted(NIST_DATA.keys())
    if energy_mev in NIST_DATA: mu = NIST_DATA[energy_mev]
    else:
        e_low, e_high = 0.0, 0.0
        for e in sorted_energies:
            if e > energy_mev: e_high = e; break
            e_low = e
        mu = NIST_DATA[e_low] + (energy_mev - e_low) * (NIST_DATA[e_high] - NIST_DATA[e_low]) / (e_high - e_low)
    
    UNIT_CONV = 1.6021766e-10
    return energy_mev * mu * UNIT_CONV

def get_beam_area_from_macro(macro_path):
    try:
        with open(macro_path, 'r') as f: content = f.read()
        halfx = re.search(r"/gps/pos/halfx\s+([\d.]+)\s+([a-zA-Z]+)", content)
        halfy = re.search(r"/gps/pos/halfy\s+([\d.]+)\s+([a-zA-Z]+)", content)
        if halfx and halfy:
            val_x = float(halfx.group(1)); val_y = float(halfy.group(1))
            if "mm" in halfx.group(2): val_x /= 10.0
            if "mm" in halfy.group(2): val_y /= 10.0
            return (2.0 * val_x) * (2.0 * val_y)
    except: pass
    return 1.0

def calculate_effective_dose(organ_data):
    temp_doses = {}
    for org_id, data in organ_data.items():
        t_name = ORGAN_MAP.get(org_id)
        if t_name:
            if t_name not in temp_doses: temp_doses[t_name] = {'energy': 0.0, 'mass': 0.0}
            temp_doses[t_name]['energy'] += data['dose'] * data['mass']
            temp_doses[t_name]['mass'] += data['mass']

    final_doses = {}
    for t, d in temp_doses.items():
        if d['mass'] > 0: final_doses[t] = d['energy'] / d['mass']

    # --- CRITICAL: ARITHMETIC MEAN FOR REMAINDER ---
    remainder_keys = [k for k in final_doses.keys() if k.startswith("Remainder_")]
    if remainder_keys:
        print(f"DEBUG: Found {len(remainder_keys)} Remainder tissues for averaging.")
        final_doses["Remainder"] = sum(final_doses[k] for k in remainder_keys) / len(remainder_keys)
    else:
        final_doses["Remainder"] = 0.0

    print("-" * 60)
    print(f"{'Tissue':<20} {'Avg Dose (Gy/src)':<20} {'wT':<10}")
    e_dose = 0.0
    for t in WT_FACTORS:
        dose = final_doses.get(t, 0.0)
        e_dose += dose * WT_FACTORS[t]
        print(f"{t:<20} {dose:<20.4e} {WT_FACTORS[t]:<10.2f}")
    print("-" * 60)
    return e_dose

def main():
    if len(sys.argv) < 4: sys.exit(1)
    phantom_file, macro_file, energy_str = sys.argv[1:4]
    
    with open(phantom_file, 'r') as f: 
        organ_data = {}
        for line in f:
            if "|" in line and "organ" not in line:
                try: p=line.split('|'); organ_data[int(p[0])]={'mass':float(p[1].split()[0]), 'dose':float(p[1].split()[1])}
                except: pass

    e_dose = calculate_effective_dose(organ_data)
    k_air = get_theoretical_kerma_per_fluence(float(energy_str))
    area = get_beam_area_from_macro(macro_file)
    
    conversion = (e_dose * area) / k_air if k_air > 0 else 0
    print(f"BATCH_RESULT: {float(energy_str):.6e} {conversion:.6e}")

if __name__ == "__main__":
    main()
