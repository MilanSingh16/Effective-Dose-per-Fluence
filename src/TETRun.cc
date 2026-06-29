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
