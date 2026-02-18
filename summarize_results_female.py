import os
import re

JOB_DIR = "jobs_female"                    
SUMMARY_FILE = "final_summary_female.txt"  

def parse_conversion_factor(file_path):
    if not os.path.exists(file_path):
        return None
    with open(file_path, 'r') as f:
        content = f.read()
        # UPDATED REGEX
        match = re.search(r"Effective Dose per Fluence \(E/Phi\):\s+([0-9\.\+eE\-]+)", content)
        if match:
            return float(match.group(1))
    return None

def main():
    results = []

    if not os.path.exists(JOB_DIR):
        print(f"Error: {JOB_DIR} directory not found.")
        return

    subdirs = [d for d in os.listdir(JOB_DIR) if d.startswith("job_")]
    print(f"Scanning {len(subdirs)} Female job folders...")

    for subdir in subdirs:
        full_path = os.path.join(JOB_DIR, subdir)
        
        # Get Energy
        energy_file = os.path.join(full_path, "energy.txt")
        if not os.path.exists(energy_file):
            continue
        with open(energy_file, 'r') as f:
            energy = float(f.read().strip())

        # Get Result
        analysis_file = os.path.join(full_path, "analysis_result.txt")
        factor = parse_conversion_factor(analysis_file)

        if factor is not None:
            results.append((energy, factor))
        else:
            print(f"Warning: No result in {subdir}")

    results.sort(key=lambda x: x[0])

    with open(SUMMARY_FILE, 'w') as f:
        # UPDATED HEADER
        header = f"{'Energy (MeV)':<15} | {'Female Conversion (Sv*cm2)':<30}"
        f.write(header + "\n")
        f.write("-" * 50 + "\n")
        
        print("\n" + header)
        print("-" * 50)
        
        for e, factor in results:
            line = f"{e:<15.4f} | {factor:<30.6e}"
            f.write(line + "\n")
            print(line)

    print(f"\nFemale summary saved to: {SUMMARY_FILE}")

if __name__ == "__main__":
    main()
