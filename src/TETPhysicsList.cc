#include "TETPhysicsList.hh"

#include "G4DecayPhysics.hh"
#include "G4RadioactiveDecayPhysics.hh"
#include "G4HadronPhysicsQGSP_BIC_HP.hh"
#include "G4HadronElasticPhysicsHP.hh"
#include "G4IonPhysics.hh"
#include "G4SystemOfUnits.hh"

// ========================================================================
// MODIFICATION: Include header for the G4EmStandardPhysics_option4 list
// ========================================================================
#include "G4EmStandardPhysics_option4.hh"

// #include "G4EmLivermorePhysics.hh"

TETPhysicsList::TETPhysicsList() : G4VModularPhysicsList() {
  SetVerboseLevel(1);

  // Standard hadron, ion, and decay physics
  RegisterPhysics(new G4DecayPhysics());
  RegisterPhysics(new G4RadioactiveDecayPhysics());
  RegisterPhysics(new G4HadronElasticPhysicsHP());
  RegisterPhysics(new G4HadronPhysicsQGSP_BIC_HP());
  RegisterPhysics(new G4IonPhysics());

  // ========================================================================
  // MODIFICATION: Register the most recommended EM Physics list for dosimetry
  // ========================================================================
  RegisterPhysics(new G4EmStandardPhysics_option4());
  // RegisterPhysics(new G4EmLivermorePhysics());

}

TETPhysicsList::~TETPhysicsList() {}

void TETPhysicsList::SetCuts() {
  G4double defaultCutValue = 1.0 * mm;
  SetCutValue(defaultCutValue, "gamma");
  SetCutValue(defaultCutValue, "e-");
  SetCutValue(defaultCutValue, "e+");
  SetCutValue(defaultCutValue, "proton");
}
