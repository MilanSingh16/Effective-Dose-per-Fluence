import os
import shutil
import math

# --- Configuration ---
TEMPLATE_MACRO = "source.mac"  # Uses your source.mac as template
JOB_DIR = "jobs"
PARTICLES = 100000000 

def get_energy_list():
    energies = []
    
    # 1. 0.01 keV = 0.00001 MeV
    energies.append(0.00001)
    
    # 2. 0.01 MeV to 0.1 MeV (Increment 0.01)
    # Range: 0.01, 0.02 ... 0.10
    curr = 0.01
    while curr <= 0.100001:
        energies.append(curr)
        curr += 0.01
        
    # 3. 0.1 MeV to 1.0 MeV (Increment 0.05)
    # Start at 0.15 to avoid duplicate of 0.10
    curr = 0.15
    while curr <= 1.000001:
        energies.append(curr)
        curr += 0.05
        
    # 4. 1.0 MeV to 15.0 MeV (Increment 0.5)
    # Start at 1.5 to avoid duplicate of 1.0
    curr = 1.5
    while curr <= 15.000001:
        energies.append(curr)
        curr += 0.5
        
    # Remove duplicates (if any crept in) and sort
    # Rounding to 6 decimals to handle floating point drift
    unique_energies = sorted(list(set([round(e, 6) for e in energies])))
    return unique_energies

def create_macro(template_path, output_path, energy_val, n_particles):
    with open(template_path, 'r') as f:
        content = f.read()
    
    lines = content.split('\n')
    new_lines = []
    
    for line in lines:
        stripped = line.strip()
        # Clean up existing commands to replace them
        if stripped.startswith('/gps/energy') or stripped.startswith('/run/beamOn'):
            continue
        # Remove threading command (handled by sbatch)
        elif stripped.startswith("/run/numberOfThreads"):
            continue 
        else:
            new_lines.append(line)
            
    # Inject new settings
    new_lines.append(f"/gps/energy {energy_val:.6f} MeV")
    new_lines.append(f"/run/beamOn {n_particles}")
            
    with open(output_path, 'w') as f:
        f.write('\n'.join(new_lines))

def main():
    energies = get_energy_list()
    
    if os.path.exists(JOB_DIR):
        print(f"Cleaning existing '{JOB_DIR}' directory...")
        shutil.rmtree(JOB_DIR)
    os.makedirs(JOB_DIR)
    
    print(f"Generating MALE configuration for {len(energies)} jobs...")
    print(f"First 3: {energies[:3]}")
    print(f"Last 3:  {energies[-3:]}")
    
    for i, energy in enumerate(energies):
        sub_dir = os.path.join(JOB_DIR, f"job_{i}")
        os.makedirs(sub_dir)
        
        macro_path = os.path.join(sub_dir, "run.mac")
        create_macro(TEMPLATE_MACRO, macro_path, energy, PARTICLES)
        
        with open(os.path.join(sub_dir, "energy.txt"), "w") as f:
            f.write(str(energy))

    print(f"SUCCESS: Created {len(energies)} jobs in '{JOB_DIR}/'.")
    print(f"** UPDATE YOUR SBATCH SCRIPT ARRAY TO: --array=0-{len(energies)-1} **")

if __name__ == "__main__":
    main()
