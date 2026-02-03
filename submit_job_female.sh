#!/bin/bash
#SBATCH --job-name=Geant4_Fem
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=48       # Request 48 Cores
#SBATCH --time=04:00:00
#SBATCH --array=0-40             # Range of jobs
#SBATCH --output=jobs_female/job_%a/slurm_%A_%a.out
#SBATCH --error=jobs_female/job_%a/slurm_%A_%a.err

# --- PATH CONFIGURATION ---
PROJECT_ROOT=$(pwd)
EXE_PATH="$PROJECT_ROOT/build/ICRP145phantoms"
ANALYSIS_SCRIPT="$PROJECT_ROOT/mac/advanced_dose_analysis.py"

# Point to data folder in build
export PHANTOM_PATH="$PROJECT_ROOT/build/ICRP145data" 

# --- ARRAY LOGIC ---
JOB_ID=$SLURM_ARRAY_TASK_ID
CURRENT_JOB_DIR="$PROJECT_ROOT/jobs_female/job_$JOB_ID"

echo "================================================="
echo "FEMALE PHANTOM RUN: Index $JOB_ID"
echo "Running on Node: $(hostname)"
echo "Directory: $CURRENT_JOB_DIR"
echo "================================================="

if [ ! -d "$CURRENT_JOB_DIR" ]; then
    echo "ERROR: Directory not found. Run 'python3 setup_sweep_female.py' first."
    exit 1
fi

cd $CURRENT_JOB_DIR

# 1. Run Geant4 Simulation
# USES -t 48 AND -f (Female)
echo ">>> Starting Geant4 Simulation (Female)..."
$EXE_PATH -m run.mac -o output.out -t 48 -f > simulation.log 2>&1

if [ ! -f "output.out" ]; then
    echo "ERROR: Simulation failed."
    exit 1
fi

# 2. Get Energy
ENERGY_VAL=$(cat energy.txt)

# 3. Run Analysis
echo ">>> Running Analysis..."
python3 $ANALYSIS_SCRIPT output.out run.mac $ENERGY_VAL > analysis_result.txt

echo ">>> Job Complete."
