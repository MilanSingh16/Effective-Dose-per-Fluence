import os
import re

JOB_DIR = "jobs"
SUMMARY_FILE = "final_conversion_factors.txt"

def parse_conversion_factor(file_path):
    """
    Reads the output of advanced_dose_analysis.py to find the final result.
    Looks for line: "Effective Dose per Air Kerma (E/Ka): X.XXXX Sv/Gy"
    """
    if not os.path.exists(file_path):
        return None
    
    with open(file_path, 'r') as f:
        content = f.read()
        # UPDATED REGEX: Matches "Effective Dose per Air Kerma (E/Ka)"
        match = re.search(r"Effective Dose per Air Kerma \(E/Ka\):\s+([0-9\.\+eE\-]+)", content)
        if match:
            return float(match.group(1))
    return None

def main():
    results = []

    if not os.path.exists(JOB_DIR):
        print(f"Error: {JOB_DIR} directory not found.")
        return

    # Find all job_X folders
    subdirs = [d for d in os.listdir(JOB_DIR) if d.startswith("job_")]
    print(f"Scanning {len(subdirs)} job folders...")

    for subdir in subdirs:
        full_path = os.path.join(JOB_DIR, subdir)
        
        # 1. Get the Energy
        energy_file = os.path.join(full_path, "energy.txt")
        if not os.path.exists(energy_file):
            continue
        with open(energy_file, 'r') as f:
            energy = float(f.read().strip())

        # 2. Get the Conversion Factor
        analysis_file = os.path.join(full_path, "analysis_result.txt")
        factor = parse_conversion_factor(analysis_file)

        if factor is not None:
            results.append((energy, factor))
        else:
            print(f"Warning: No result found in {subdir} (Simulation might have failed)")

    # Sort results by energy
    results.sort(key=lambda x: x[0])

    # Write Final Table
    with open(SUMMARY_FILE, 'w') as f:
        # UPDATED HEADER for Sv/Gy
        header = f"{'Energy (MeV)':<15} | {'Conversion Factor (Sv/Gy)':<25}"
        f.write(header + "\n")
        f.write("-" * 45 + "\n")
        
        print("\n" + header)
        print("-" * 45)
        
        for e, factor in results:
            # Using .4f as Sv/Gy is typically in the 0.1 to 2.5 range, making float clearer
            line = f"{e:<15.4f} | {factor:<25.4f}" 
            f.write(line + "\n")
            print(line)

    print(f"\nSuccessfully wrote summary to {SUMMARY_FILE}")

if __name__ == "__main__":
    main()
