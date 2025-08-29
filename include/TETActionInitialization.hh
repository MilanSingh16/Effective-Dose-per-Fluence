#ifndef TETActionInitialization_h
#define TETActionInitialization_h 1

#include "G4VUserActionInitialization.hh"
#include "G4String.hh"
#include "TETRunAction.hh"
#include "TETSteppingAction.hh"
#include "TETPrimaryGeneratorAction.hh"

// Forward declaration to avoid circular dependencies
class TETDetectorConstruction; 

// *********************************************************************
// This UserActionInitialization class initializes UserAction classes
// *********************************************************************

class TETActionInitialization : public G4VUserActionInitialization
{
public:
 // =================================================================================
 //                *** MODIFICATION: CONSTRUCTOR SIGNATURE UPDATED ***
 // =================================================================================
 // The constructor now takes a pointer to the TETDetectorConstruction class.
 explicit TETActionInitialization(const TETDetectorConstruction* det, G4String outputFileName);
 virtual ~TETActionInitialization() = default;

 virtual void BuildForMaster() const;
 virtual void Build() const;

private:
 // =================================================================================
 //                  *** MODIFICATION: MEMBER VARIABLE ADDED ***
 // =================================================================================
 const TETDetectorConstruction* fDetector; // Pointer to the detector
 G4String fOutput;
};
#endif
