#!/usr/bin/env python3
import os
import subprocess
import sys
import time

# --- Configuration ---
# Name of the Geant4 executable in the build directory
G4_EXECUTABLE = "ICRP145phantoms"
# Name of the Python analysis script
ANALYSIS_SCRIPT = "advanced_dose_analysis.py"
# Name of the build directory
BUILD_DIR = "build"
# ---------------------

def run_command(command, cwd=None):
    """Runs a command and stops the script if it fails."""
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
        print(result.stdout)
        if result.stderr:
            print("--- Stderr ---", file=sys.stderr)
            print(result.stderr, file=sys.stderr)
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
        sys.exit(1)

def main():
    """
    Runs the full Geant4 simulation and analysis pipeline.
    This script should be located in the project's root directory.
    """
    project_root = os.path.dirname(os.path.abspath(__file__))
    build_path = os.path.join(project_root, BUILD_DIR)
    executable_path = os.path.join(build_path, G4_EXECUTABLE)
    
    # =================================================================================
    #          *** FIX: Path corrected to look inside the build directory ***
    # =================================================================================
    # The path to the analysis script is now built relative to the `build_path`.
    analysis_script_path = os.path.join(build_path, ANALYSIS_SCRIPT)

    # --- Pre-flight checks ---
    if not os.path.exists(executable_path):
        print(f"[ERROR] Geant4 executable not found at: {executable_path}", file=sys.stderr)
        print("Please build the project first (e.g., by running rebuild.py).", file=sys.stderr)
        sys.exit(1)
        
    if not os.path.exists(analysis_script_path):
        print(f"[ERROR] Analysis script not found at: {analysis_script_path}", file=sys.stderr)
        print(f"Please ensure '{ANALYSIS_SCRIPT}' is inside the '{BUILD_DIR}' directory.", file=sys.stderr)
        sys.exit(1)

    # --- Define the sequence of commands ---
    cmd1 = [executable_path, "-m", "air_kerma.mac", "-o", "air_kerma.out", "--air-kerma"]
    cmd2 = [executable_path, "-m", "xray.mac", "-o", "xray.out"]
    cmd3 = [sys.executable, analysis_script_path, "xray.out", "air_kerma.out"]

    # --- Execute the workflow ---
    print("="*60)
    print("--- Starting Full Simulation and Analysis Pipeline ---")
    print("="*60)

    # All commands are run from the build directory.
    run_command(cmd1, cwd=build_path)
    run_command(cmd2, cwd=build_path)
    run_command(cmd3, cwd=build_path)

    print("\n\n--- Pipeline finished successfully! ---")

if __name__ == "__main__":
    main()
