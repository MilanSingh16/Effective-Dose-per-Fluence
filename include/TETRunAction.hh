#ifndef TETRunAction_h
#define TETRunAction_h 1

#include <ostream>
#include <fstream>
#include <map>

#include "G4RunManager.hh"
#include "G4UnitsTable.hh"
#include "G4UserRunAction.hh"
#include "G4SystemOfUnits.hh"

#include "TETRun.hh"
#include "TETModelImport.hh"
#include "TETDetectorConstruction.hh" 

class TETRunAction : public G4UserRunAction
{
public:
 explicit TETRunAction(const TETDetectorConstruction* det, G4String output);
 virtual ~TETRunAction() = default;

public:
 virtual G4Run* GenerateRun() override;
 virtual void BeginOfRunAction(const G4Run*) override;
 virtual void EndOfRunAction(const G4Run*) override;

 void PrintResult(std::ostream &out);
 void PrintAirKermaResult(std::ostream &out);
  
private:
 const TETDetectorConstruction* fDetector; 
 TETModelImport* fTetData;
 TETRun* fRun;
 G4int           fNumOfEvent;
 G4int           fRunID;
 G4String        fOutputFile;
};
#endif
