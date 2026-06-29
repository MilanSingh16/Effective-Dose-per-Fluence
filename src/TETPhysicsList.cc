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
  G4double defaultCutValue = 0.5 * mm;
  SetCutValue(defaultCutValue, "gamma");
  SetCutValue(defaultCutValue, "e-");
  SetCutValue(defaultCutValue, "e+");
  SetCutValue(defaultCutValue, "proton");
}
