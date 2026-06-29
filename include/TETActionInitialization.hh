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
