import os
import re
import subprocess
import sys

# --- Configuration ---
JOB_DIR = "jobs"
ANALYSIS_SCRIPT = "mac/advanced_dose_analysis.py" 
SUMMARY_FILE = "final_conversion_factors.txt"

def get_energy(job_path):
    try:
        with open(os.path.join(job_path, "energy.txt"), 'r') as f:
            return float(f.read().strip())
    except:
        return None

def run_analysis(job_path, energy):
    # Find .out file
    phantom_out = None
    for f in os.listdir(job_path):
        if f.endswith(".out"):
            phantom_out = os.path.join(job_path, f)
            break
            
    macro = os.path.join(job_path, "run.mac")
    
    if not phantom_out or not os.path.exists(macro):
        return None
        
    # Execute analysis script
    cmd = [sys.executable, ANALYSIS_SCRIPT, phantom_out, macro, str(energy)]
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    # Parse Result
    match = re.search(r"Effective Dose per Air Kerma \(E/K\):\s+([0-9\.\+eE\-]+)", result.stdout)
    if match:
        return float(match.group(1))
    else:
        print(f"\n[Error in {job_path} output]:\n{result.stdout}")
        return None

def main():
    if not os.path.exists(JOB_DIR):
        print(f"Error: {JOB_DIR} not found.")
        return

    jobs = [d for d in os.listdir(JOB_DIR) if d.startswith("job_")]
    # Sort numerically (job_2 before job_10)
    jobs.sort(key=lambda x: int(x.split('_')[1]))
    
    results = []
    print(f"Processing {len(jobs)} jobs...")
    
    for job in jobs:
        path = os.path.join(JOB_DIR, job)
        energy = get_energy(path)
        
        if energy is not None:
            print(f"Analyzing {job} ({energy} MeV)...", end="", flush=True)
            factor = run_analysis(path, energy)
            if factor:
                print(f" Done. ({factor:.4e})")
                results.append((energy, factor))
            else:
                print(" Failed.")
        else:
            print(f"Skipping {job} (No energy.txt)")

    # Sort by Energy
    results.sort(key=lambda x: x[0])
    
    # Save
    with open(SUMMARY_FILE, 'w') as f:
        f.write(f"{'Energy (MeV)':<15} | {'Sv/Gy':<20}\n")
        f.write("-" * 35 + "\n")
        for e, val in results:
            f.write(f"{e:<15.4f} | {val:<20.6e}\n")
            
    print(f"\nSuccess! Results saved to {SUMMARY_FILE}")

if __name__ == "__main__":
    main()
