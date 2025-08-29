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

# Define the list of energies to simulate
ENERGIES_TO_SIMULATE = ["60 keV", "200 keV", "500 keV", "1 MeV", "10 MeV"]
# Define the number of particles to simulate for each run.
PARTICLES_PER_RUN = 10000000


# ========================================================================
#                  *** MODIFICATION: ENHANCED LOGGING ***
# ========================================================================
def run_command(command, cwd=None, log_file_path=None):
    """
    Runs a command, logs its input macro, prints its output to the console, 
    saves the full output to a log file, and stops the script if the command fails.
    """
    print(f"\n>>> Running command: {' '.join(command)}")
    if log_file_path:
        print(f"    Logging output to: {log_file_path}")

    # --- New: Read macro file content for logging ---
    macro_content = ""
    try:
        # Find the macro file path in the command list (e.g., after the '-m' flag)
        macro_flag_index = command.index("-m")
        macro_path = command[macro_flag_index + 1]
        
        # The script always runs from the build directory, so construct the full path
        full_macro_path = os.path.join(cwd, macro_path) if cwd else macro_path

        if os.path.exists(full_macro_path):
            with open(full_macro_path, 'r') as mf:
                macro_content = mf.read()
    except (ValueError, IndexError):
        # This will be triggered if '-m' is not in the command. It's not an error.
        pass
    # --- End of new logic ---
    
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

        print(result.stdout)
        if result.stderr:
            print("--- Stderr ---", file=sys.stderr)
            print(result.stderr, file=sys.stderr)
        
        if log_file_path:
            with open(log_file_path, 'w') as log_file:
                # Write header information
                log_file.write("="*80 + "\n")
                log_file.write(f"COMMAND: {' '.join(command)}\n")
                log_file.write(f"EXECUTED AT: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                log_file.write(f"WORKING DIR: {cwd}\n")
                log_file.write("="*80 + "\n\n")

                # --- New: Write the macro content to the log file ---
                if macro_content:
                    log_file.write("--- MACRO FILE CONTENT ---\n")
                    log_file.write(macro_content)
                    log_file.write("\n" + "="*80 + "\n\n")
                # --- End of new logic ---

                # Write Geant4 output
                log_file.write("--- STDOUT ---\n")
                log_file.write(result.stdout)
                if result.stderr:
                    log_file.write("\n--- STDERR ---\n")
                    log_file.write(result.stderr)
        
        print(f">>> Command finished successfully in {end_time - start_time:.2f} seconds.")

    except FileNotFoundError:
        print(f"\n[ERROR] Command not found: '{command[0]}'. Is it in your PATH or the correct directory?", file=sys.stderr)
        sys.exit(1)
    except subprocess.CalledProcessError as e:
        print(f"\n[ERROR] Command failed with exit code {e.returncode}.", file=sys.stderr)
        print(f"--- Command: {' '.join(e.cmd)}", file=sys.stderr)
        print("\n--- STDOUT ---", file=sys.stderr)
        print(e.stdout, file=sys.stderr)
        print("\n--- STDERR ---", file=sys.stderr)
        print(e.stderr, file=sys.stderr)
        
        # The error logging part remains the same
        if log_file_path:
            with open(log_file_path, 'w') as log_file:
                log_file.write("="*80 + "\n")
                log_file.write(f"COMMAND FAILED: {' '.join(e.cmd)}\n")
                log_file.write(f"EXECUTED AT: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                log_file.write(f"WORKING DIR: {cwd}\n")
                log_file.write(f"EXIT CODE: {e.returncode}\n")
                log_file.write("="*80 + "\n\n")
                log_file.write("--- STDOUT ---\n")
                log_file.write(e.stdout)
                log_file.write("\n--- STDERR ---\n")
                log_file.write(e.stderr)
            print(f"    Error details saved to: {log_file_path}")

        sys.exit(1)
# ========================================================================


def create_temp_macro(template_path, temp_path, energy_str, num_particles):
    """
    Reads a template macro, replaces the energy and particle count, 
    and writes a new temp macro.
    """
    with open(template_path, 'r') as f_in:
        content = f_in.read()
    
    # Replace the energy line
    content = re.sub(
        r'^/gps/energy.*$',
        '/gps/energy ' + energy_str,
        content,
        flags=re.MULTILINE
    )
    
    # Replace the beamOn line
    content = re.sub(
        r'^/run/beamOn.*$',
        f'/run/beamOn {num_particles}',
        content,
        flags=re.MULTILINE
    )
    
    with open(temp_path, 'w') as f_out:
        f_out.write(content)


def main():
    """
    Runs the full Geant4 simulation and analysis pipeline for multiple energies.
    """
    project_root = os.path.dirname(os.path.abspath(__file__))
    build_path = os.path.join(project_root, BUILD_DIR)
    executable_path = os.path.join(build_path, G4_EXECUTABLE)
    analysis_script_path = os.path.join(build_path, ANALYSIS_SCRIPT)
    
    # --- Pre-flight checks ---
    if not os.path.exists(executable_path):
        print(f"[ERROR] Executable '{G4_EXECUTABLE}' not found in '{build_path}'. Please build the project.", file=sys.stderr)
        sys.exit(1)
    if not os.path.exists(analysis_script_path):
         print(f"[WARNING] Analysis script '{ANALYSIS_SCRIPT}' not found. The simulation will run, but analysis will fail.", file=sys.stderr)


    # Create the main log directory
    top_log_dir = os.path.join(project_root, LOG_DIR)
    os.makedirs(top_log_dir, exist_ok=True)
    
    # Create a unique, timestamped directory for this entire pipeline run
    timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
    run_log_dir = os.path.join(top_log_dir, timestamp)
    os.makedirs(run_log_dir, exist_ok=True)

    print("="*60)
    print("--- Starting Full Multi-Energy Simulation Pipeline ---")
    print(f"--- Log files will be saved in: {run_log_dir} ---")
    print(f"--- Particles per run: {PARTICLES_PER_RUN} ---")
    print("="*60)

    # Main loop to iterate over each energy
    for energy in ENERGIES_TO_SIMULATE:
        energy_fn = energy.replace(" ", "_")
        print(f"\n{'='*20} Processing Energy: {energy} {'='*20}\n")
        energy_log_dir = os.path.join(run_log_dir, energy_fn)
        os.makedirs(energy_log_dir, exist_ok=True)

        # --- Generate temporary macro files ---
        air_kerma_template = os.path.join(project_root, "air_kerma.mac")
        xray_template = os.path.join(project_root, "xray.mac")
        temp_air_kerma_mac = os.path.join(build_path, f"tmp_air_kerma_{energy_fn}.mac")
        temp_xray_mac = os.path.join(build_path, f"tmp_xray_{energy_fn}.mac")
        
        create_temp_macro(air_kerma_template, temp_air_kerma_mac, energy, PARTICLES_PER_RUN)
        create_temp_macro(xray_template, temp_xray_mac, energy, PARTICLES_PER_RUN)

        # --- Define filenames and log paths ---
        air_kerma_out = f"air_kerma_{energy_fn}.out"
        xray_out = f"xray_{energy_fn}.out"
        log1_path = os.path.join(energy_log_dir, "1_air_kerma_run.log")
        log2_path = os.path.join(energy_log_dir, "2_phantom_run.log")
        log3_path = os.path.join(energy_log_dir, "3_analysis_run.log")

        # --- Define and execute commands ---
        cmd1 = [executable_path, "-m", temp_air_kerma_mac, "-o", air_kerma_out, "--air-kerma"]
        cmd2 = [executable_path, "-m", temp_xray_mac, "-o", xray_out]
        
        run_command(cmd1, cwd=build_path, log_file_path=log1_path)
        
        air_kerma_file_path = os.path.join(build_path, air_kerma_out)
        if not os.path.exists(air_kerma_file_path):
            print(f"[FATAL] Geant4 air kerma run did not create output file: {air_kerma_file_path}. Stopping.", file=sys.stderr)
            sys.exit(1)

        run_command(cmd2, cwd=build_path, log_file_path=log2_path)
        
        if os.path.exists(analysis_script_path):
            cmd3 = [sys.executable, analysis_script_path, xray_out, air_kerma_out]
            run_command(cmd3, cwd=build_path, log_file_path=log3_path)
        else:
            print(f"[INFO] Skipping analysis step because '{ANALYSIS_SCRIPT}' was not found.")

        # --- Clean up temporary files ---
        os.remove(temp_air_kerma_mac)
        os.remove(temp_xray_mac)

    print("\n\n--- Multi-Energy Pipeline finished successfully! ---")

if __name__ == "__main__":
    main()

