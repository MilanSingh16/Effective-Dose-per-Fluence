#include "TETActionInitialization.hh"
#include "TETDetectorConstruction.hh"

// =================================================================================
//                  *** FIX: CONSTRUCTOR DEFINITION CORRECTED ***
// =================================================================================
// This now matches the declaration in the header file.
TETActionInitialization::TETActionInitialization(const TETDetectorConstruction* det, G4String _output)
 : G4VUserActionInitialization(), fDetector(det), fOutput(_output)
{}

void TETActionInitialization::BuildForMaster() const
{
 // Pass the fDetector pointer to the RunAction
 SetUserAction(new TETRunAction(fDetector, fOutput));
}

void TETActionInitialization::Build() const
{
 // Pass the fDetector pointer to the RunAction
 SetUserAction(new TETPrimaryGeneratorAction());
 SetUserAction(new TETRunAction(fDetector, fOutput));
 // SetUserAction(new TETSteppingAction());
}  
