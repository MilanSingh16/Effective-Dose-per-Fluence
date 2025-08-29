import re
import sys
import math
import argparse

# ICRP 103 tissue weighting factors (wT) and organ/tissue IDs
ICRP_103_TISSUES = {
    'Stomach':       {'wT': 0.12, 'ids': [7200, 7201, 7202, 7203, 7300]},
    'Colon':         {'wT': 0.12, 'ids': [7600, 7601, 7602, 7700, 7800, 7801, 7802, 7900, 8000, 8001, 8002, 8100, 8200, 8201, 8202, 8300, 8400, 8401, 8402, 8500, 8600]},
    'Lung':          {'wT': 0.12, 'ids': [9700, 9900]},
    'Bone Marrow':   {'wT': 0.12, 'ids': [1400, 1500, 1700, 1800, 2000, 2100, 2300, 2500, 2700, 2900, 3000, 3200, 3300, 3500, 3600, 3800, 4000, 4200, 4400, 4600, 4800, 5000, 5200, 5400, 5600]},
    'Breast':        {'wT': 0.12, 'ids': [6200, 6300, 6400, 6500]},
    'Gonads':        {'wT': 0.08, 'ids': [12900, 13000]},
    'Bladder':       {'wT': 0.04, 'ids': [13700, 13701, 13800]},
    'Oesophagus':    {'wT': 0.04, 'ids': [11000, 11001, 11002, 11003]},
    'Liver':         {'wT': 0.04, 'ids': [9500]},
    'Thyroid':       {'wT': 0.04, 'ids': [13200]},
    'Skin':          {'wT': 0.01, 'ids': [12200, 12201, 12300, 12301, 12400, 12401, 12500, 12501]},
    'Bone Surface':  {'wT': 0.01, 'ids': [1300, 1600, 1900, 2200, 2400, 2600, 2800, 3100, 3400, 3700, 3900, 4100, 4300, 4500, 4700, 4900, 5100, 5300, 5500]},
    'Brain':         {'wT': 0.01, 'ids': [6100]},
    'Salivary Glands': {'wT': 0.01, 'ids': [12000, 12100]},
    'Remainder': {
        'wT': 0.12,
        'ids': [
            100, 200, 300, 301, 302, 303, 400, 401, 402, 403, 404, 405, 700, 800, 801, 802, 803, 804, 805, 806, 807, 808, 
            7000, 7100, 8700, 8800, 8900, 9000, 9100, 9200, 9300, 9400, 10000, 10100, 10200, 10300, 10400, 10500, 
            10600, 10700, 10800, 10900, 500, 501, 600, 11300, 11500, 7400, 7401, 7402, 7403, 7500, 7501, 12700, 13100
        ]
    }
}

def get_tissue_name(organ_id):
    """Finds the ICRP 103 tissue name for a given Geant4 organ ID."""
    for tissue, data in ICRP_103_TISSUES.items():
        if organ_id in data['ids']:
            return tissue
    return None

def parse_geant4_output(file_path):
    """A robust parser for Geant4 output files that handles both file types."""
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()
    except FileNotFoundError:
        print(f"Error: File not found at '{file_path}'")
        return None

    content_str = "".join(lines)
    events_pattern = re.search(r"Number of event processed\s*:\s*(\d+)", content_str, re.IGNORECASE)
    num_events = int(events_pattern.group(1)) if events_pattern else 0

    # =================================================================================
    #          *** FIX: REGEX PATTERN CORRECTED TO MATCH GEANT4 OUTPUT ***
    # =================================================================================
    # The text now matches "Air Kerma per source particle:" exactly.
    kerma_pattern = re.search(r"Air Kerma per source particle:\s*([\d\.eE\+\-]+)", content_str, re.IGNORECASE)
    error_pattern = re.search(r"Relative Error:\s*([\d\.]+)", content_str, re.IGNORECASE)
    
    if kerma_pattern and error_pattern:
        kerma = float(kerma_pattern.group(1))
        rel_error = float(error_pattern.group(1))
        return {'type': 'kerma', 'data': (kerma, rel_error), 'events': num_events}

    header_pattern = re.compile(r"organ ID\s*\|\s*Organ Mass", re.IGNORECASE)
    header_index = -1
    for i, line in enumerate(lines):
        if header_pattern.search(line):
            header_index = i
            break
            
    if header_index == -1:
        print(f"Error: Could not find results table header in '{file_path}'.")
        return None

    organ_data = []
    row_pattern = re.compile(r"^\s*(\d+)\s*\|\s*([\d\.]+)\s+([\d\.eE\+\-]+)\s+([\d\.]+)")
    for i in range(header_index + 1, len(lines)):
        line = lines[i]
        match = row_pattern.search(line)
        if match:
            organ_id, mass_g, dose_gy, rel_error = match.groups()
            tissue_name = get_tissue_name(int(organ_id))
            if tissue_name:
                organ_data.append({
                    'id': int(organ_id), 'mass_g': float(mass_g), 'dose_gy': float(dose_gy),
                    'rel_error': float(rel_error), 'tissue': tissue_name
                })
        elif "====" in line:
            break
    
    if not organ_data:
        print(f"Error: Found table header in '{file_path}' but could not parse any data rows.")
        return None
        
    return {'type': 'phantom', 'data': organ_data, 'events': num_events}

def calculate_effective_dose(organ_data):
    """Calculates effective dose and its uncertainty from organ dose data."""
    tissue_doses = {t: {'mass': 0, 'dose_x_mass': 0, 'var_dose_x_mass_sq': 0} for t in ICRP_103_TISSUES}

    for organ in organ_data:
        t_name = organ['tissue']
        mass_kg = organ['mass_g'] / 1000.0
        abs_error_gy = organ['rel_error'] * organ['dose_gy']
        var_dose_gy_sq = abs_error_gy**2
        
        tissue_doses[t_name]['mass'] += mass_kg
        tissue_doses[t_name]['dose_x_mass'] += organ['dose_gy'] * mass_kg
        tissue_doses[t_name]['var_dose_x_mass_sq'] += var_dose_gy_sq * (mass_kg**2)

    effective_dose_sv = 0.0
    variance_eff_dose_sv2 = 0.0
    
    print("\n" + "="*80)
    print("--- Tissue Doses and Contributions to Effective Dose ---")
    print(f"{'Tissue':<20} {'Avg Dose (mGy/src)':<22} {'wT':<10} {'E Contrib. (uSv/src)':<25}")
    print("-" * 80)

    for tissue, data in tissue_doses.items():
        total_mass = data['mass']
        avg_dose_gy = data['dose_x_mass'] / total_mass if total_mass > 0 else 0
        var_avg_dose_gy2 = data['var_dose_x_mass_sq'] / (total_mass**2) if total_mass > 0 else 0
        
        wT = ICRP_103_TISSUES[tissue]['wT']
        wR = 1.0 # Radiation weighting factor for photons
        
        contribution_sv = avg_dose_gy * wT * wR
        effective_dose_sv += contribution_sv
        variance_eff_dose_sv2 += (wT**2) * (wR**2) * var_avg_dose_gy2
        
        print(f"{tissue:<20} {avg_dose_gy*1000:<22.4e} {wT:<10.2f} {contribution_sv*1e6:<25.4e}")

    abs_error_eff_dose_sv = math.sqrt(variance_eff_dose_sv2)
    rel_error_eff_dose = abs_error_eff_dose_sv / effective_dose_sv if effective_dose_sv > 0 else 0
    
    print("-" * 80)
    print(f"{'TOTAL EFFECTIVE DOSE':<25} {effective_dose_sv*1e6:>17.4e} uSv/source")
    print(f"{'ABSOLUTE UNCERTAINTY':<25} {abs_error_eff_dose_sv*1e6:>17.4e} uSv/source")
    print(f"{'RELATIVE UNCERTAINTY':<25} {rel_error_eff_dose*100:>17.2f} %")
    print("="*80 + "\n")
    
    return effective_dose_sv, rel_error_eff_dose

def main():
    parser = argparse.ArgumentParser(description="Calculate effective dose and conversion coefficients from Geant4 output.")
    parser.add_argument('phantom_file', help="Path to the output file from the phantom simulation.")
    parser.add_argument('kerma_file', help="Path to the output file from the air kerma simulation.")
    args = parser.parse_args()

    # Process phantom simulation output
    print(f"Analyzing phantom file: {args.phantom_file}")
    phantom_result = parse_geant4_output(args.phantom_file)
    if not phantom_result or phantom_result['type'] != 'phantom':
        sys.exit(1)
    
    print(f"  - Found results for {phantom_result['events']} events.")
    effective_dose, rel_err_eff_dose = calculate_effective_dose(phantom_result['data'])

    # Process air kerma simulation output
    print(f"Analyzing air kerma file: {args.kerma_file}")
    kerma_result = parse_geant4_output(args.kerma_file)
    if not kerma_result or kerma_result['type'] != 'kerma':
        sys.exit(1)
    
    print(f"  - Found results for {kerma_result['events']} events.")
    air_kerma, rel_err_kerma = kerma_result['data']
    print(f"  - Air Kerma: {air_kerma:.4e} Gy/source")
    print(f"  - Relative Error: {rel_err_kerma*100:.2f} %")

    if air_kerma > 0:
        conv_coeff = effective_dose / air_kerma
        rel_err_conv_coeff = math.sqrt(rel_err_eff_dose**2 + rel_err_kerma**2)
        abs_err_conv_coeff = conv_coeff * rel_err_conv_coeff
        
        print("\n" + "="*80)
        print("--- Final Conversion Coefficient ---")
        print(f"Effective Dose per Air Kerma (E/K): {conv_coeff:.4f} Sv/Gy")
        print(f"Propagated Absolute Uncertainty:    {abs_err_conv_coeff:.4f} Sv/Gy")
        print(f"Propagated Relative Uncertainty:    {rel_err_conv_coeff*100:.2f} %")
        print("="*80 + "\n")

if __name__ == "__main__":
    main()
