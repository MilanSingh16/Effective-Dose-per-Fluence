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
import re

# Output files
SUMMARY_FILE_MALE = "summary_male.csv"
SUMMARY_FILE_FEMALE = "summary_female.csv"
SUMMARY_FILE_AVERAGE = "summary_average.csv"

# Geometries to read in order
GEOMETRIES = ["AP", "PA", "ISO"]

def parse_conversion_factor(file_path):
    """
    Reads the output of advanced_dose_analysis.py to find the final result.
    Looks for line: "BATCH_RESULT: {energy} {conversion} {rel_error}"
    Returns (conversion, rel_error)
    """
    if not os.path.exists(file_path):
        return None, None

    with open(file_path, 'r') as f:
        content = f.read()
        # Updated regex to capture conversion and relative error
        match = re.search(r"BATCH_RESULT:\s+([0-9\.\+eE\-]+)\s+([0-9\.\+eE\-]+)\s+([0-9\.\+eE\-]+)", content)
        if match:
            return float(match.group(2)), float(match.group(3))

        # Fallback for old format (should not happen with new analysis script but good for safety)
        match_old = re.search(r"BATCH_RESULT:\s+([0-9\.\+eE\-]+)\s+([0-9\.\+eE\-]+)", content)
        if match_old:
             return float(match_old.group(2)), 0.0

    return None, None

def process_gender(job_dir, output_file):
    if not os.path.exists(job_dir):
        print(f"Directory {job_dir} not found. Skipping.")
        return {}

    print(f"Processing {job_dir}...")
    results = {} # Key: Energy, Value: {Geo: (Factor, Error)}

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
            val, err = parse_conversion_factor(geo_path)
            if val is not None:
                factors[geo] = (val, err)
            else:
                factors[geo] = ("NaN", "NaN")

        results[energy] = factors

    # Sort keys for writing
    sorted_energies = sorted(results.keys())

    # Write CSV
    with open(output_file, 'w') as f:
        # Header: Energy (MeV), AP E/Phi (pSv*cm2), AP E/Phi Error, PA E/Phi (pSv*cm2), PA E/Phi Error, ISO E/Phi (pSv*cm2), ISO E/Phi Error
        header = "Energy (MeV)"
        for geo in GEOMETRIES:
            header += f",{geo} E/Phi (pSv*cm2),{geo} E/Phi Error"
        f.write(header + "\n")

        for energy in sorted_energies:
            line = f"{energy:.10e}"

            geo_data = results[energy]
            for geo in GEOMETRIES:
                if geo in geo_data:
                    val, err = geo_data[geo]
                    if val != "NaN":
                        line += f",{val:.6e},{err:.6e}"
                    else:
                        line += ",NaN,NaN"
                else:
                    line += ",NaN,NaN"

            f.write(line + "\n")

    print(f"Summary written to {output_file}")
    return results

def calculate_average_gender(male_data, female_data, output_file):
    print(f"Calculating averages to {output_file}...")

    # Get all unique energies
    all_energies = set(male_data.keys()) | set(female_data.keys())
    sorted_energies = sorted(list(all_energies))

    with open(output_file, 'w') as f:
        # Header: Energy (MeV), AP E/Phi (pSv*cm2), PA E/Phi (pSv*cm2), ISO E/Phi (pSv*cm2)
        f.write("Energy (MeV),AP E/Phi (pSv*cm2),PA E/Phi (pSv*cm2),ISO E/Phi (pSv*cm2)\n")

        for energy in sorted_energies:
            line = f"{energy:.10e}"

            for geo in GEOMETRIES:
                val_m = male_data.get(energy, {}).get(geo, ("NaN", "NaN"))[0]
                val_f = female_data.get(energy, {}).get(geo, ("NaN", "NaN"))[0]

                # Check for "NaN" string explicitly before math
                m_is_nan = (val_m == "NaN")
                f_is_nan = (val_f == "NaN")

                if not m_is_nan and not f_is_nan:
                    avg = (val_m + val_f) / 2.0
                    line += f",{avg:.6e}"
                elif not m_is_nan:
                    line += f",{val_m:.6e}" # Fallback if only one exists? Or NaN? Let's treat as partial data.
                elif not f_is_nan:
                     line += f",{val_f:.6e}"
                else:
                    line += ",NaN"

            f.write(line + "\n")

    print(f"Average summary written to {output_file}")

def main():
    # Determine project root (parent of the scripts directory)
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir)
    print(f"Project Root: {project_root}")

    # Paths
    male_job_dir = os.path.join(project_root, "jobs_male")
    female_job_dir = os.path.join(project_root, "jobs_female")

    male_out = os.path.join(project_root, SUMMARY_FILE_MALE)
    female_out = os.path.join(project_root, SUMMARY_FILE_FEMALE)
    avg_out = os.path.join(project_root, SUMMARY_FILE_AVERAGE)

    male_results = process_gender(male_job_dir, male_out)
    female_results = process_gender(female_job_dir, female_out)

    # Pass dictionaries directly
    calculate_average_gender(male_results, female_results, avg_out)

if __name__ == "__main__":
    main()
