import os
import shutil

# --- Configuration ---
TEMPLATE_MACRO = "source.mac"
JOB_DIR = "jobs"
START_MEV = 0.001
END_MEV   = 20.0
STEP_MEV  = 0.5
PARTICLES = 100000000 

def generate_energy_list(start, end, step):
    energies = []
    current = start
    while current <= end + 1e-9:
        energies.append(current)
        current += step
    return energies

def create_macro(template_path, output_path, energy_val, n_particles):
    with open(template_path, 'r') as f:
        content = f.read()
    
    lines = content.split('\n')
    new_lines = []
    
    # NOTE: We DO NOT inject /run/numberOfThreads here.
    # It is now handled by the -t flag in the submit script.
    
    for line in lines:
        stripped = line.strip()
        # Remove any existing thread commands from template to prevent conflicts
        if stripped.startswith("/run/numberOfThreads"):
            continue 
        elif stripped.startswith('/gps/energy'):
            new_lines.append(f"/gps/energy {energy_val:.4f} MeV")
        elif stripped.startswith('/run/beamOn'):
            new_lines.append(f"/run/beamOn {n_particles}")
        else:
            new_lines.append(line)
            
    with open(output_path, 'w') as f:
        f.write('\n'.join(new_lines))

def main():
    energies = generate_energy_list(START_MEV, END_MEV, STEP_MEV)
    
    if os.path.exists(JOB_DIR):
        print(f"Cleaning existing '{JOB_DIR}' directory...")
        shutil.rmtree(JOB_DIR)
    os.makedirs(JOB_DIR)
    
    print(f"Generating Male configuration for {len(energies)} jobs...")
    
    for i, energy in enumerate(energies):
        sub_dir = os.path.join(JOB_DIR, f"job_{i}")
        os.makedirs(sub_dir)
        
        macro_path = os.path.join(sub_dir, "run.mac")
        create_macro(TEMPLATE_MACRO, macro_path, energy, PARTICLES)
        
        with open(os.path.join(sub_dir, "energy.txt"), "w") as f:
            f.write(str(energy))

    print(f"SUCCESS: Created {len(energies)} jobs in '{JOB_DIR}/'.")

if __name__ == "__main__":
    main()
