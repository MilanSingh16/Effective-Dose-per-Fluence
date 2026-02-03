#!/bin/bash
#SBATCH --job-name=Geant4_Test
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=48       # UPDATED: Request 48 cores for the test
#SBATCH --time=00:30:00          # Short time limit for testing
#SBATCH --output=test_job.out
#SBATCH --error=test_job.err

# --- PATH CONFIGURATION ---
PROJECT_ROOT=$(pwd)
EXE_PATH="$PROJECT_ROOT/build/ICRP145phantoms"
ANALYSIS_SCRIPT="$PROJECT_ROOT/mac/advanced_dose_analysis.py"

# --- CRITICAL FIX: Point to the Data Directory ---
# Ensures the simulation finds the phantom files
export PHANTOM_PATH="$PROJECT_ROOT/build/ICRP145data" 

# --- MANUAL SELECTION ---
# Change this number to test different jobs (e.g., 0, 10, 20)
JOB_ID=10
CURRENT_JOB_DIR="$PROJECT_ROOT/jobs/job_$JOB_ID"

echo "================================================="
echo "TEST RUN: Executing Single Job Index: $JOB_ID"
echo "Running on Node: $(hostname)"
echo "Directory: $CURRENT_JOB_DIR"
echo "Data Path: $PHANTOM_PATH"
echo "================================================="

# Sanity Check
if [ ! -d "$CURRENT_JOB_DIR" ]; then
    echo "ERROR: Job directory not found. Did you run 'python3 setup_sweep.py'?"
    exit 1
fi

cd $CURRENT_JOB_DIR

# ---------------------------------------------------------
# STEP 1: RUN GEANT4 SIMULATION
# ---------------------------------------------------------
# UPDATED: Added '-t 48' to force 48 threads
echo ">>> Starting Geant4 Simulation..."
$EXE_PATH -m run.mac -o output.out -t 48 > simulation.log 2>&1

# Check if it worked
if [ ! -f "output.out" ]; then
    echo "ERROR: Simulation failed to produce output.out"
    echo "Check 'jobs/job_$JOB_ID/simulation.log' for details."
    exit 1
fi

# ---------------------------------------------------------
# STEP 2: GET ENERGY VALUE
# ---------------------------------------------------------
ENERGY_VAL=$(cat energy.txt)
echo ">>> Energy for this run: $ENERGY_VAL MeV"

# ---------------------------------------------------------
# STEP 3: RUN ANALYSIS
# ---------------------------------------------------------
echo ">>> Running Analysis..."
python3 $ANALYSIS_SCRIPT output.out run.mac $ENERGY_VAL > analysis_result.txt

# ---------------------------------------------------------
# STEP 4: VERIFY OUTPUT
# ---------------------------------------------------------
echo "================================================="
echo ">>> TEST COMPLETE. Analysis Result:"
if [ -f "analysis_result.txt" ]; then
    cat analysis_result.txt
else
    echo "Analysis failed to produce a result file."
fi
echo "================================================="
