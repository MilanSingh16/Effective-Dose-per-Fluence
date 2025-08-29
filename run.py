#!/usr/bin/env python3
import os
import subprocess
import sys
import time
from datetime import datetime
import re

# --- Configuration ---
G4_EXECUTABLE = "ICRP145phantoms"
ANALYSIS_SCRIPT = "advanced_dose_analysis.py"
BUILD_DIR = "build"
LOG_DIR = "run_logs"

# === MODIFICATION START ===
# Expanded energy range to match reference data and increased statistics
ENERGIES_TO_SIMULATE = ["60 keV"]
PARTICLES_AIR_KERMA = 50000000  # Increased from 10M
PARTICLES_PHANTOM = 20000000   # Increased from 10M, phantom runs are slower
# === MODIFICATION END ===


def run_command(command, cwd=None, log_file_path=None):
    """
    Runs a command, prints its output, saves the full output to a log file,
    and stops the script if the command fails.
    [cite_start]""" [cite: 369]
    print(f"\n>>> Running command: {' '.join(command)}")
    if log_file_path:
        print(f"    Logging output to: {log_file_path}")
    
    start_time = time.time()
    
    try:
        result = subprocess.run(
            command,
            cwd=cwd,
            check=True,
            [cite_start]capture_output=True, [cite: 371]
            text=True,
            timeout=7200 # 2 hour timeout
        )
        end_time = time.time()

        print(result.stdout)
        if result.stderr:
            print("--- Stderr ---", file=sys.stderr)
            print(result.stderr, file=sys.stderr)
        
        if log_file_path:
            with open(log_file_path, 'w') as log_file:
                log_file.write(f"COMMAND: {' '.join(command)}\n" + "="*80 + "\n\n")
                log_file.write("--- STDOUT ---\n" + result.stdout)
                if result.stderr:
                    [cite_start]log_file.write("\n--- STDERR ---\n" + result.stderr) [cite: 373]
        
        print(f">>> Command finished successfully in {end_time - start_time:.2f} seconds.")
        return True

    except subprocess.TimeoutExpired as e:
        print(f"\n[ERROR] Command timed out after {e.timeout} seconds.", file=sys.stderr)
    except FileNotFoundError:
        print(f"\n[ERROR] Command not found: '{command[0]}'.", file=sys.stderr)
    except subprocess.CalledProcessError as e:
        [cite_start]print(f"\n[ERROR] Command failed with exit code {e.returncode}.", file=sys.stderr) [cite: 374]
        print(f"--- Command: {' '.join(e.cmd)}", file=sys.stderr)
        print("\n--- STDOUT ---\n" + e.stdout, file=sys.stderr)
        print("\n--- STDERR ---\n" + e.stderr, file=sys.stderr)
        
        if log_file_path:
            with open(log_file_path, 'w') as log_file:
                [cite_start]log_file.write(f"COMMAND FAILED: {' '.join(e.cmd)}\n" + "="*80 + "\n\n") [cite: 375]
                log_file.write("--- STDOUT ---\n" + e.stdout)
                log_file.write("\n--- STDERR ---\n" + e.stderr)
            print(f"    Error details saved to: {log_file_path}")

    return False

def create_run_macro(template_path, output_path, energy_str, num_particles):
    [cite_start]"""Reads a template line-by-line, replaces energy and beamOn, and writes a new macro.""" [cite: 377]
    try:
        with open(template_path, 'r') as f_in:
            lines = f_in.readlines()
    except FileNotFoundError:
        print(f"[FATAL] Template macro file not found at: {template_path}", file=sys.stderr)
        sys.exit(1)

    with open(output_path, 'w') as f_out:
        for line in lines:
            [cite_start]if line.strip().startswith('/gps/energy'): [cite: 378]
                f_out.write(f"/gps/energy {energy_str}\n")
            elif line.strip().startswith('/run/beamOn'):
                f_out.write(f"/run/beamOn {num_particles}\n")
            else:
                [cite_start]f_out.write(line) [cite: 379]

def main():
    project_root = os.path.dirname(os.path.abspath(__file__))
    build_path = os.path.join(project_root, BUILD_DIR)
    executable_path = os.path.join(build_path, G4_EXECUTABLE)
    analysis_script_path = os.path.join(build_path, ANALYSIS_SCRIPT)
    
    if not os.path.exists(executable_path) or not os.path.exists(analysis_script_path):
        [cite_start]print("[ERROR] Executable or analysis script not found. Please build the project.", file=sys.stderr) [cite: 380]
        sys.exit(1)

    top_log_dir = os.path.join(project_root, LOG_DIR)
    timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
    run_log_dir = os.path.join(top_log_dir, timestamp)
    os.makedirs(run_log_dir, exist_ok=True)

    print("="*60)
    print("--- Starting Full Multi-Energy Simulation Pipeline ---")
    print(f"--- Log files for this run will be saved in: {run_log_dir} ---")
    print("="*60)

    for energy in ENERGIES_TO_SIMULATE:
        energy_fn = energy.replace(" ", "_")
        [cite_start]print(f"\n{'='*20} Processing Energy: {energy} {'='*20}\n") [cite: 381]

        energy_log_dir = os.path.join(run_log_dir, energy_fn)
        os.makedirs(energy_log_dir, exist_ok=True)

        air_kerma_template = os.path.join(project_root, "air_kerma.mac")
        xray_template = os.path.join(project_root, "xray.mac")
        
        saved_air_kerma_mac = os.path.join(energy_log_dir, "run_air_kerma.mac")
        saved_xray_mac = os.path.join(energy_log_dir, "run_xray.mac")

        create_run_macro(air_kerma_template, saved_air_kerma_mac, energy, PARTICLES_AIR_KERMA)
        create_run_macro(xray_template, saved_xray_mac, energy, PARTICLES_PHANTOM)

        [cite_start]air_kerma_out_fn = f"air_kerma_{energy_fn}.out" [cite: 382]
        xray_out_fn = f"xray_{energy_fn}.out"
        
        air_kerma_out_path = os.path.join(build_path, air_kerma_out_fn)
        xray_out_path = os.path.join(build_path, xray_out_fn)
        
        log1_path = os.path.join(energy_log_dir, "1_air_kerma_run.log")
        log2_path = os.path.join(energy_log_dir, "2_phantom_run.log")
        log3_path = os.path.join(energy_log_dir, "3_analysis_run.log")

        [cite_start]cmd1 = [executable_path, "-m", saved_air_kerma_mac, "-o", air_kerma_out_fn, "--air-kerma"] [cite: 383]
        cmd2 = [executable_path, "-m", saved_xray_mac, "-o", xray_out_fn]
        cmd3 = [sys.executable, analysis_script_path, xray_out_fn, air_kerma_out_fn]

        if not run_command(cmd1, cwd=build_path, log_file_path=log1_path) or not os.path.exists(air_kerma_out_path):
            [cite_start]print(f"[FATAL] Geant4 air kerma run failed for {energy}. Check logs. Stopping pipeline.") [cite: 384]
            sys.exit(1)
            
        if not run_command(cmd2, cwd=build_path, log_file_path=log2_path) or not os.path.exists(xray_out_path):
            print(f"[FATAL] Geant4 phantom run failed for {energy}. Check logs. Stopping pipeline.")
            sys.exit(1)

        if not run_command(cmd3, cwd=build_path, log_file_path=log3_path):
            [cite_start]print(f"[FATAL] Analysis script failed for {energy}. Stopping pipeline.") [cite: 385]
            sys.exit(1)

    print("\n\n--- Multi-Energy Pipeline finished successfully! ---")

if __name__ == "__main__":
    main()
