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

# --- Organ Groupings ---
ORGAN_MAP = {
    7203: "Stomach", 7602: "Colon", 7802: "Colon", 8002: "Colon", 8202: "Colon", 8402: "Colon",
    9700: "Lung", 9900: "Lung", 1400: "Bone Marrow", 1700: "Bone Marrow", 2000: "Bone Marrow",
    2300: "Bone Marrow", 2500: "Bone Marrow", 2700: "Bone Marrow", 2900: "Bone Marrow",
    3200: "Bone Marrow", 3500: "Bone Marrow", 3800: "Bone Marrow", 4000: "Bone Marrow",
    4200: "Bone Marrow", 4400: "Bone Marrow", 4600: "Bone Marrow", 4800: "Bone Marrow",
    5000: "Bone Marrow", 5200: "Bone Marrow", 5400: "Bone Marrow", 5600: "Bone Marrow",
    6300: "Breast", 6500: "Breast", 12900: "Gonads", 13000: "Gonads", 13701: "Bladder",
    11002: "Oesophagus", 9500: "Liver", 13200: "Thyroid", 12201: "Skin", 12301: "Skin",
    12401: "Skin", 12501: "Skin", 1300: "Bone Surface", 1600: "Bone Surface", 1900: "Bone Surface",
    2200: "Bone Surface", 2400: "Bone Surface", 2600: "Bone Surface", 2800: "Bone Surface",
    3100: "Bone Surface", 3400: "Bone Surface", 3700: "Bone Surface", 3900: "Bone Surface",
    4100: "Bone Surface", 4300: "Bone Surface", 4500: "Bone Surface", 4700: "Bone Surface",
    4900: "Bone Surface", 5100: "Bone Surface", 5300: "Bone Surface", 5500: "Bone Surface",
    6100: "Brain", 12000: "Salivary Glands", 12100: "Salivary Glands", 100: "Remainder",
    200: "Remainder", 7000: "Remainder", 8700: "Remainder", 10300: "Remainder",
    11300: "Remainder", 12700: "Remainder", 13100: "Remainder",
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

def parse_kerma_data(file_content):
    kerma = re.search(r"Air Kerma per source particle: ([\d.eE+-]+) Gy/source", file_content)
    err = re.search(r"Relative Error: ([\d.eE+-]+)", file_content)
    if not kerma or not err: raise ValueError("Could not find kerma and/or error in kerma output.")
    return float(kerma.group(1)), float(err.group(1))

def get_beam_area_from_macro(macro_file_path):
    """Extracts the beam area in cm^2 from a Geant4 macro file."""
    if not os.path.exists(macro_file_path):
        raise FileNotFoundError(f"Macro file for area calculation not found: {macro_file_path}")
    with open(macro_file_path, 'r') as f: content = f.read()
    
    halfx = re.search(r"/gps/pos/halfx\s+([\d.]+)\s+cm", content)
    halfz = re.search(r"/gps/pos/halfz\s+([\d.]+)\s+cm", content)
    
    if not halfx or not halfz: raise ValueError(f"Could not determine beam area from {macro_file_path}")
    
    # Area = (2 * halfx) * (2 * halfz)
    return (2 * float(halfx.group(1))) * (2 * float(halfz.group(1)))

def calculate_effective_dose(organ_data):
    """Calculates the total effective dose and provides a detailed breakdown."""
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
    
    print("\n" + "="*80)
    print("--- Tissue Doses and Contributions to Effective Dose ---")
    print(f"{'Tissue':<20} {'Avg Dose (Gy/src)':<22} {'wT':<10} {'E Contrib. (Sv/src)':<25}")
    print("-" * 80)
    for tissue, data in sorted(avg_tissue_doses.items(), key=lambda item: WT_FACTORS.get(item[0], 0), reverse=True):
         wT = WT_FACTORS.get(tissue, 0)
         contribution = data['dose'] * wT
         print(f"{tissue:<20} {data['dose']:<22.4e} {wT:<10.2f} {contribution:<25.4e}")
    print("-" * 80)
    print(f"TOTAL EFFECTIVE DOSE             {e_dose:.4e} Sv/source")
    print(f"ABSOLUTE UNCERTAINTY             {e_dose_abs_err:.4e} Sv/source")
    print(f"RELATIVE UNCERTAINTY                   {e_dose_rel_err:.2%}")
    print("=" * 80)
    
    return e_dose, e_dose_rel_err

def main():
    if len(sys.argv) != 5:
        print(f"Usage: python {sys.argv[0]} <phantom_out> <kerma_out> <phantom_mac> <kerma_mac>"); sys.exit(1)
    phantom_file, kerma_file, phantom_macro, kerma_macro = sys.argv[1:5]

    try:
        print(f"Analyzing phantom file: {phantom_file}"); phantom_content = open(phantom_file, 'r').read()
        num_events_phantom = parse_header(phantom_content); organ_data = parse_phantom_data(phantom_content)
        print(f"  - Found results for {num_events_phantom} events.")
        effective_dose, e_dose_rel_err = calculate_effective_dose(organ_data)

        print(f"\nAnalyzing air kerma file: {kerma_file}"); kerma_content = open(kerma_file, 'r').read()
        num_events_kerma = parse_header(kerma_content); air_kerma, kerma_rel_err = parse_kerma_data(kerma_content)
        print(f"  - Found results for {num_events_kerma} events.")
    except (FileNotFoundError, ValueError) as e:
        print(f"Error: {e}"); sys.exit(1)

    phantom_area_cm2 = get_beam_area_from_macro(phantom_macro)
    kerma_area_cm2 = get_beam_area_from_macro(kerma_macro)
    
    e_dose_per_fluence = (effective_dose * phantom_area_cm2)
    kerma_per_fluence = (air_kerma * kerma_area_cm2)

    if kerma_per_fluence == 0: print("\n[ERROR] Air kerma per fluence is zero."); sys.exit(1)
    
    conversion_coeff = e_dose_per_fluence / kerma_per_fluence
    total_rel_err = math.sqrt(e_dose_rel_err**2 + kerma_rel_err**2)

    print("\n" + "="*80 + "\n--- Calculation Transparency Report ---")
    print(f"{'Parameter':<35} {'Phantom Run':<25} {'Air Kerma Run':<25}")
    print("-" * 80)
    print(f"{'1. Total Events Simulated':<35} {num_events_phantom:<25d} {num_events_kerma:<25d}")
    print(f"{'2. Beam Area (cm^2)':<35} {phantom_area_cm2:<25.2f} {kerma_area_cm2:<25.2f}")
    print(f"{'3. Result per Source Particle':<35} {effective_dose:<25.4e} Sv/source {air_kerma:<25.4e} Gy/source")
    print("-" * 80)
    print("Calculation Steps:")
    print("  a. Dose per Fluence = (Result per Source Particle) * (Beam Area)")
    print(f"     - Phantom: {effective_dose:.4e} * {phantom_area_cm2:.2f} = {e_dose_per_fluence:.4e} Sv*cm^2")
    print(f"     - Air Kerma: {air_kerma:.4e} * {kerma_area_cm2:.2f} = {kerma_per_fluence:.4e} Gy*cm^2")
    print("\n  b. Conversion Coefficient = (Dose per Fluence) / (Air Kerma per Fluence)")
    print(f"     - E/K_air = {e_dose_per_fluence:.4e} / {kerma_per_fluence:.4e} = {conversion_coeff:.4f} Sv/Gy")
    print("\n" + "="*80 + "\n--- Final Conversion Coefficient ---")
    print(f"Effective Dose per Air Kerma (E/K): {conversion_coeff:.4f} Sv/Gy")
    print(f"Propagated Relative Uncertainty:    {total_rel_err:.2%}")
    print("="*80)

if __name__ == "__main__":
    main()

