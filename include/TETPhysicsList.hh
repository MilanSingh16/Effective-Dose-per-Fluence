#ifndef TETPhysicsList_h
#define TETPhysicsList_h 1

#include "G4VModularPhysicsList.hh"
#include "globals.hh"

class TETPhysicsList : public G4VModularPhysicsList {
public:
  TETPhysicsList();
  virtual ~TETPhysicsList();
  virtual void SetCuts();
};

#endif
