#include "TETPSEnergyDeposit.hh"
#include "G4Step.hh"
#include "G4VTouchable.hh"

TETPSEnergyDeposit::TETPSEnergyDeposit(G4String name, TETModelImport* _tetData)
  : G4PSEnergyDeposit(name), fTetData(_tetData)
{}

G4int TETPSEnergyDeposit::GetIndex(G4Step* aStep)
{
  const auto& touchable = aStep->GetPreStepPoint()->GetTouchable();
  G4int copyNo = touchable->GetCopyNumber();
  return fTetData->GetMaterialIndex(copyNo);
}
