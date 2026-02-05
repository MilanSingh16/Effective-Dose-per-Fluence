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
    13701: "Bladder", 11002: "Oesophagus", 9500: "Liver", 13200: "Thyroid",
    # --- wT = 0.01 ---
    12201: "Skin", 12301: "Skin", 12401: "Skin", 12501: "Skin",
    1300: "Bone Surface", 1600: "Bone Surface", 1900: "Bone Surface", 2200: "Bone Surface",
    2400: "Bone Surface", 2600: "Bone Surface", 2800: "Bone Surface", 3100: "Bone Surface",
    3400: "Bone Surface", 3700: "Bone Surface", 3900: "Bone Surface", 4100: "Bone Surface",
    4300: "Bone Surface", 4500: "Bone Surface", 4700: "Bone Surface", 4900: "Bone Surface",
    5100: "Bone Surface", 5300: "Bone Surface", 5500: "Bone Surface",
    6100: "Brain", 12000: "Salivary Glands", 12100: "Salivary Glands",
    # --- wT = 0.12 (Remainder Tissues) ---
    100: "Remainder", 200: "Remainder", 303: "Remainder", 405: "Remainder",
    7000: "Remainder", 8700: "Remainder", 8900: "Remainder", 9000: "Remainder", 
    9100: "Remainder", 9200: "Remainder", 9300: "Remainder", 9400: "Remainder",
    10300: "Remainder", 10600: "Remainder", 10700: "Remainder", 10800: "Remainder", 
    10900: "Remainder", 11300: "Remainder", 11500: "Remainder", 7403: "Remainder",
    12700: "Remainder", 13100: "Remainder", 13900: "Remainder"
}

def parse_header(file_content):
    match = re.search(r"Number of event processed : (\d+)", file_content)
    if not match: 
        return 1
    return int(match.group(1))

def parse_phantom_data(file_content):
    organ_data = {}
    data_section = re.search(r"organ ID\|.*?Relative Error\n(.*)", file_content, re.DOTALL)
    if not data_section: 
        raise ValueError("Could not find organ data table.")
    
    for line in data_section.group(1).strip().split('\n'):
        if "====" in line: continue
        try:
            parts = line.split('|')
            organ_id = int(parts[0].strip())
            values = parts[1].split()
            # Mass (g), Energy (MeV), RelErr
            organ_data[organ_id] = {
                'mass_g': float(values[0]), 
                'energy_MeV': float(values[1]), 
                'rel_err': float(values[2])
            }
        except (ValueError, IndexError): continue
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
    
    # Log-Log Interpolation
    energies = sorted(NIST_DATA.keys())
    if energy_mev in NIST_DATA:
        mu = NIST_DATA[energy_mev]
    elif energy_mev < energies[0]:
        e1, e2 = energies[0], energies[1]
        y1, y2 = NIST_DATA[e1], NIST_DATA[e2]
        s = math.log(y2/y1) / math.log(e2/e1)
        mu = y1 * math.pow(energy_mev/e1, s)
    elif energy_mev > energies[-1]:
        e1, e2 = energies[-2], energies[-1]
        y1, y2 = NIST_DATA[e1], NIST_DATA[e2]
        s = math.log(y2/y1) / math.log(e2/e1)
        mu = y2 * math.pow(energy_mev/e2, s)
    else:
        for i in range(len(energies) - 1):
            if energies[i] < energy_mev < energies[i+1]:
                e1, e2 = energies[i], energies[i+1]
                y1, y2 = NIST_DATA[e1], NIST_DATA[e2]
                s = math.log(y2/y1) / math.log(e2/e1)
                mu = y1 * math.pow(energy_mev/e1, s)
                break
    
    # K = Phi * E * (mu_en/rho) * unit_conversion
    # MeV * (cm2/g) * (1.6e-13 J/MeV) * (1000 g/kg) = J/kg * cm2 = Gy * cm2
    return energy_mev * mu * 1.602176634e-10

def get_beam_area_from_macro(macro_path):
    with open(macro_path, 'r') as f: content = f.read()
    
    # Check for Circle
    radius = re.search(r"/gps/pos/radius\s+([\d.]+)\s+cm", content)
    if radius:
        return math.pi * (float(radius.group(1))**2)
        
    # Check for Rectangle/Square
    halfx = re.search(r"/gps/pos/halfx\s+([\d.]+)\s+cm", content)
    halfy = re.search(r"/gps/pos/half[yz]\s+([\d.]+)\s+cm", content) # Supports halfy or halfz
    
    if halfx and halfy:
        return (2 * float(halfx.group(1))) * (2 * float(halfy.group(1)))
        
    raise ValueError(f"Could not determine beam area from {macro_path}")

def calculate_effective_dose(organ_data, num_events):
    # 1. Sum Energy (MeV) per tissue
    tissue_sums = {t: {'energy_MeV': 0.0, 'mass_g': 0.0} for t in WT_FACTORS}
    for org_id, data in organ_data.items():
        t_name = ORGAN_MAP.get(org_id)
        if t_name:
            tissue_sums[t_name]['energy_MeV'] += data['energy_MeV']
            tissue_sums[t_name]['mass_g']     += data['mass_g']
            
    # 2. Convert to Dose (Gy) per Particle
    avg_tissue_doses_Sv = {}
    J_PER_MEV = 1.602176634e-13
    KG_PER_G = 1e-3
    
    for t, vals in tissue_sums.items():
        if vals['mass_g'] > 0:
            total_J = vals['energy_MeV'] * J_PER_MEV
            total_kg = vals['mass_g'] * KG_PER_G
            total_Gy = total_J / total_kg
            avg_tissue_doses_Sv[t] = total_Gy / num_events # Normalize here
        else:
            avg_tissue_doses_Sv[t] = 0.0
            
    # 3. Weighted Sum
    return sum(d * WT_FACTORS.get(t, 0) for t, d in avg_tissue_doses_Sv.items())

def main():
    if len(sys.argv) != 4:
        print(f"Usage: {sys.argv[0]} <phantom_out> <macro> <energy_MeV>")
        sys.exit(1)
        
    phantom_file, macro_file, energy_str = sys.argv[1:4]
    energy_mev = float(energy_str)
    
    try:
        with open(phantom_file, 'r') as f: content = f.read()
        num_events = parse_header(content)
        organ_data = parse_phantom_data(content)
        
        # Effective Dose per Particle (Sv/particle)
        e_dose_per_particle = calculate_effective_dose(organ_data, num_events)
        
        # Theoretical Air Kerma per Fluence (Gy * cm^2)
        k_air_per_fluence = get_theoretical_kerma_per_fluence(energy_mev)
        
        # Beam Area (cm^2)
        area = get_beam_area_from_macro(macro_file)
        
        # Final Conversion (Sv/Gy)
        # (Sv/particle * Area) / (K_air/Fluence)
        # = (Sv * cm^2) / (Gy * cm^2) = Sv/Gy
        conversion_factor = (e_dose_per_particle * area) / k_air_per_fluence
        
        print("\n" + "="*80)
        print(f"--- Analysis Report: {energy_mev} MeV ---")
        print(f"Events: {num_events} | Area: {area:.2f} cm2")
        print(f"E_dose/particle: {e_dose_per_particle:.4e} Sv")
        print(f"K_air/Phi:       {k_air_per_fluence:.4e} Gy*cm2")
        print(f"Effective Dose per Air Kerma (E/K): {conversion_factor:.4e} Sv/Gy")
        print("="*80)
        
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
