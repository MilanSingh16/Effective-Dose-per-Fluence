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

#ifndef TETDetectorConstruction_h
#define TETDetectorConstruction_h 1

#include "G4VUserDetectorConstruction.hh"
#include "globals.hh"
#include "G4ThreeVector.hh"
#include "G4NistManager.hh"
#include "G4Box.hh"
#include "G4LogicalVolume.hh"
#include "G4VPhysicalVolume.hh"
#include "G4PVPlacement.hh"
#include "G4PVParameterised.hh"
#include "G4SDManager.hh"
#include "G4MultiFunctionalDetector.hh"
#include "G4PSEnergyDeposit.hh"
#include "G4SystemOfUnits.hh"
#include "G4PhysicalConstants.hh"

#include "TETModelImport.hh"
#include "TETParameterisation.hh"
#include "TETPSEnergyDeposit.hh"

class TETDetectorConstruction : public G4VUserDetectorConstruction
{
public:
    TETDetectorConstruction(TETModelImport* tetData);
    virtual ~TETDetectorConstruction();

public:
    virtual G4VPhysicalVolume* Construct();
    virtual void ConstructSDandField();
    
    // Getter for the TETModelImport data, needed by RunAction
    TETModelImport* GetTetData() const { return fTetData; }

private:
    void SetupWorldGeometry();
    void ConstructPhantom();
    void PrintPhantomInformation();

    G4VPhysicalVolume* fWorldPhysical;
    G4LogicalVolume* fContainer_logic;
    TETModelImport* fTetData;
    G4LogicalVolume* fTetLogic;
    G4ThreeVector      fPhantomSize;
    G4ThreeVector      fPhantomBoxMin;
    G4ThreeVector      fPhantomBoxMax;
    G4int              fNOfTetrahedrons;
};

#endif
