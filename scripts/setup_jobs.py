import os
import shutil

# --- Configuration ---
PARTICLES = 100000000
GEOMETRIES = ["AP", "PA", "ISO"]
GENDERS = ["male", "female"]

def get_energy_list():
    energies = []

    # # 1. 0.01 keV = 0.00001 MeV
    # energies.append(0.00001)
    #
    # # 2. 0.01 MeV to 0.1 MeV (Increment 0.01)
    # curr = 0.01
    # while curr <= 0.100001:
    #     energies.append(curr)
    #     curr += 0.01
    #
    # # 3. 0.1 MeV to 1.0 MeV (Increment 0.05)
    # curr = 0.15
    # while curr <= 1.000001:
    #     energies.append(curr)
    #     curr += 0.05
    #
    # # 4. 1.0 MeV to 10.0 MeV (Increment 0.5)
    # curr = 1.5
    # while curr <= 10.000001:
    #     energies.append(curr)
    #     curr += 0.5
    #
    # # 5. 10.0 MeV to 50.0 MeV (Increment 1.0)
    # curr = 11.0
    # while curr <= 50.000001:
    #     energies.append(curr)
    #     curr += 1.0
    #
    # # 6. 50.0 MeV to 100.0 MeV (Increment 10.0)
    # curr = 60.0
    # while curr <= 100.000001:
    #     energies.append(curr)
    #     curr += 10.0
    #
    # # 7. 100.0 MeV to 500.0 MeV (Increment 50.0)
    # curr = 150.0
    # while curr <= 500.000001:
    #     energies.append(curr)
    #     curr += 50.0
    #
    # # 8. 500.0 MeV to 1000.0 MeV (Increment 100.0)
    # curr = 600.0
    # while curr <= 1000.000001:
    #     energies.append(curr)
    #     curr += 100.0
    #
    # # 9. 1000.0 MeV to 10000.0 MeV (Increment 500.0)
    # curr = 1500.0
    # while curr <= 10000.000001:
    #     energies.append(curr)
    #     curr += 500.0

    curr = 1e-10
    while curr <= 1e-1 * 1.001:  # 1.001 to handle precision issues
        energies.append(curr)
        curr *= 10.0

    # Remove duplicates and sort, note round(e, 10) instead of 6 to not truncate to 0.0
    return sorted(list(set([round(e, 10) for e in energies])))

def get_macro_content(geometry, energy):
    # Base configuration
    base = f"""/gps/verbose 0
/gps/particle e-
"""

    if geometry == "PA":
        # Posterior-Anterior: Source at Back (+Y), shoots to Front (-Y)
        # Matches original source.mac
        geo_spec = """
# --- PA GEOMETRY ---
/gps/pos/type Plane
/gps/pos/shape Square
/gps/pos/rot1 1 0 0
/gps/pos/rot2 0 0 1
/gps/pos/halfx 40 cm
/gps/pos/halfy 150 cm
/gps/pos/centre 0 50 0 cm
/gps/direction 0 -1 0
/gps/ang/type planar
"""
    elif geometry == "AP":
        # Anterior-Posterior: Source at Front (-Y), shoots to Back (+Y)
        geo_spec = """
# --- AP GEOMETRY ---
/gps/pos/type Plane
/gps/pos/shape Square
/gps/pos/rot1 1 0 0
/gps/pos/rot2 0 0 1
/gps/pos/halfx 40 cm
/gps/pos/halfy 150 cm
/gps/pos/centre 0 -50 0 cm
/gps/direction 0 1 0
/gps/ang/type planar
"""
    elif geometry == "ISO":
        # Isotropic: Spherical source
        geo_spec = """
# --- ISO GEOMETRY ---
/gps/pos/type Surface
/gps/pos/shape Sphere
/gps/pos/centre 0 0 0 cm
/gps/pos/radius 150 cm
/gps/ang/type cos
"""
    else:
        raise ValueError(f"Unknown geometry: {geometry}")

    final = base + geo_spec + f"""
/gps/energy {energy:.10f} MeV
/run/beamOn {PARTICLES}
"""
    return final

def main():
    energies = get_energy_list()

    # Determine project root (parent of the scripts directory)
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)
    print(f"Project Root: {project_root}")

    for gender in GENDERS:
        job_dir = os.path.join(project_root, f"jobs_{gender}")
        if os.path.exists(job_dir):
            print(f"Cleaning existing '{job_dir}' directory...")
            shutil.rmtree(job_dir)
        os.makedirs(job_dir)

        print(f"Generating {gender.upper()} configuration for {len(energies)} energies...")

        for i, energy in enumerate(energies):
            job_sub_dir = os.path.join(job_dir, f"job_{i}")
            os.makedirs(job_sub_dir)

            # Write energy.txt (needed for sbatch script logic if it reads it)
            with open(os.path.join(job_sub_dir, "energy.txt"), "w") as f:
                f.write(str(energy))

            # Create subfolders for each geometry
            for geo in GEOMETRIES:
                geo_dir = os.path.join(job_sub_dir, geo)
                os.makedirs(geo_dir)

                macro_content = get_macro_content(geo, energy)
                with open(os.path.join(geo_dir, "run.mac"), "w") as f:
                    f.write(macro_content)

        print(f"SUCCESS: Created {len(energies)} jobs in '{job_dir}/'.")
        print(f"** UPDATE YOUR SBATCH SCRIPT ARRAY TO: --array=0-{len(energies)-1} **")

if __name__ == "__main__":
    main()
