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
#include "TETPSKerma.hh" 

class TETDetectorConstruction : public G4VUserDetectorConstruction
{
public:
    TETDetectorConstruction(TETModelImport* tetData, G4bool airKermaMode = false);
    virtual ~TETDetectorConstruction();

public:
    virtual G4VPhysicalVolume* Construct();
    virtual void ConstructSDandField();
    
    G4double GetScoringVolumeMass() const { return fScoringVolumeMass; }
    // Getter for the TETModelImport data, needed by RunAction
    TETModelImport* GetTetData() const { return fTetData; }

private:
    void SetupWorldGeometry();
    void ConstructPhantom();
    G4VPhysicalVolume* ConstructForAirKerma();
    void PrintPhantomInformation();

    G4VPhysicalVolume* fWorldPhysical;
    G4LogicalVolume* fContainer_logic;
    TETModelImport* fTetData;
    G4LogicalVolume* fTetLogic;
    G4LogicalVolume* fAirBox_logic;
    G4bool             fAirKermaMode;
    G4ThreeVector      fPhantomSize;
    G4ThreeVector      fPhantomBoxMin;
    G4ThreeVector      fPhantomBoxMax;
    G4int              fNOfTetrahedrons;
    G4double           fScoringVolumeMass;
};

#endif
