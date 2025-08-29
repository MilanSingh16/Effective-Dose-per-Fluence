#ifndef TETParameterisation_h
#define TETParameterisation_h 1

#include "TETModelImport.hh"
#include "globals.hh"
#include "G4VPVParameterisation.hh"
#include "G4VSolid.hh"
#include "G4Material.hh"
#include "G4VisAttributes.hh"
#include <map>

class G4VPhysicalVolume;

class TETParameterisation : public G4VPVParameterisation
{
  public:
    explicit TETParameterisation(TETModelImport* tetData);
    virtual ~TETParameterisation() = default;
    
    virtual G4VSolid* ComputeSolid(const G4int copyNo, G4VPhysicalVolume* ) override;
    virtual void ComputeTransformation(const G4int,G4VPhysicalVolume*) const override;
    virtual G4Material* ComputeMaterial(const G4int copyNo, G4VPhysicalVolume* phy, const G4VTouchable*) override;

  private:
    TETModelImport* fTetData;
    std::map<G4int, G4VisAttributes*>  fVisAttMap;
    G4bool                             fIsforVis;
};

#endif
