//
// ********************************************************************
// * License and Disclaimer                                           *
// *                                                                  *
// * The  Geant4 software  is  copyright of the Copyright Holders  of *
// * the Geant4 Collaboration.  It is provided  under  the terms  and *
// * conditions of the Geant4 Software License,  included in the file *
// * LICENSE and available at  http://cern.ch/geant4/license .  These *
// * include a list of copyright holders.                             *
// *                                                                  *
// * Neither the authors of this software system, nor their employing *
// * institutes,nor the agencies providing financial support for this *
// * work  make  any representation or  warranty, express or implied, *
// * regarding  this  software system or assume any liability for its *
// * use.  Please see the license in the file  LICENSE  and URL above *
// * for the full disclaimer and the limitation of liability.         *
// *                                                                  *
// * This  code  implementation is the result of  the  scientific and *
// * technical work of the GEANT4 collaboration.                      *
// * By using,  copying,  modifying or  distributing the software (or *
// * any work based  on the software)  you  agree  to acknowledge its *
// * use  in  resulting  scientific  publications,  and indicate your *
// * acceptance of all terms of the Geant4 Software license.          *
// ********************************************************************
//
// Author: Haegin Han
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

#include "TETRunAction.hh"
#include "G4NistManager.hh"

TETRunAction::TETRunAction(const TETDetectorConstruction* det, G4String _output)
:G4UserRunAction(), fDetector(det), fRun(nullptr), fNumOfEvent(0), fRunID(0), fOutputFile(_output)
{
    if(fDetector) fTetData = fDetector->GetTetData();
    else fTetData = nullptr;
}


G4Run* TETRunAction::GenerateRun()
{
    fRun = new TETRun();
    return fRun;
}

void TETRunAction::BeginOfRunAction(const G4Run* aRun)
{
    fNumOfEvent = aRun->GetNumberOfEventToBeProcessed();
    G4RunManager::GetRunManager()->SetPrintProgress(int(fNumOfEvent*0.1));
}

void TETRunAction::EndOfRunAction(const G4Run* aRun)
{
    if(!isMaster) return;

    // Use the actual number of events processed from the run object
    // This is safer if the run was aborted or the counter logic changed
    fNumOfEvent = aRun->GetNumberOfEvent();
    fRunID = aRun->GetRunID();

    if (fTetData) {
        std::ofstream ofs(fOutputFile.c_str());
        PrintResult(ofs);
        ofs.close();
        PrintResult(G4cout);
    }
}

void TETRunAction::PrintResult(std::ostream &out)
{
    using namespace std;
    EDEPMAP edepMap = *fRun->GetEdepMap();

    out << G4endl
        << "=====================================================================" << G4endl
        << " Run #" << fRunID << " / Number of event processed : " << fNumOfEvent    << G4endl
        << "=====================================================================" << G4endl
        << "organ ID| "
        << setw(19) << "Organ Mass (g)"
        // --- CHANGED: Output header to match data (Energy, NOT Dose) ---
        << setw(19) << "Energy Dep (MeV)" 
        << setw(19) << "Relative Error" << G4endl;

    out.precision(3);
    auto massMap = fTetData->GetMassMap();
    for(auto const& [organID, mass] : massMap){
        
        G4double totalEdep = 0.0;
        G4double relativeE = 0.0;

        if (fNumOfEvent > 0) {
            auto edepData = edepMap.find(organID);
            if(edepData != edepMap.end()){
                // --- CHANGED: Get Raw Total Energy (MeV) ---
                totalEdep = edepData->second.first;
                G4double totalEdep2 = edepData->second.second;

                // Calculate Error
                if (fNumOfEvent > 1) {
                    G4double meanEdep = totalEdep / fNumOfEvent;
                    G4double var = (totalEdep2/fNumOfEvent - meanEdep*meanEdep);
                    var = var / (fNumOfEvent - 1);
                    if (meanEdep > 0 && var > 0) {
                        relativeE = sqrt(var) / meanEdep;
                    }
                }
            }
        }

        out << setw(8)  << organID << "| "
            << setw(19) << fixed      << mass/g;
        // --- CHANGED: Output Total Energy (MeV) directly ---
        // This matches what 'advanced_dose_analysis.py' expects (energy_MeV)
        out << setw(19) << scientific << totalEdep; 
        out << setw(19) << fixed      << relativeE << G4endl;
    }
    out << "=====================================================================" << G4endl << G4endl;
}
