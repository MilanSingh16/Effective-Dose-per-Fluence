#ifndef ICRP145STANDALONEVISACTION_HH
#define ICRP145STANDALONEVISACTION_HH

#include "G4VUserVisAction.hh"
#include "globals.hh"

class G4UIExecutive;
class TETDetectorConstruction;

class ICRP145StandaloneVisAction: public G4VUserVisAction {
public:
  ICRP145StandaloneVisAction(G4bool sex, G4UIExecutive* ui);
private:
  void Draw() override;
  TETDetectorConstruction* fTETDetectorConstruction = nullptr;
};

#endif
