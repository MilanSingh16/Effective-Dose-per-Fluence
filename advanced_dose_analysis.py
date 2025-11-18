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
    12900: "Gonads", 13000: "Gonads", # Testes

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
    13100: "Remainder"                            # Thymus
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
# === MODIFICATION START: New function to store theoretical K_air/Phi values ===
# =============================================================================
def get_theoretical_kerma_per_fluence(energy_mev):
    """
    Looks up the theoretical Air Kerma per Fluence (K_air/Phi)
    based on NIST mass energy-absorption coefficients.
    
    Calculation:
    (K_air/Phi) [Gy*cm^2] = E [MeV] * (1.6021766e-13 J/MeV) * (mu_en/rho [cm^2/g]) * (1000 g/kg)
    
    NIST (mu_en/rho) for Air, Dry:
    - 0.060 MeV: 0.03350 cm^2/g
    - 1.000 MeV: 0.02789 cm^2/g
    """
    K_AIR_TABLE = {
        # Energy : K_air/Phi (Gy*cm^2)
        0.1:   3.725E-13,  # 0.1 MeV
        1.0:   4.468E-12,  # 1.0 MeV
        10.0:  2.322E-11   # 10.0 MeV
    }

    if energy_mev not in K_AIR_TABLE:
        print(f"[WARNING] Exact energy {energy_mev} MeV not found in table.")
        raise ValueError(f"No theoretical K_air value for {energy_mev} MeV.")
    
    return K_AIR_TABLE[energy_mev]
# ===========================================================================
# === MODIFICATION END ===
# ===========================================================================


def get_beam_area_from_macro(macro_file_path):
    """Extracts the beam area in cm^2 from a Geant4 macro file."""
    if not os.path.exists(macro_file_path):
        raise FileNotFoundError(f"Macro file for area calculation not found: {macro_file_path}")
    with open(macro_file_path, 'r') as f: content = f.read()
    
    halfx = re.search(r"/gps/pos/halfx\s+([\d.]+)\s+cm", content)
    halfz = re.search(r"/gps/pos/halfz\s+([\d.]+)\s+cm", content)
    halfy = re.search(r"/gps/pos/halfy\s+([\d.]+)\s+cm", content) # Check for halfy too
    
    if halfx and halfz:
        # Case 1: Standard orientation (halfx * halfz)
        return (2 * float(halfx.group(1))) * (2 * float(halfz.group(1)))
    elif halfx and halfy:
        # Case 2: Rotated orientation (halfx * halfy)
        return (2 * float(halfx.group(1))) * (2 * float(halfy.group(1)))
    else:
        raise ValueError(f"Could not determine beam area from {macro_file_path} (looked for halfx/halfz or halfx/halfy)")
    
  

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
    print(f"TOTAL EFFECTIVE DOSE (E/Np)      {e_dose:.4e} Sv/source")
    print(f"ABSOLUTE UNCERTAINTY             {e_dose_abs_err:.4e} Sv/source")
    print(f"RELATIVE UNCERTAINTY                   {e_dose_rel_err:.2%}")
    print("=" * 80)
    
    return e_dose, e_dose_rel_err

def main():
    # =========================================================================
    # === MODIFICATION START: Updated argument checking and parsing ===
    # =========================================================================
    if len(sys.argv) != 4:
        print(f"Usage: python {sys.argv[0]} <phantom_out> <phantom_mac> <energy_MeV>")
        print(f"Example: python {sys.argv[0]} xray_1MeV.out xray.mac 1.0")
        sys.exit(1)
    
    phantom_file, phantom_macro, energy_str = sys.argv[1:4]
    
    try:
        energy_mev = float(energy_str)
    except ValueError:
        print(f"Error: Energy must be a number (e.g., 1.0), but got '{energy_str}'")
        sys.exit(1)
    # =========================================================================
    # === MODIFICATION END ===
    # =========================================================================

    try:
        print(f"Analyzing phantom file: {phantom_file}")
        with open(phantom_file, 'r') as f:
            phantom_content = f.read()
        
        num_events_phantom = parse_header(phantom_content)
        organ_data = parse_phantom_data(phantom_content)
        print(f"  - Found results for {num_events_phantom} events.")
        
        # This is E/Np (Effective Dose per Source Particle)
        effective_dose, e_dose_rel_err = calculate_effective_dose(organ_data)

        # =====================================================================
        # === MODIFICATION START: Use theoretical value for K_air/Phi ===
        # =====================================================================
        print(f"\nLooking up theoretical value for {energy_mev} MeV photons.")
        
        # This is K_air/Phi (Air Kerma per Fluence)
        kerma_per_fluence = get_theoretical_kerma_per_fluence(energy_mev)
        # Theoretical value has no *simulation* uncertainty
        kerma_rel_err = 0.0 
        
        print(f"  - Theoretical K_air/Phi: {kerma_per_fluence:.4e} Gy*cm^2")
        # =====================================================================
        # === MODIFICATION END ===
        # =====================================================================

    except (FileNotFoundError, ValueError) as e:
        print(f"Error: {e}")
        sys.exit(1)

    # =========================================================================
    # === MODIFICATION START: Remove kerma_mac parsing, update report ===
    # =========================================================================
    
    phantom_area_cm2 = get_beam_area_from_macro(phantom_macro)
    
    # This is E/Phi (Effective Dose per Fluence)
    e_dose_per_fluence = (effective_dose * phantom_area_cm2)

    if kerma_per_fluence == 0:
        print("\n[ERROR] Air kerma per fluence is zero."); sys.exit(1)
    
    # This is (E/Phi) / (K_air/Phi) = E/K_air
    conversion_coeff = e_dose_per_fluence / kerma_per_fluence
    # Since kerma_rel_err is 0, total_rel_err is just e_dose_rel_err
    total_rel_err = math.sqrt(e_dose_rel_err**2 + kerma_rel_err**2)

    print("\n" + "="*80 + "\n--- Calculation Transparency Report ---")
    print("--- Phantom Simulation Details (Numerator) ---")
    print(f"  - Input File:                  {phantom_file}")
    print(f"  - Macro File:                  {phantom_macro}")
    print(f"  - Total Events Simulated:      {num_events_phantom}")
    print(f"  - Beam Area (cm^2):            {phantom_area_cm2:.2f}")
    print(f"  - Effective Dose per Particle: {effective_dose:.4e} Sv/source")
    print(f"  - Simulation Uncertainty (E):  {e_dose_rel_err:.2%}")

    print("\n--- Theoretical Air Kerma Details (Denominator) ---")
    print(f"  - Photon Energy:               {energy_mev} MeV")
    print(f"  - Theoretical K_air per Fluence: {kerma_per_fluence:.4e} Gy*cm^2")
    print("    (Source: NIST mass energy-absorption coefficient)")

    print("\n--- Conversion Coefficient Calculation ---")
    print("  1. Effective Dose per Fluence (E/Phi)")
    print(f"     = (E per Particle) * (Beam Area)")
    print(f"     = {effective_dose:.4e} Sv/source * {phantom_area_cm2:.2f} cm^2")
    print(f"     = {e_dose_per_fluence:.4e} Sv*cm^2")
    
    print("\n  2. Conversion Coefficient (E/K_air)")
    print(f"     = (E/Phi) / (K_air/Phi)")
    print(f"     = {e_dose_per_fluence:.4e} Sv*cm^2 / {kerma_per_fluence:.4e} Gy*cm^2")
    print(f"     = {conversion_coeff:.4f} Sv/Gy")
    
    print("\n" + "="*80 + "\n--- Final Conversion Coefficient ---")
    print(f"Effective Dose per Air Kerma (E/K): {conversion_coeff:.4f} Sv/Gy")
    print(f"Propagated Relative Uncertainty:    {total_rel_err:.2%} (from phantom sim)")
    print("="*80)
    # =========================================================================
    # === MODIFICATION END ===
    # =========================================================================

if __name__ == "__main__":
    main()
