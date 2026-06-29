"""
MIT License

Copyright (c) 2026 MilanSingh16

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""

import os
import shutil

# --- Configuration ---
PARTICLES = 100000000
GEOMETRIES = ["AP", "PA", "ISO"]
GENDERS = ["male", "female"]

def get_energy_list():
    energies = []

    # 1. 1E-10 to 1E-1 with 1E1 increment
    curr = 1e-10
    while curr <= 0.100001:
        energies.append(curr)
        curr *= 10.0

    # # 4. 1.0 MeV to 10.0 MeV (Increment 0.5)
    # curr = 1.5
    # while curr <= 10.000001:
    #     energies.append(curr)
    #     curr += 0.5

    # # 5. 10.0 MeV to 50.0 MeV (Increment 1.0)
    # curr = 11.0
    # while curr <= 50.000001:
    #     energies.append(curr)
    #     curr += 1.0

    # # 6. 50.0 MeV to 100.0 MeV (Increment 10.0)
    # curr = 60.0
    # while curr <= 100.000001:
    #     energies.append(curr)
    #     curr += 10.0

    # # 7. 100.0 MeV to 500.0 MeV (Increment 50.0)
    # curr = 150.0
    # while curr <= 500.000001:
    #     energies.append(curr)
    #     curr += 50.0

    # # 8. 500.0 MeV to 1000.0 MeV (Increment 100.0)
    # curr = 600.0
    # while curr <= 1000.000001:
    #     energies.append(curr)
    #     curr += 100.0

    # # 9. 1000.0 MeV to 10000.0 MeV (Increment 500.0)
    # curr = 1500.0
    # while curr <= 10000.000001:
    #     energies.append(curr)
    #     curr += 500.0

    # Remove duplicates and sort
    return sorted(list(set([round(e, 20) for e in energies])))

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
/gps/energy {energy:.20e} MeV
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
