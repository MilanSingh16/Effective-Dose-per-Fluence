#ifndef TETSteppingAction_h
#define TETSteppingAction_h 1

#include "G4UserSteppingAction.hh"
#include "globals.hh"
#include "G4ThreeVector.hh"
#include "G4Step.hh"
#include "G4RunManager.hh"
#include "G4UnitsTable.hh"

class G4LogicalVolume;

class TETSteppingAction : public G4UserSteppingAction
{
 public:
    explicit TETSteppingAction();
    virtual ~TETSteppingAction() = default;

    virtual void UserSteppingAction(const G4Step*) override;

 private:
    G4double fKCarTolerance;
    G4int    fStepCounter;
    G4bool   fCheckFlag;
};

#endif 
