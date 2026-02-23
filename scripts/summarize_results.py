import os
import re

# Output files
SUMMARY_FILE_MALE = "summary_male.csv"
SUMMARY_FILE_FEMALE = "summary_female.csv"

# Geometries to read in order
GEOMETRIES = ["AP", "PA", "ISO"]

def parse_conversion_factor(file_path):
    """
    Reads the output of advanced_dose_analysis.py to find the final result.
    Looks for line: "Effective Dose per Air Kerma (E/Ka): X.XXXX Sv/Gy"
    """
    if not os.path.exists(file_path):
        return None

    with open(file_path, 'r') as f:
        content = f.read()
        match = re.search(r"Effective Dose per Air Kerma \(E/Ka\):\s+([0-9\.\+eE\-]+)", content)
        if match:
            return float(match.group(1))
    return None

def process_gender(job_dir, output_file):
    if not os.path.exists(job_dir):
        print(f"Directory {job_dir} not found. Skipping.")
        return

    print(f"Processing {job_dir}...")
    results = []

    # Iterate over jobs (energies)
    subdirs = [d for d in os.listdir(job_dir) if d.startswith("job_")]

    for subdir in subdirs:
        full_path = os.path.join(job_dir, subdir)

        # Get Energy
        energy_file = os.path.join(full_path, "energy.txt")
        if not os.path.exists(energy_file):
            continue
        with open(energy_file, 'r') as f:
            try:
                energy = float(f.read().strip())
            except ValueError:
                continue

        # Get factors for each geometry
        factors = {}
        for geo in GEOMETRIES:
            geo_path = os.path.join(full_path, geo, "analysis_result.txt")
            factor = parse_conversion_factor(geo_path)
            factors[geo] = factor if factor is not None else "NaN"

        results.append((energy, factors))

    # Sort by energy
    results.sort(key=lambda x: x[0])

    # Write CSV
    with open(output_file, 'w') as f:
        # Header: Energy (MeV), AP (Sv/Gy), PA (Sv/Gy), ISO (Sv/Gy)
        f.write("Energy (MeV),AP (Sv/Gy),PA (Sv/Gy),ISO (Sv/Gy)\n")

        for energy, factors in results:
            # Format energy and factors. If NaN, print NaN.
            ap_val = f"{factors['AP']:.6e}" if factors['AP'] != "NaN" else "NaN"
            pa_val = f"{factors['PA']:.6e}" if factors['PA'] != "NaN" else "NaN"
            iso_val = f"{factors['ISO']:.6e}" if factors['ISO'] != "NaN" else "NaN"

            line = f"{energy:.6f},{ap_val},{pa_val},{iso_val}"
            f.write(line + "\n")

    print(f"Summary written to {output_file}")

def main():
    process_gender("jobs_male", SUMMARY_FILE_MALE)
    process_gender("jobs_female", SUMMARY_FILE_FEMALE)

if __name__ == "__main__":
    main()
