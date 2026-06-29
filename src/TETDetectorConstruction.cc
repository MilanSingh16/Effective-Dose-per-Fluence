#include "TETDetectorConstruction.hh"
#include "G4VisAttributes.hh"
#include "G4UnitsTable.hh" 

// Constructor
TETDetectorConstruction::TETDetectorConstruction(TETModelImport* _tetData)
:G4VUserDetectorConstruction(), fWorldPhysical(nullptr), fContainer_logic(nullptr), fTetData(_tetData), fTetLogic(nullptr)
{
    if (fTetData) {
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
    SetupWorldGeometry();
    ConstructPhantom();
    PrintPhantomInformation();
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
    
    G4String phantomSDName = "PhantomSD";
    auto* phantomMFD = new G4MultiFunctionalDetector(phantomSDName);
    pSDman->AddNewDetector(phantomMFD);
    phantomMFD->RegisterPrimitive(new TETPSEnergyDeposit("eDep", fTetData));
    SetSensitiveDetector(fTetLogic, phantomMFD);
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
