#!/usr/bin/env python3
import os
import subprocess
import sys
import re
import time
from datetime import datetime

# ... (configuration sections same as previous) ...

def parse_result_from_output(output_text):
    """Extracts (Energy, ConversionFactor) from analysis output."""
    # This regex looks for the machine-readable BATCH_RESULT line
    match = re.search(r"BATCH_RESULT:\s+([0-9\.eE\+\-]+)\s+([0-9\.eE\+\-]+)", output_text)
    if match:
        return float(match.group(1)), float(match.group(2))
    return None

def main():
    # ... (pre-flight checks and loop setup same as previous) ...

    summary_data = [] 

    for i, energy in enumerate(ENERGIES_TO_SIMULATE):
        # ... (simulation run logic same as previous) ...

        # 3. Run Analysis
        success, analysis_output = run_command(
            cmd_analysis, 
            cwd=build_path, 
            log_file_path=os.path.join(energy_dir, "analysis.log")
        )

        if success:
            result = parse_result_from_output(analysis_output)
            if result:
                e_mev, factor = result
                summary_data.append((e_mev, factor))
                print(f"   >>> Result: {factor:.4f} Sv*cm2")
            else:
                print("   [WARN] Could not parse result.")

    # --- Generate Summary Table ---
    if summary_data:
        summary_file = os.path.join(run_log_dir, "summary_results.txt")
        with open(summary_file, 'w') as f:
            # UPDATED HEADER
            f.write(f"{'Energy (MeV)':<15} | {'Conversion Factor (Sv*cm2)':<25}\n")
            f.write("-" * 45 + "\n")
            for e, fac in sorted(summary_data, key=lambda x: x[0]):
                f.write(f"{e:<15.6f} | {fac:<25.6e}\n")
        print("\n" + open(summary_file).read())

if __name__ == "__main__":
    main()
