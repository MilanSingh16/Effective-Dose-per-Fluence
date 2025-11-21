#!/usr/bin/env python3
import sys
import re
import math
import os

# --- ICRP 103 Tissue Weighting Factors ---
# Note: Remainder is handled specially
WT_FACTORS = {
    "Stomach": 0.12, "Colon": 0.12, "Lung": 0.12, "Bone Marrow": 0.12,
    "Breast": 0.12, "Gonads": 0.08, "Bladder": 0.04, "Oesophagus": 0.04,
    "Liver": 0.04, "Thyroid": 0.04, "Skin": 0.01, "Bone Surface": 0.01,
    "Brain": 0.01, "Salivary Glands": 0.01, "Remainder": 0.12,
}

# --- Organ Mapping (ICRP 145 IDs) ---
# We map Remainder organs to unique keys first (e.g., "Remainder_Thymus") 
# so we can calculate their individual doses before averaging.
ORGAN_MAP = {
    # --- Standard Organs ---
    7203: "Stomach",
    7602: "Colon", 7802: "Colon", 8002: "Colon", 8202: "Colon", 8402: "Colon",
    9700: "Lung", 9900: "Lung",
    1400: "Bone Marrow", 1700: "Bone Marrow", 2000: "Bone Marrow", 2300: "Bone Marrow",
    2500: "Bone Marrow", 2700: "Bone Marrow", 2900: "Bone Marrow", 3200: "Bone Marrow",
    3500: "Bone Marrow", 3800: "Bone Marrow", 4000: "Bone Marrow", 4200: "Bone Marrow",
    4400: "Bone Marrow", 4600: "Bone Marrow", 4800: "Bone Marrow", 5000: "Bone Marrow",
    5200: "Bone Marrow", 5400: "Bone Marrow", 5600: "Bone Marrow",
    6300: "Breast", 6500: "Breast",
    
    # --- FIX: ADD OVARIES (Female Gonads) ---
    12900: "Gonads", 13000: "Gonads", # Testes (Male)
    11100: "Gonads", 11200: "Gonads", # Ovaries (Female)
    # ----------------------------------------

    13701: "Bladder",
    11002: "Oesophagus",
    9500: "Liver",
    13200: "Thyroid",
    12201: "Skin", 12301: "Skin", 12401: "Skin", 12501: "Skin",
    1300: "Bone Surface", 1600: "Bone Surface", 1900: "Bone Surface", 2200: "Bone Surface",
    2400: "Bone Surface", 2600: "Bone Surface", 2800: "Bone Surface", 3100: "Bone Surface",
    3400: "Bone Surface", 3700: "Bone Surface", 3900: "Bone Surface", 4100: "Bone Surface",
    4300: "Bone Surface", 4500: "Bone Surface", 4700: "Bone Surface", 4900: "Bone Surface",
    5100: "Bone Surface", 5300: "Bone Surface", 5500: "Bone Surface", 6100: "Brain",
    12000: "Salivary Glands", 12100: "Salivary Glands",

    # --- Remainder Tissues ---
    100: "Remainder_Adrenals", 200: "Remainder_Adrenals",
    303: "Remainder_ET", 405: "Remainder_ET",
    7000: "Remainder_GallBladder",
    8700: "Remainder_Heart",
    8900: "Remainder_Kidney", 9000: "Remainder_Kidney", 9100: "Remainder_Kidney",
    9200: "Remainder_Kidney", 9300: "Remainder_Kidney", 9400: "Remainder_Kidney",
    10300: "Remainder_LymphNodes",
    10600: "Remainder_Muscle", 10700: "Remainder_Muscle", 10800: "Remainder_Muscle", 10900: "Remainder_Muscle",
    11300: "Remainder_Pancreas",
    11500: "Remainder_Prostate", # Male Only
    13900: "Remainder_Uterus",   # Female Only
    7403: "Remainder_SmallIntestine",
    12700: "Remainder_Spleen",
    13100: "Remainder_Thymus",
    11200: "Remainder_OralMucosa" # Often approximated or omitted if undefined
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

def get_theoretical_kerma_per_fluence(energy_mev):
    K_AIR_TABLE = { 0.1: 3.725E-13, 1.0: 4.468E-12, 10.0: 2.322E-11 }
    if energy_mev not in K_AIR_TABLE:
        print(f"[WARNING] Exact energy {energy_mev} MeV not found in table.")
        raise ValueError(f"No theoretical K_air value for {energy_mev} MeV.")
    return K_AIR_TABLE[energy_mev]

def get_beam_area_from_macro(macro_file_path):
    if not os.path.exists(macro_file_path):
        raise FileNotFoundError(f"Macro file for area calculation not found: {macro_file_path}")
    with open(macro_file_path, 'r') as f: content = f.read()
    
    halfx = re.search(r"/gps/pos/halfx\s+([\d.]+)\s+cm", content)
    halfz = re.search(r"/gps/pos/halfz\s+([\d.]+)\s+cm", content)
    halfy = re.search(r"/gps/pos/halfy\s+([\d.]+)\s+cm", content)
    
    if halfx and halfz: return (2 * float(halfx.group(1))) * (2 * float(halfz.group(1)))
    elif halfx and halfy: return (2 * float(halfx.group(1))) * (2 * float(halfy.group(1)))
    else: raise ValueError(f"Could not determine beam area from {macro_file_path}")

def calculate_effective_dose(organ_data):
    # 1. Aggregate Energy and Mass for each unique key
    temp_doses = {}
    for org_id, data in organ_data.items():
        t_name = ORGAN_MAP.get(org_id)
        if t_name:
            if t_name not in temp_doses: temp_doses[t_name] = {'energy': 0.0, 'mass': 0.0}
            temp_doses[t_name]['energy'] += data['dose'] * data['mass']
            temp_doses[t_name]['mass'] += data['mass']

    # 2. Calculate Dose (Gy) for each key
    final_doses = {}
    for t, d in temp_doses.items():
        if d['mass'] > 0: final_doses[t] = d['energy'] / d['mass']
        else: final_doses[t] = 0.0

    # 3. Handle Remainder specifically (Arithmetic Mean of Remainder Organs)
    remainder_keys = [k for k in final_doses.keys() if k.startswith("Remainder_")]
    if remainder_keys:
        print(f"DEBUG: Found {len(remainder_keys)} Remainder tissues for averaging.")
        avg_remainder_dose = sum(final_doses[k] for k in remainder_keys) / len(remainder_keys)
        final_doses["Remainder"] = avg_remainder_dose
        for k in remainder_keys: del final_doses[k] # Remove individual parts
    else:
        final_doses["Remainder"] = 0.0

    # 4. Calculate Effective Dose
    e_dose = sum(final_doses.get(t, 0) * w for t, w in WT_FACTORS.items())
    
    print("\n" + "="*80)
    print("--- Tissue Doses and Contributions to Effective Dose ---")
    print(f"{'Tissue':<20} {'Avg Dose (Gy/src)':<22} {'wT':<10} {'E Contrib. (Sv/src)':<25}")
    print("-" * 80)
    for tissue in sorted(WT_FACTORS.keys()):
         dose = final_doses.get(tissue, 0.0)
         wT = WT_FACTORS[tissue]
         contrib = dose * wT
         print(f"{tissue:<20} {dose:<22.4e} {wT:<10.2f} {contrib:<25.4e}")
    print("-" * 80)
    print(f"TOTAL EFFECTIVE DOSE (E/Np)      {e_dose:.4e} Sv/source")
    print("=" * 80)
    
    return e_dose

def main():
    if len(sys.argv) != 4:
        print(f"Usage: python {sys.argv[0]} <phantom_out> <phantom_mac> <energy_MeV>")
        sys.exit(1)
    
    phantom_file, phantom_macro, energy_str = sys.argv[1:4]
    energy_mev = float(energy_str)

    print(f"Analyzing phantom file: {phantom_file}")
    with open(phantom_file, 'r') as f: content = f.read()
    num_events = parse_header(content)
    organ_data = parse_phantom_data(content)
    
    e_dose = calculate_effective_dose(organ_data)
    
    print(f"\nLooking up theoretical value for {energy_mev} MeV photons.")
    kerma_fluence = get_theoretical_kerma_per_fluence(energy_mev)
    print(f"  - Theoretical K_air/Phi: {kerma_fluence:.4e} Gy*cm^2")
    
    area = get_beam_area_from_macro(phantom_macro)
    e_dose_fluence = e_dose * area
    conv_coeff = e_dose_fluence / kerma_fluence
    
    print("\n" + "="*80 + "\n--- Final Conversion Coefficient ---")
    print(f"Effective Dose per Air Kerma (E/K): {conv_coeff:.4f} Sv/Gy")
    print("="*80)

if __name__ == "__main__":
    main()
