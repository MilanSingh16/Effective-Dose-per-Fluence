#include "ICRP145StandaloneVisAction.hh"
#include "TETDetectorConstruction.hh"
#include "TETModelImport.hh"
#include "G4VVisManager.hh"

ICRP145StandaloneVisAction::ICRP145StandaloneVisAction(G4bool sex, G4UIExecutive* ui)
{
  auto pTETModelImport = new TETModelImport(sex, ui);
  fTETDetectorConstruction = new TETDetectorConstruction(pTETModelImport);
}

void ICRP145StandaloneVisAction::Draw() {
  static G4VPhysicalVolume* theWorld = fTETDetectorConstruction->Construct();
  G4VVisManager* pVisManager = G4VVisManager::GetConcreteInstance();
  if (pVisManager) {
    pVisManager->DrawGeometry(theWorld);
  }
}
