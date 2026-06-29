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

#include "TETRun.hh"
#include "G4SystemOfUnits.hh" 

TETRun::TETRun()
:G4Run(), fCollID_phantom(-1)
{
    G4SDManager* sdm = G4SDManager::GetSDMpointer();
    if(sdm) {
        if (sdm->FindSensitiveDetector("PhantomSD", false)) {
            fCollID_phantom = sdm->GetCollectionID("PhantomSD/eDep");
        }
    }
}

TETRun::~TETRun()
{
 fEdepMap.clear();
}

void TETRun::RecordEvent(const G4Event* event)
{
    // --- CRITICAL FIX: THIS LINE MUST BE HERE ---
    G4Run::RecordEvent(event); 
    // --------------------------------------------

    G4HCofThisEvent* HCE = event->GetHCofThisEvent();
    if (!HCE) return;
    
    // Phantom Hits
    if (fCollID_phantom >= 0) {
        auto* phantomEvtMap = static_cast<G4THitsMap<G4double>*>(HCE->GetHC(fCollID_phantom));
        if (phantomEvtMap) {
            for (auto const& [copyNb, edep] : *phantomEvtMap->GetMap()) {
                fEdepMap[copyNb].first += *edep;
                fEdepMap[copyNb].second += (*edep) * (*edep);
            }
        }
    }

}

void TETRun::Merge(const G4Run* run)
{
    const TETRun* localRun = static_cast<const TETRun*>(run);
    for(auto const& [copyNb, data] : localRun->fEdepMap){
        fEdepMap[copyNb].first  += data.first;
        fEdepMap[copyNb].second += data.second;
    }
    G4Run::Merge(run);
}
