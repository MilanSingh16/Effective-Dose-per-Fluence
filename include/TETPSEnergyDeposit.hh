#ifndef TETPSEnergyDeposit_h
#define TETPSEnergyDeposit_h 1

#include "G4PSEnergyDeposit.hh"
#include "TETModelImport.hh"

class TETPSEnergyDeposit : public G4PSEnergyDeposit
{
 public:
 explicit TETPSEnergyDeposit(G4String name,TETModelImport* _tetData);
 virtual ~TETPSEnergyDeposit() = default;

 protected:
 virtual G4int GetIndex(G4Step*);

 private:
 TETModelImport* fTetData;
};

#endif
