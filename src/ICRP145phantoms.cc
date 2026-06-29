//
// ********************************************************************
// * License and Disclaimer                                           *
// * *
// * The  Geant4 software  is  copyright of the Copyright Holders  of *
// * the Geant4 Collaboration. It is provided  under  the terms and   *
// * conditions of the Geant4 Software License,  included in the file *
// * LICENSE and available at  http://cern.ch/geant4/license . These  *
// * include a list of copyright holders.                             *
// * *
// * Neither the authors of this software system, nor their employing *
// * institutes,nor the agencies providing financial support for this *
// * work  make  any representation or  warranty, express or implied, *
// * regarding  this  software system or assume any liability for its *
// * use.  Please see the license in the file  LICENSE  and URL above *
// * for the full disclaimer and the limitation of liability.         *
// * *
// * This  code  implementation is the result of  the  scientific and *
// * technical work of the GEANT4 collaboration.                      *
// * By using,  copying,  modifying or  distributing the software (or *
// * any work based  on the software)  you  agree  to acknowledge its *
// * use  in  resulting  scientific  publications,  and indicate your *
// * acceptance of all terms of the Geant4 Software license.          *
// ********************************************************************
//
// Author: Haegin Han & Gemini
// Contributor: Min Cheol Han, Bangho Shin, Chansoo Choi, Yeon Soo Yeom, 
//              Jonghwi Jeong, Chan Hyeong Kim
// Reference: ICRP Publication 145. Ann. ICRP 49(3), 2020.
// Geant4 Contributors: J. Allison and S. Guatelli
//
// --------------------------------------------------------------------
// Modified by Milan Singh, 2026.
// Custom modifications are provided under the MIT License.
// --------------------------------------------------------------------
//

#include "TETDetectorConstruction.hh"
#include "TETModelImport.hh"
#include "TETActionInitialization.hh"
#include "G4RunManagerFactory.hh"
#include "G4UImanager.hh"
#include "G4UIterminal.hh"
#include "G4VisExecutive.hh"
#include "G4UIExecutive.hh"
#include "Randomize.hh"
#include "TETPhysicsList.hh"

void PrintUsage()
{
    G4cerr << "Usage: ./ICRP145phantoms -m [MACRO] -o [OUTPUT] [-f (female)] [-t THREADS]" << G4endl;
    G4cerr << "Example: ./ICRP145phantoms -m xray.mac -t 48" << G4endl;
}

int main(int argc, char** argv)
{
    G4String macro;
    G4String output;
    G4bool isAF(false);
    G4int nThreads = 4; // Default to 4 if not specified
    G4UIExecutive* ui = nullptr;

    // --- ARGUMENT PARSING ---
    for (G4int i = 1; i < argc; i++) {
        if (G4String(argv[i]) == "-m") {
            macro = argv[i+1];
            i++;
        }
        else if (G4String(argv[i]) == "-o") {
            output = argv[i+1];
            i++;
        }
        else if (G4String(argv[i]) == "-t") { // NEW: Handle Thread Count
            nThreads = G4UIcommand::ConvertToInt(argv[i+1]);
            i++;
        }
        else if (G4String(argv[i]) == "-f") {
            isAF = true;
        }
        else {
            PrintUsage();
            return 1;
        }
    }

    if (!macro.size()) {
        ui = new G4UIExecutive(argc, argv);
    }
    else if (!output.size()) {
        output = macro + ".out";
    }
    
    auto* runManager = G4RunManagerFactory::CreateRunManager();
    // Use the variable we parsed from arguments
    runManager->SetNumberOfThreads(nThreads);
    G4cout << ">>> THREADS SET TO: " << nThreads << G4endl;
    
    TETModelImport* tetData = new TETModelImport(isAF, ui);

    auto* detectorConstruction = new TETDetectorConstruction(tetData);
    runManager->SetUserInitialization(detectorConstruction);
    runManager->SetUserInitialization(new TETPhysicsList());    
    runManager->SetUserInitialization(new TETActionInitialization(detectorConstruction, output));
    
    runManager->Initialize();

    G4VisManager* visManager = new G4VisExecutive;
    visManager->Initialise();
    
    G4UImanager* UImanager = G4UImanager::GetUIpointer();

    if (!ui) {
        G4String command = "/control/execute ";
        UImanager->ApplyCommand(command + macro);
    }
    else {
        UImanager->ApplyCommand("/control/execute init_vis.mac");
        ui->SessionStart();
        delete ui;
    }

    delete visManager;
    delete runManager;
}
