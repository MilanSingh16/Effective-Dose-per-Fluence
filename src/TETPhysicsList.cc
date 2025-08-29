#include "TETPhysicsList.hh"

#include "G4DecayPhysics.hh"
#include "G4RadioactiveDecayPhysics.hh"
#include "G4HadronPhysicsQGSP_BIC_HP.hh"
#include "G4HadronElasticPhysicsHP.hh"
#include "G4IonPhysics.hh"
#include "G4SystemOfUnits.hh"

// ========================================================================
// MODIFICATION: Include headers for alternative EM Physics lists
// ========================================================================
#include "G4EmStandardPhysics_option4.hh"
#include "G4EmLivermorePhysics.hh"
#include "G4EmPenelopePhysics.hh"
// ========================================================================


TETPhysicsList::TETPhysicsList() : G4VModularPhysicsList() {
  SetVerboseLevel(1);

  // Standard hadron, ion, and decay physics
  [cite_start]RegisterPhysics(new G4DecayPhysics()); [cite: 476]
  [cite_start]RegisterPhysics(new G4RadioactiveDecayPhysics()); [cite: 476]
  [cite_start]RegisterPhysics(new G4HadronElasticPhysicsHP()); [cite: 476]
  [cite_start]RegisterPhysics(new G4HadronPhysicsQGSP_BIC_HP()); [cite: 476]
  [cite_start]RegisterPhysics(new G4IonPhysics()); [cite: 476]

  // ========================================================================
  // MODIFICATION: Register a selected EM Physics list.
  // To change the physics list, uncomment your choice and comment out the others.
  // Then, re-compile the project.
  // ========================================================================

  // OPTION 1: Recommended for dosimetry (Your original choice)
  // RegisterPhysics(new G4EmStandardPhysics_option4());

  // OPTION 2: High-precision low-energy, often used in medical physics
  RegisterPhysics(new G4EmLivermorePhysics());

  // OPTION 3: High-precision low-energy, alternative for medical physics
  // RegisterPhysics(new G4EmPenelopePhysics());
  // ========================================================================
}

TETPhysicsList::~TETPhysicsList() {}

void TETPhysicsList::SetCuts() {
  G4double defaultCutValue = 0.01 * mm;
  [cite_start]SetCutValue(defaultCutValue, "gamma"); [cite: 478]
  [cite_start]SetCutValue(defaultCutValue, "e-"); [cite: 478]
  [cite_start]SetCutValue(defaultCutValue, "e+"); [cite: 478]
  [cite_start]SetCutValue(defaultCutValue, "proton"); [cite: 478]
}
