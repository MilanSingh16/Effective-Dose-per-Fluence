#include "TETDetectorConstruction.hh"
#include "G4VisAttributes.hh"
#include "G4UnitsTable.hh" 

// Constructor
TETDetectorConstruction::TETDetectorConstruction(TETModelImport* _tetData, G4bool airKermaMode)
:G4VUserDetectorConstruction(), fWorldPhysical(nullptr), fContainer_logic(nullptr), fTetData(_tetData), fTetLogic(nullptr), 
 fAirBox_logic(nullptr), fAirKermaMode(airKermaMode), fScoringVolumeMass(0.)
{
    if (!fAirKermaMode && fTetData) {
        [cite_start]fPhantomSize      = fTetData -> GetPhantomSize(); [cite: 392, 393, 394, 395, 396, 397, 398]
        [cite_start]fPhantomBoxMin    = fTetData -> GetPhantomBoxMin(); [cite: 393]
        [cite_start]fPhantomBoxMax    = fTetData -> GetPhantomBoxMax(); [cite: 393]
        [cite_start]fNOfTetrahedrons = fTetData -> GetNumTetrahedron(); [cite: 394]
    }
}

// Destructor
TETDetectorConstruction::~TETDetectorConstruction()
{
  [cite_start]if (fTetData) delete fTetData; [cite: 395]
}

// Main construction method called by the Run Manager
G4VPhysicalVolume* TETDetectorConstruction::Construct()
{
    if (fAirKermaMode) {
        [cite_start]return ConstructForAirKerma(); [cite: 396]
    }
    else {
        SetupWorldGeometry();
        ConstructPhantom();
        PrintPhantomInformation();
        [cite_start]return fWorldPhysical; [cite: 397]
    }
}

// ========================================================================
// MODIFIED METHOD: Constructs the corrected geometry for air kerma
// ========================================================================
G4VPhysicalVolume* TETDetectorConstruction::ConstructForAirKerma()
{
    [cite_start]G4cout << G4endl << "======================================================" << G4endl; [cite: 398]
    [cite_start]G4cout << "=== DetectorConstruction: Building in Air Kerma Mode ===" << G4endl; [cite: 398]
    [cite_start]G4cout << "======================================================" << G4endl; [cite: 398]

    // === MODIFICATION START ===
    // Material Definition (ICRU Dry Air) - defined early for use in world
    [cite_start]G4NistManager* nist = G4NistManager::Instance(); [cite: 402]
    [cite_start]G4Element* elN = nist->FindOrBuildElement("N"); [cite: 402]
    [cite_start]G4Element* elO = nist->FindOrBuildElement("O"); [cite: 403]
    [cite_start]G4Element* elAr = nist->FindOrBuildElement("Ar"); [cite: 403]
    [cite_start]G4Element* elC = nist->FindOrBuildElement("C"); [cite: 403]
    [cite_start]G4double density = 1.205e-3 * g/cm3; [cite: 403]
    [cite_start]G4Material* dryAir = new G4Material("ICRP116_DryAir", density, 4); [cite: 404]
    [cite_start]dryAir->AddElement(elN, 0.755268); [cite: 404]
    [cite_start]dryAir->AddElement(elO, 0.231781); [cite: 404]
    [cite_start]dryAir->AddElement(elAr, 0.012827); [cite: 404]
    [cite_start]dryAir->AddElement(elC, 0.000124); [cite: 404]

    // World Volume (Now a box of Air to simulate scatter)
    G4double worldXYZ = 30. * cm; // A 30cm box of air
    G4VSolid* worldSolid = new G4Box("worldSolid", worldXYZ / 2, worldXYZ / 2, worldXYZ / 2);
    G4LogicalVolume* worldLogical = new G4LogicalVolume(worldSolid, dryAir, "worldLogical"); // World is now Air
    fWorldPhysical = new G4PVPlacement(nullptr, G4ThreeVector(), worldLogical, "worldPhysical", nullptr, false, 0, false);
    worldLogical->SetVisAttributes(G4VisAttributes::Invisible); // Make the world invisible

    // Scoring Box (1cm side) placed at the origin within the air world
    [cite_start]G4double halfXYZ = 0.5 * cm; [cite: 405]
    [cite_start]G4Box* scoringAirBoxSolid = new G4Box("scoringAirBoxSolid", halfXYZ, halfXYZ, halfXYZ); [cite: 406]
    // The logical volume for the scorer still needs to be defined, but it uses the same 'dryAir' material.
    [cite_start]fAirBox_logic = new G4LogicalVolume(scoringAirBoxSolid, dryAir, "airBoxLogical_SD"); [cite: 407]
    
    // Place the scoring box inside the air-filled world
    [cite_start]new G4PVPlacement(nullptr, G4ThreeVector(), fAirBox_logic, "airBoxPhysical_SD", worldLogical, false, 0, true); [cite: 408]
    [cite_start]fAirBox_logic->SetVisAttributes(new G4VisAttributes(G4Colour::Cyan())); [cite: 408]

    [cite_start]fScoringVolumeMass = scoringAirBoxSolid->GetCubicVolume() * dryAir->GetDensity(); [cite: 409]
    // === MODIFICATION END ===

    G4cout << " >> Scoring volume mass for Kerma calculation: " 
           [cite_start]<< G4BestUnit(fScoringVolumeMass, "Mass") << G4endl; [cite: 409]

    [cite_start]return fWorldPhysical; [cite: 410]
}

// Sets up the world and container for the phantom simulation
void TETDetectorConstruction::SetupWorldGeometry()
{
    [cite_start]G4double worldXYZ = 10. * m; [cite: 410]
    [cite_start]G4Material* vacuum = G4NistManager::Instance()->FindOrBuildMaterial("G4_Galactic"); [cite: 411]

    [cite_start]G4VSolid* worldSolid = new G4Box("worldSolid", worldXYZ/2, worldXYZ/2, worldXYZ/2); [cite: 411]
    [cite_start]auto* worldLogical = new G4LogicalVolume(worldSolid,vacuum,"worldLogical"); [cite: 411]
    [cite_start]fWorldPhysical = new G4PVPlacement(nullptr,G4ThreeVector(), worldLogical,"worldPhysical", nullptr, false,0,false); [cite: 412]

    auto* containerSolid = new G4Box("phantomBox", fPhantomSize.x()/2 + 10.*cm,
                                         fPhantomSize.y()/2 + 10.*cm,
                                        [cite_start]fPhantomSize.z()/2 + 10.*cm); [cite: 412]
    [cite_start]fContainer_logic = new G4LogicalVolume(containerSolid, vacuum, "phantomLogical"); [cite: 413]
    [cite_start]new G4PVPlacement(nullptr, G4ThreeVector(), fContainer_logic, "PhantomPhysical", worldLogical, false, 0); [cite: 413]

    [cite_start]fContainer_logic->SetOptimisation(TRUE); [cite: 413]
    [cite_start]fContainer_logic->SetSmartless( 0.5 ); [cite: 413]
}

void TETDetectorConstruction::ConstructPhantom()
{
    G4VSolid* tetraSolid = new G4Tet("TetSolid", G4ThreeVector(),
                                   G4ThreeVector(1.*cm,0,0),
                                   G4ThreeVector(0,1.*cm,0),
                                   [cite_start]G4ThreeVector(0,0,1.*cm)); [cite: 415]

     [cite_start]G4Material* vacuum = G4NistManager::Instance()->FindOrBuildMaterial("G4_Galactic"); [cite: 415]
     [cite_start]fTetLogic = new G4LogicalVolume(tetraSolid, vacuum, "TetLogic"); [cite: 416]

     new G4PVParameterised("wholePhantom",fTetLogic,fContainer_logic,
                         kUndefined, fTetData->GetNumTetrahedron(),
                        [cite_start]new TETParameterisation(fTetData)); [cite: 416]
}

void TETDetectorConstruction::ConstructSDandField()
{
    [cite_start]G4SDManager* pSDman = G4SDManager::GetSDMpointer(); [cite: 417]
    
    if (fAirKermaMode) {
        G4String airSDName = "AirSD";
        [cite_start]auto* airMFD = new G4MultiFunctionalDetector(airSDName); [cite: 418]
        [cite_start]pSDman->AddNewDetector(airMFD); [cite: 418]
        [cite_start]airMFD->RegisterPrimitive(new TETPSKerma("kerma")); [cite: 418]
        [cite_start]SetSensitiveDetector(fAirBox_logic, airMFD); [cite: 418]
    }
    else {
        G4String phantomSDName = "PhantomSD";
        [cite_start]auto* phantomMFD = new G4MultiFunctionalDetector(phantomSDName); [cite: 420]
        [cite_start]pSDman->AddNewDetector(phantomMFD); [cite: 420]
        [cite_start]phantomMFD->RegisterPrimitive(new TETPSEnergyDeposit("eDep", fTetData)); [cite: 420]
        [cite_start]SetSensitiveDetector(fTetLogic, phantomMFD); [cite: 420]
    }
}

void TETDetectorConstruction::PrintPhantomInformation()
{
    [cite_start]G4cout<< G4endl; [cite: 420]
    [cite_start]G4cout.precision(3); [cite: 420]
    [cite_start]G4cout<<"   Phantom name                "<<fTetData->GetPhantomName() << " TET phantom"<<G4endl; [cite: 421]
    [cite_start]G4cout<<"   Phantom size                "<<fPhantomSize.x()<<" * "<<fPhantomSize.y()<<" * "<<fPhantomSize.z()<<" mm3"<<G4endl; [cite: 422]
    [cite_start]G4cout<<"   Phantom box position (min) "<<fPhantomBoxMin.x()<<" mm, "<<fPhantomBoxMin.y()<<" mm, "<<fPhantomBoxMin.z()<<" mm"<<G4endl; [cite: 423]
    [cite_start]G4cout<<"   Phantom box position (max) "<<fPhantomBoxMax.x()<<" mm, "<<fPhantomBoxMax.y()<<" mm, "<<fPhantomBoxMax.z()<<" mm"<<G4endl; [cite: 424]
    [cite_start]G4cout<<"   Number of tetrahedrons      "<<fNOfTetrahedrons<<G4endl<<G4endl; [cite: 425]
}
