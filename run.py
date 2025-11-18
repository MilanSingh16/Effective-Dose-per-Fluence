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
ENERGIES_TO_SIMULATE = ["0.1 MeV", "1 MeV", "10 MeV"]
# Define the number of particles to simulate for the phantom run.
PARTICLES_PHANTOM = 10000000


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
        
        # Check if the path is absolute or relative to cwd
        if os.path.isabs(macro_path):
            full_macro_path = macro_path
        else:
            full_macro_path = os.path.join(cwd, macro_path) if cwd else macro_path

        if os.path.exists(full_macro_path):
            with open(full_macro_path, 'r') as mf:
                macro_content = mf.read()
    except (ValueError, IndexError):
        # This will be triggered if '-m' is not in the command (e.g., analysis script).
        pass
    except FileNotFoundError:
         print(f"    [Log Warning] Could not find macro file {macro_path} to log.")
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
        return True # Return success

    except FileNotFoundError:
        print(f"\n[ERROR] Command not found: '{command[0]}'. Is it in your PATH or the correct directory?", file=sys.stderr)
    except subprocess.CalledProcessError as e:
        print(f"\n[ERROR] Command failed with exit code {e.returncode}.", file=sys.stderr)
        print(f"--- Command: {' '.join(e.cmd)}", file=sys.stderr)
        print("\n--- STDOUT ---", file=sys.stderr)
        print(e.stdout, file=sys.stderr)
        print("\n--- STDERR ---", file=sys.stderr)
        print(e.stderr, file=sys.stderr)
        
        # The error logging part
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

    return False # Return failure
# ========================================================================


def create_temp_macro(template_path, temp_path, energy_str, num_particles):
    """
    Reads a template macro, replaces the energy and particle count, 
    and writes a new temp macro.
    """
    try:
        with open(template_path, 'r') as f_in:
            content = f_in.read()
    except FileNotFoundError:
        print(f"[FATAL] Template macro file not found at: {template_path}", file=sys.stderr)
        sys.exit(1)
    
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
    Runs the Geant4 phantom simulation and analysis pipeline for multiple energies.
    """
    project_root = os.path.dirname(os.path.abspath(__file__))
    build_path = os.path.join(project_root, BUILD_DIR)
    executable_path = os.path.join(build_path, G4_EXECUTABLE)
    
    # ===================================================================
    # === MODIFICATION START: Path changed from build_path to project_root ===
    # ===================================================================
    analysis_script_path = os.path.join(project_root, ANALYSIS_SCRIPT)
    # ===================================================================
    # === MODIFICATION END ===
    # ===================================================================
    
    # --- Pre-flight checks ---
    if not os.path.exists(executable_path):
        print(f"[ERROR] Executable '{G4_EXECUTABLE}' not found in '{build_path}'. Please build the project.", file=sys.stderr)
        sys.exit(1)
    if not os.path.exists(analysis_script_path):
         print(f"[WARNING] Analysis script '{ANALYSIS_SCRIPT}' not found in '{project_root}'. The simulation will run, but analysis will fail.", file=sys.stderr)


    # Create the main log directory
    top_log_dir = os.path.join(project_root, LOG_DIR)
    os.makedirs(top_log_dir, exist_ok=True)
    
    # Create a unique, timestamped directory for this entire pipeline run
    timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
    run_log_dir = os.path.join(top_log_dir, timestamp)
    os.makedirs(run_log_dir, exist_ok=True)

    print("="*60)
    print("--- Starting Phantom Simulation Pipeline ---")
    print(f"--- Log files will be saved in: {run_log_dir} ---")
    print(f"--- Particles per run: {PARTICLES_PHANTOM} ---")
    print("="*60)

    # Main loop to iterate over each energy
    for energy in ENERGIES_TO_SIMULATE:
        energy_fn = energy.replace(" ", "_")
        print(f"\n{'='*20} Processing Energy: {energy} {'='*20}\n")
        energy_log_dir = os.path.join(run_log_dir, energy_fn)
        os.makedirs(energy_log_dir, exist_ok=True)

        # --- Generate temporary macro file for phantom ---
        xray_template = os.path.join(project_root, "xray.mac")
        
        # NOTE: We pass the *filename* to the analysis script, so we define it first
        temp_xray_mac_filename = f"tmp_xray_{energy_fn}.mac"
        temp_xray_mac_path = os.path.join(build_path, temp_xray_mac_filename)
        
        create_temp_macro(xray_template, temp_xray_mac_path, energy, PARTICLES_PHANTOM)

        # --- Define filenames and log paths ---
        xray_out_filename = f"xray_{energy_fn}.out"
        xray_out_path = os.path.join(build_path, xray_out_filename)
        
        log1_path = os.path.join(energy_log_dir, "1_phantom_run.log")
        log2_path = os.path.join(energy_log_dir, "2_analysis_run.log")

        # --- Define and execute commands ---
        
        # 1. Run the Phantom Simulation
        cmd_phantom = [executable_path, "-m", temp_xray_mac_path, "-o", xray_out_filename]
        
        if not run_command(cmd_phantom, cwd=build_path, log_file_path=log1_path) or not os.path.exists(xray_out_path):
             print(f"[FATAL] Geant4 phantom run did not create output file: {xray_out_path}. Stopping.", file=sys.stderr)
             sys.exit(1)

        # 2. Run the Analysis Script
        if os.path.exists(analysis_script_path):
            # The analysis script needs: <phantom_out> <phantom_mac> <energy_MeV>
            energy_val_str = energy.split()[0]
            cmd_analysis = [
                sys.executable, 
                analysis_script_path, 
                xray_out_filename,        # Arg 1: Phantom output file
                temp_xray_mac_filename,   # Arg 2: Phantom macro file
                energy_val_str            # Arg 3: Energy value
            ]
            
            if not run_command(cmd_analysis, cwd=build_path, log_file_path=log2_path):
                print(f"[FATAL] Analysis script failed for {energy}. Stopping pipeline.", file=sys.stderr)
                sys.exit(1)
        else:
            print(f"[INFO] Skipping analysis step because '{ANALYSIS_SCRIPT}' was not found.")

        # --- Clean up temporary files ---
        os.remove(temp_xray_mac_path)

    print("\n\n--- Phantom Simulation Pipeline finished successfully! ---")

if __name__ == "__main__":
    main()
