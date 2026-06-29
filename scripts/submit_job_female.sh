#!/bin/bash
# MIT License
#
# Copyright (c) 2026 MilanSingh16
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

#SBATCH --job-name=Geant4_Fem
#SBATCH --nodes=1                 # 1 node per job
#SBATCH --ntasks=1                # 1 task per job
#SBATCH --cpus-per-task=48        # 48 threads per task
#SBATCH --time=08:00:00
#SBATCH --array=0-29             # 10 Energies * 3 Geometries = 30 Jobs total
#SBATCH --output=jobs_female/slurm_%A_%a.out
#SBATCH --error=jobs_female/slurm_%A_%a.err

# --- PATH CONFIGURATION ---
# Determine Project Root
if [ -n "$SLURM_SUBMIT_DIR" ]; then
    PROJECT_ROOT="$SLURM_SUBMIT_DIR"
else
    PROJECT_ROOT=$(pwd)
fi

# Check if we are inside the scripts directory
if [[ "$PROJECT_ROOT" == */scripts ]]; then
    PROJECT_ROOT="$(dirname "$PROJECT_ROOT")"
fi

echo "Project Root: $PROJECT_ROOT"

EXE_PATH="$PROJECT_ROOT/build/ICRP145phantoms"
ANALYSIS_SCRIPT="$PROJECT_ROOT/scripts/advanced_dose_analysis.py"

export PHANTOM_PATH="$PROJECT_ROOT/build/ICRP145data"

# --- ARRAY LOGIC ---
# Map SLURM_ARRAY_TASK_ID to Energy Index and Geometry
# Task ID = (Energy Index * 3) + Geometry Index
# Geometry Index: 0=AP, 1=PA, 2=ISO

ENERGY_IDX=$((SLURM_ARRAY_TASK_ID / 3))
GEO_IDX=$((SLURM_ARRAY_TASK_ID % 3))

# Map Geometry Index to String
case $GEO_IDX in
    0) GEO="AP" ;;
    1) GEO="PA" ;;
    2) GEO="ISO" ;;
    *) echo "Error: Invalid Geometry Index"; exit 1 ;;
esac

CURRENT_JOB_DIR="$PROJECT_ROOT/jobs_female/job_$ENERGY_IDX"

# Ensure log directory exists (slurm output goes here now)
mkdir -p "$PROJECT_ROOT/jobs_female"

echo "================================================="
echo "FEMALE PHANTOM RUN"
echo "Job Index: $SLURM_ARRAY_TASK_ID"
echo "Energy Index: $ENERGY_IDX"
echo "Geometry: $GEO"
echo "Running on Node: $(hostname)"
echo "Directory: $CURRENT_JOB_DIR"
echo "================================================="

if [ ! -d "$CURRENT_JOB_DIR" ]; then
    echo "ERROR: Directory not found. Run 'python3 scripts/setup_jobs.py' first."
    exit 1
fi

cd $CURRENT_JOB_DIR

# 1. Get Energy
if [ ! -f "energy.txt" ]; then
    echo "ERROR: energy.txt not found in $CURRENT_JOB_DIR"
    exit 1
fi
ENERGY_VAL=$(cat energy.txt)
echo "Energy: $ENERGY_VAL MeV"

# 2. Run Simulation for Specific Geometry
echo "-------------------------------------------------"
echo ">>> Starting Simulation for Geometry: $GEO"

GEO_DIR="$CURRENT_JOB_DIR/$GEO"
if [ ! -d "$GEO_DIR" ]; then
    echo "ERROR: Geometry directory $GEO_DIR missing."
    exit 1
fi

cd $GEO_DIR

# Run Simulation (Female: add -f)
$EXE_PATH -m run.mac -o output.out -t 48 -f > simulation.log 2>&1

if [ ! -f "output.out" ]; then
    echo "ERROR: Simulation failed for $GEO. Check simulation.log."
    exit 1
else
    # Run Analysis
    echo ">>> Running Analysis for $GEO..."
    python3 $ANALYSIS_SCRIPT output.out run.mac $ENERGY_VAL > analysis_result.txt
fi

echo ">>> Job Complete."
