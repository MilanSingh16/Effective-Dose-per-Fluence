#!/usr/bin/env python3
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
import subprocess
import sys

# --- Configuration ---
# The name of the directory to store build files.
BUILD_DIRECTORY = "build"
# The number of CPU cores to use for compilation.
CPU_CORES = 12
# ---------------------

def main():
    """
    Cleans and rebuilds the Geant4 project.
    This script must be located in the root directory of your project.
    """
    try:
        # Get the absolute path of the directory where the script is located
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        build_path = os.path.join(project_root, BUILD_DIRECTORY)

        # --- Step 1: Remove the old build directory ---
        if os.path.exists(build_path):
            print(f"--- Removing old build directory: {build_path}")
            # shutil.rmtree is a safe and cross-platform way to delete a directory tree
            shutil.rmtree(build_path)
        else:
            print(f"--- Build directory not found, skipping removal.")

        # --- Step 2: Create a new build directory ---
        print(f"--- Creating new build directory: {build_path}")
        os.mkdir(build_path)

        # --- Step 3: Run CMake ---
        print(f"\n--- Running CMake to configure the project...")
        # The '..' tells CMake that the source directory is one level up
        cmake_command = ["cmake", ".."]
        # We run the command from within the build directory
        subprocess.run(cmake_command, cwd=build_path, check=True)

        # --- Step 4: Run Make ---
        print("\n--- Compiling the project with 'make'...")
        # Using -j{CPU_CORES} to compile in parallel
        make_command = ["make", f"-j{CPU_CORES}"]
        subprocess.run(make_command, cwd=build_path, check=True)

        print("\n\n--- Build complete! ---")
        print(f"The executable is now available in the '{BUILD_DIRECTORY}' directory.")

    except FileNotFoundError as e:
        print(f"\n[ERROR] Command not found: {e.filename}. Is CMake or Make installed and in your system's PATH?", file=sys.stderr)
        sys.exit(1)
    except subprocess.CalledProcessError as e:
        # This error is raised if any of the commands return a non-zero exit code (i.e., they fail)
        print(f"\n[ERROR] A build step failed with exit code {e.returncode}.", file=sys.stderr)
        print(f"--- Command: {' '.join(e.cmd)}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"\n[ERROR] An unexpected error occurred: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
