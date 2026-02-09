#include "TETRun.hh"
#include "G4SystemOfUnits.hh" 

TETRun::TETRun()
:G4Run(), fCollID_phantom(-1), fCollID_air(-1)
{
    G4SDManager* sdm = G4SDManager::GetSDMpointer();
    if(sdm) {
        // Check if PhantomSD exists before asking for its collection
        if (sdm->FindSensitiveDetector("PhantomSD", false)) {
            fCollID_phantom = sdm->GetCollectionID("PhantomSD/eDep");
        }

        // Check if AirSD exists before asking for its collection
        if (sdm->FindSensitiveDetector("AirSD", false)) {
            fCollID_air = sdm->GetCollectionID("AirSD/kerma");
        }
    }
}

TETRun::~TETRun()
{
 fEdepMap.clear();
}

void TETRun::RecordEvent(const G4Event* event)
{
    // --- CRITICAL FIX: Increment the base class event counter ---
    G4Run::RecordEvent(event); 
    // ------------------------------------------------------------

    G4HCofThisEvent* HCE = event->GetHCofThisEvent();
    if (!HCE) return;
    
    // Safely process hits for the phantom
    if (fCollID_phantom >= 0) {
        auto* phantomEvtMap = static_cast<G4THitsMap<G4double>*>(HCE->GetHC(fCollID_phantom));
        if (phantomEvtMap) {
            for (auto const& [copyNb, edep] : *phantomEvtMap->GetMap()) {
                fEdepMap[copyNb].first += *edep;
                fEdepMap[copyNb].second += (*edep) * (*edep);
            }
        }
    }

    // Safely process hits for the air kerma calculation
    if (fCollID_air >= 0) {
        auto* airEvtMap = static_cast<G4THitsMap<G4double>*>(HCE->GetHC(fCollID_air));
        if (airEvtMap) {
            for (auto const& [copyNb, kerma] : *airEvtMap->GetMap()) {
                fEdepMap[copyNb].first += *kerma;
                fEdepMap[copyNb].second += (*kerma) * (*kerma);
            }
        }
    }
}

void TETRun::Merge(const G4Run* run)
{
 EDEPMAP localMap = static_cast<const TETRun*>(run)->fEdepMap;

 for(auto const& [copyNb, data] : localMap){
	 fEdepMap[copyNb].first  += data.first;
     fEdepMap[copyNb].second += data.second;
	}

 G4Run::Merge(run);
}
