#!/usr/bin/env python3
import os
import subprocess
import sys
import re
import time
from datetime import datetime

# ========================================================================
# --- CONFIGURATION ---
# ========================================================================
G4_EXECUTABLE = "ICRP145phantoms"
ANALYSIS_SCRIPT = "advanced_dose_analysis.py"
BUILD_DIR = "build"
LOG_DIR = "run_logs"

# --- ENERGY SWEEP SETTINGS ---
# Define the range and increment (all in MeV)
START_MEV = 0.001   # 1 keV = 0.001 MeV
END_MEV   = 20.0    # 20 MeV
STEP_MEV  = 0.5     # 500 keV = 0.5 MeV

# Particle counts (Keep high for accuracy)
PARTICLES_PHANTOM = 10000000
# ========================================================================

def generate_energy_list(start, end, step):
    """Generates a list of energy strings formatted for Geant4 (e.g., '0.501 MeV')."""
    energies = []
    current = start
    # Loop until we exceed the end value (with a tiny buffer for float precision)
    while current <= end + 1e-9:
        # Format to 4 decimal places to handle 0.001 cleanely
        energies.append(f"{current:.4f} MeV")
        current += step
    return energies

# Generate the list dynamically based on settings above
ENERGIES_TO_SIMULATE = generate_energy_list(START_MEV, END_MEV, STEP_MEV)


def run_command(command, cwd=None, log_file_path=None):
    """
    Runs a command, prints output to console, and saves full log to file.
    Returns (Success_Bool, Stdout_Content).
    """
    print(f"\n>>> Running command: {' '.join(command)}")
    start_time = time.time()
    
    try:
        result = subprocess.run(
            command,
            cwd=cwd,
            check=True,
            capture_output=True,
            text=True
        )
        end_time = time.time()
        duration = end_time - start_time

        print(f"    [OK] Finished in {duration:.2f}s")
        
        if log_file_path:
            with open(log_file_path, 'w') as log_file:
                log_file.write(f"COMMAND: {' '.join(command)}\n")
                log_file.write(f"DATE: {datetime.now()}\n")
                log_file.write("="*80 + "\n\n")
                log_file.write("--- STDOUT ---\n")
                log_file.write(result.stdout)
                if result.stderr:
                    log_file.write("\n--- STDERR ---\n")
                    log_file.write(result.stderr)
            print(f"    [LOG] Output saved to: {log_file_path}")

        return True, result.stdout

    except subprocess.CalledProcessError as e:
        print(f"    [ERROR] Command failed with exit code {e.returncode}.", file=sys.stderr)
        if log_file_path:
            with open(log_file_path, 'w') as log_file:
                log_file.write(f"COMMAND FAILED: {' '.join(e.cmd)}\n")
                log_file.write("="*80 + "\n")
                log_file.write("--- STDOUT ---\n" + e.stdout)
                log_file.write("\n--- STDERR ---\n" + e.stderr)
        return False, e.stdout

def create_run_macro(template_path, output_path, energy_str, num_particles):
    """
    Reads a template macro and writes a new one with specific Energy and BeamOn.
    """
    try:
        with open(template_path, 'r') as f_in:
            lines = f_in.readlines()
    except FileNotFoundError:
        print(f"[FATAL] Template macro not found: {template_path}", file=sys.stderr)
        sys.exit(1)

    with open(output_path, 'w') as f_out:
        for line in lines:
            stripped = line.strip()
            if stripped.startswith('/gps/energy'):
                f_out.write(f"/gps/energy {energy_str}\n")
            elif stripped.startswith('/run/beamOn'):
                f_out.write(f"/run/beamOn {num_particles}\n")
            else:
                f_out.write(line)

def parse_result_from_output(output_text):
    """Extracts (Energy, ConversionFactor) from analysis output."""
    match = re.search(r"BATCH_RESULT:\s+([0-9\.eE\+\-]+)\s+([0-9\.eE\+\-]+)", output_text)
    if match:
        return float(match.group(1)), float(match.group(2))
    return None

def main():
    # --- Paths ---
    project_root = os.path.dirname(os.path.abspath(__file__))
    build_path = os.path.join(project_root, BUILD_DIR)
    executable_path = os.path.join(build_path, G4_EXECUTABLE)
    analysis_script_path = os.path.join(project_root, ANALYSIS_SCRIPT) 

    # --- Pre-flight Checks ---
    if not os.path.exists(executable_path):
        print(f"[ERROR] Executable not found at: {executable_path}")
        print("Please run ./build.py first.")
        sys.exit(1)
    if not os.path.exists(analysis_script_path):
        analysis_script_path = os.path.join(build_path, ANALYSIS_SCRIPT)
        if not os.path.exists(analysis_script_path):
            print(f"[ERROR] Analysis script not found.")
            sys.exit(1)

    # --- Logging Setup ---
    timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
    run_log_dir = os.path.join(project_root, LOG_DIR, timestamp)
    os.makedirs(run_log_dir, exist_ok=True)

    print("="*60)
    print(f"--- Starting Energy Sweep Pipeline ({START_MEV}-{END_MEV} MeV) ---")
    print(f"--- Step Size: {STEP_MEV} MeV")
    print(f"--- Total Points: {len(ENERGIES_TO_SIMULATE)}")
    print(f"--- Output Directory: {run_log_dir}")
    print("="*60)

    summary_data = [] 

    for i, energy in enumerate(ENERGIES_TO_SIMULATE):
        energy_fn = energy.replace(" ", "_")
        print(f"\n{'='*20} [{i+1}/{len(ENERGIES_TO_SIMULATE)}] Processing: {energy} {'='*20}")

        energy_dir = os.path.join(run_log_dir, energy_fn)
        os.makedirs(energy_dir, exist_ok=True)

        # 1. Prepare Macro
        template_mac = os.path.join(project_root, "xray.mac")
        run_mac = os.path.join(energy_dir, "run.mac")
        create_run_macro(template_mac, run_mac, energy, PARTICLES_PHANTOM)

        # 2. Run Simulation
        sim_out_file = f"xray_{energy_fn}.out"
        
        cmd_sim = [executable_path, "-m", run_mac, "-o", sim_out_file]
        
        success, _ = run_command(
            cmd_sim, 
            cwd=build_path, 
            log_file_path=os.path.join(energy_dir, "sim.log")
        )

        if not success:
            print(f"[FAIL] Simulation failed for {energy}. Skipping.")
            continue

        # 3. Run Analysis
        val = float(energy.split()[0]) # Always MeV in this new list
        
        cmd_analysis = [
            sys.executable, 
            analysis_script_path, 
            sim_out_file,   
            run_mac,        
            str(val)        
        ]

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
                print(f"   >>> Result: {factor:.4f} Sv/Gy")
            else:
                print("   [WARN] Could not parse result.")
        else:
            print(f"[FAIL] Analysis failed for {energy}.")

    # --- Generate Summary Table ---
    if summary_data:
        summary_file = os.path.join(run_log_dir, "summary_results.txt")
        print(f"\n>>> Writing Final Summary to: {summary_file}")
        
        with open(summary_file, 'w') as f:
            f.write(f"{'Energy (MeV)':<15} | {'Conversion Factor (Sv/Gy)':<25}\n")
            f.write("-" * 45 + "\n")
            for e, fac in sorted(summary_data, key=lambda x: x[0]):
                f.write(f"{e:<15.6f} | {fac:<25.6e}\n")
        
        print("\n" + open(summary_file).read())
    else:
        print("\n[WARN] No valid results were collected.")

if __name__ == "__main__":
    main()
