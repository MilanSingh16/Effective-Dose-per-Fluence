#!/usr/bin/env python3
"""
MIT License

Copyright (c) 2026 MilanSingh16

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""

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

        # --- CONVERT TO pSv*cm2 ---
        e_phi_pSv_cm2 = e_phi * 1e12

        # --- ERROR PROPAGATION ---
        # Relative error remains the same regardless of the constant scalar (1e12)
        if e_phi > 0:
            final_rel_err = e_phi_err / e_phi
        else:
            final_rel_err = 0.0

        print(f"Effective Dose per Fluence (E/Phi): {e_phi_pSv_cm2:.20e} pSv*cm2")
        print(f"Relative Error: {final_rel_err:.20e}")

        # Print for summarize_results.py regex parsing
        # output energy as string or scientific notation to prevent truncation of small values
        print(f"BATCH_RESULT: {energy_str} {e_phi_pSv_cm2:.20e} {final_rel_err:.20e}")
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()
