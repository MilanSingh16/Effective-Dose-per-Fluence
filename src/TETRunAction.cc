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

    fRunID = aRun->GetRunID();

    if (fTetData) {
        std::ofstream ofs(fOutputFile.c_str());
        PrintResult(ofs);
        ofs.close();
        PrintResult(G4cout);
    }
    else {
        std::ofstream ofs(fOutputFile.c_str());
        PrintAirKermaResult(ofs);
        ofs.close();
        PrintAirKermaResult(G4cout);
    }
}

void TETRunAction::PrintAirKermaResult(std::ostream &out)
{
    using namespace std;
    EDEPMAP edepMap = *fRun->GetEdepMap();

    out << G4endl
        << "=====================================================================" << G4endl
        << " Run #" << fRunID << " / Number of event processed : " << fNumOfEvent    << G4endl
        << "=====================================================================" << G4endl;

    auto kermaData = edepMap.find(0); // Kerma is scored with index 0 in a non-parameterised volume

    if (kermaData == edepMap.end()) {
        out << " No energy was transferred in this run (no kerma scored)." << G4endl;
    } else {
        G4double totalEnergyTransferred = kermaData->second.first;
        G4double totalEnergyTransferred2 = kermaData->second.second;

        G4double airMass = fDetector->GetScoringVolumeMass();

        G4double meanKermaPerEvent = 0.0;
        G4double relativeE = 1.0;

        if (fNumOfEvent > 1 && airMass > 0) {
            meanKermaPerEvent = (totalEnergyTransferred / airMass) / fNumOfEvent;
            
            G4double kerma_sum  = totalEnergyTransferred / airMass;
            G4double kerma2_sum = totalEnergyTransferred2 / (airMass * airMass);

            G4double variance = (kerma2_sum/fNumOfEvent - (kerma_sum/fNumOfEvent)*(kerma_sum/fNumOfEvent));
            variance = variance / (fNumOfEvent - 1);
            
            if (meanKermaPerEvent > 0) {
                relativeE = sqrt(variance) / meanKermaPerEvent;
            }
            
            out << " Air Kerma Calculation Result:" << G4endl;
            out << " -----------------------------" << G4endl;
            out << " Total Energy Transferred to Air Box: " << scientific << G4BestUnit(totalEnergyTransferred, "Energy") << G4endl;
            out << " Mass of Scoring Air Box: " << fixed << setprecision(6) << G4BestUnit(airMass, "Mass") << G4endl;
            out << " Air Kerma per source particle: " << scientific << meanKermaPerEvent / (joule/kg) << " Gy/source" << G4endl;
            out << " Relative Error: " << fixed << setprecision(4) << relativeE << G4endl;
        } else {
             out << " Could not calculate Kerma (NumOfEvent <= 1 or AirMass is zero)." << G4endl;
        }
    }

    out << "=====================================================================" << G4endl << G4endl;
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
        << setw(19) << "Dose (Gy/source)"
        << setw(19) << "Relative Error" << G4endl;

    out.precision(3);
    auto massMap = fTetData->GetMassMap();
    for(auto const& [organID, mass] : massMap){
        G4double meanDose = 0.0;
        G4double relativeE = 1.0;
        if (fNumOfEvent > 1 && mass > 0) {
            auto edepData = edepMap.find(organID);
            if(edepData != edepMap.end()){
                G4double totalEdep = edepData->second.first;
                G4double totalEdep2 = edepData->second.second;

                meanDose = (totalEdep / mass) / fNumOfEvent;
                G4double dose_sum = totalEdep / mass;
                G4double dose2_sum = totalEdep2 / (mass*mass);
                
                G4double variance = (dose2_sum/fNumOfEvent - (dose_sum/fNumOfEvent)*(dose_sum/fNumOfEvent));
                variance = variance / (fNumOfEvent - 1);

                if (meanDose > 0) {
                    relativeE = sqrt(variance) / meanDose;
                }
            }
        }

        out << setw(8)  << organID << "| "
            << setw(19) << fixed      << mass/g;
        out << setw(19) << scientific << meanDose/(joule/kg);
        out << setw(19) << fixed      << relativeE << G4endl;
    }
    out << "=====================================================================" << G4endl << G4endl;
}

