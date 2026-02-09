#include "TETDetectorConstruction.hh"
#include "G4VisAttributes.hh"
#include "G4UnitsTable.hh" 

// Constructor
TETDetectorConstruction::TETDetectorConstruction(TETModelImport* _tetData, G4bool airKermaMode)
:G4VUserDetectorConstruction(), fWorldPhysical(nullptr), fContainer_logic(nullptr), fTetData(_tetData), fTetLogic(nullptr), 
 fAirBox_logic(nullptr), fAirKermaMode(airKermaMode), fScoringVolumeMass(0.)
{
    if (!fAirKermaMode && fTetData) {
        fPhantomSize      = fTetData -> GetPhantomSize();
        fPhantomBoxMin    = fTetData -> GetPhantomBoxMin();
        fPhantomBoxMax    = fTetData -> GetPhantomBoxMax();
        fNOfTetrahedrons = fTetData -> GetNumTetrahedron();
    }
}

// Destructor
TETDetectorConstruction::~TETDetectorConstruction()
{
  if (fTetData) delete fTetData;
}

// Main construction method called by the Run Manager
G4VPhysicalVolume* TETDetectorConstruction::Construct()
{
    if (fAirKermaMode) {
        return ConstructForAirKerma();
    }
    else {
        SetupWorldGeometry();
        ConstructPhantom();
        PrintPhantomInformation();
        return fWorldPhysical;
    }
}

// ========================================================================
// MODIFIED METHOD: Constructs the corrected geometry for air kerma
// ========================================================================
G4VPhysicalVolume* TETDetectorConstruction::ConstructForAirKerma()
{
    G4cout << G4endl << "======================================================" << G4endl;
    G4cout << "=== DetectorConstruction: Building in Air Kerma Mode ===" << G4endl;
    G4cout << "======================================================" << G4endl;
    
    // World Volume (Vacuum)
    G4double worldXYZ = 4.0 * m;
    G4Material* vacuum = G4NistManager::Instance()->FindOrBuildMaterial("G4_Galactic");
    G4VSolid* worldSolid = new G4Box("worldSolid", worldXYZ / 2, worldXYZ / 2, worldXYZ / 2);
    G4LogicalVolume* worldLogical = new G4LogicalVolume(worldSolid, vacuum, "worldLogical");
    fWorldPhysical = new G4PVPlacement(nullptr, G4ThreeVector(), worldLogical, "worldPhysical", nullptr, false, 0, false);
    
    // Material Definition (ICRU Dry Air)
    G4NistManager* nist = G4NistManager::Instance();
    G4Element* elN = nist->FindOrBuildElement("N");
    G4Element* elO = nist->FindOrBuildElement("O");
    G4Element* elAr = nist->FindOrBuildElement("Ar");
    G4Element* elC = nist->FindOrBuildElement("C");
    G4double density = 1.205e-3 * g/cm3;
    G4Material* dryAir = new G4Material("ICRP116_DryAir", density, 4);
    dryAir->AddElement(elN, 0.755268);
    dryAir->AddElement(elO, 0.231781);
    dryAir->AddElement(elAr, 0.012827);
    dryAir->AddElement(elC, 0.000124);

    // Scoring Box (1cm side) placed directly in vacuum
    G4double halfXYZ = 0.5 * cm; // Use 0.5 cm for a 1cm x 1cm x 1cm box
    G4Box* scoringAirBoxSolid = new G4Box("scoringAirBoxSolid", halfXYZ, halfXYZ, halfXYZ);
    fAirBox_logic = new G4LogicalVolume(scoringAirBoxSolid, dryAir, "airBoxLogical_SD");

    // Place the scoring box directly in the vacuum world at the origin.
    new G4PVPlacement(nullptr, G4ThreeVector(), fAirBox_logic, "airBoxPhysical_SD", worldLogical, false, 0, true);
    fAirBox_logic->SetVisAttributes(new G4VisAttributes(G4Colour::Cyan()));

    fScoringVolumeMass = scoringAirBoxSolid->GetCubicVolume() * dryAir->GetDensity();
    
    G4cout << " >> Scoring volume mass for Kerma calculation: " 
           << G4BestUnit(fScoringVolumeMass, "Mass") << G4endl;
           
    return fWorldPhysical;
}

// Sets up the world and container for the phantom simulation
void TETDetectorConstruction::SetupWorldGeometry()
{
    G4double worldXYZ = 10. * m;
    G4Material* vacuum = G4NistManager::Instance()->FindOrBuildMaterial("G4_Galactic");

    G4VSolid* worldSolid = new G4Box("worldSolid", worldXYZ/2, worldXYZ/2, worldXYZ/2);
    auto* worldLogical = new G4LogicalVolume(worldSolid,vacuum,"worldLogical");
    fWorldPhysical = new G4PVPlacement(nullptr,G4ThreeVector(), worldLogical,"worldPhysical", nullptr, false,0,false);

    auto* containerSolid = new G4Box("phantomBox", fPhantomSize.x()/2 + 10.*cm,
                                         fPhantomSize.y()/2 + 10.*cm,
                                        fPhantomSize.z()/2 + 10.*cm);
    fContainer_logic = new G4LogicalVolume(containerSolid, vacuum, "phantomLogical");
    new G4PVPlacement(nullptr, G4ThreeVector(), fContainer_logic, "PhantomPhysical", worldLogical, false, 0);

    fContainer_logic->SetOptimisation(TRUE);
    fContainer_logic->SetSmartless( 0.5 );
}

void TETDetectorConstruction::ConstructPhantom()
{
    G4VSolid* tetraSolid = new G4Tet("TetSolid", G4ThreeVector(),
                                   G4ThreeVector(1.*cm,0,0),
                                   G4ThreeVector(0,1.*cm,0),
                                   G4ThreeVector(0,0,1.*cm));

     G4Material* vacuum = G4NistManager::Instance()->FindOrBuildMaterial("G4_Galactic");
     fTetLogic = new G4LogicalVolume(tetraSolid, vacuum, "TetLogic");

     new G4PVParameterised("wholePhantom",fTetLogic,fContainer_logic,
                         kUndefined, fTetData->GetNumTetrahedron(),
                        new TETParameterisation(fTetData));
}

void TETDetectorConstruction::ConstructSDandField()
{
    G4SDManager* pSDman = G4SDManager::GetSDMpointer();
    
    if (fAirKermaMode) {
        G4String airSDName = "AirSD";
        auto* airMFD = new G4MultiFunctionalDetector(airSDName);
        pSDman->AddNewDetector(airMFD);
        airMFD->RegisterPrimitive(new TETPSKerma("kerma"));
        SetSensitiveDetector(fAirBox_logic, airMFD);
    }
    else {
        G4String phantomSDName = "PhantomSD";
        auto* phantomMFD = new G4MultiFunctionalDetector(phantomSDName);
        pSDman->AddNewDetector(phantomMFD);
        phantomMFD->RegisterPrimitive(new TETPSEnergyDeposit("eDep", fTetData));
        SetSensitiveDetector(fTetLogic, phantomMFD);
    }
}

void TETDetectorConstruction::PrintPhantomInformation()
{
    G4cout<< G4endl;
    G4cout.precision(3);
    G4cout<<"   Phantom name                "<<fTetData->GetPhantomName() << " TET phantom"<<G4endl;
    G4cout<<"   Phantom size                "<<fPhantomSize.x()<<" * "<<fPhantomSize.y()<<" * "<<fPhantomSize.z()<<" mm3"<<G4endl;
    G4cout<<"   Phantom box position (min) "<<fPhantomBoxMin.x()<<" mm, "<<fPhantomBoxMin.y()<<" mm, "<<fPhantomBoxMin.z()<<" mm"<<G4endl;
    G4cout<<"   Phantom box position (max) "<<fPhantomBoxMax.x()<<" mm, "<<fPhantomBoxMax.y()<<" mm, "<<fPhantomBoxMax.z()<<" mm"<<G4endl;
    G4cout<<"   Number of tetrahedrons      "<<fNOfTetrahedrons<<G4endl<<G4endl;
}
