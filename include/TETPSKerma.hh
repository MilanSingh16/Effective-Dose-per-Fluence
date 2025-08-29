#ifndef TETPSKerma_h
#define TETPSKerma_h 1

#include "G4VPrimitiveScorer.hh"
#include "G4THitsMap.hh"

class G4Step;
class G4TouchableHistory;

// *********************************************************************
//  This class is a primitive scorer that scores the total kinetic
//  energy of secondary electrons and positrons produced by photons.
//  The scored value is divided by the mass of the volume to give Kerma.
// *********************************************************************

class TETPSKerma : public G4VPrimitiveScorer
{
  public:
    TETPSKerma(G4String name, G4int depth=0);
    virtual ~TETPSKerma();

  protected:
    virtual G4bool ProcessHits(G4Step*, G4TouchableHistory*);

  public:
    virtual void Initialize(G4HCofThisEvent*);
    virtual void EndOfEvent(G4HCofThisEvent*);
    virtual void clear();
    virtual void DrawAll();
    virtual void PrintAll();

  private:
    G4int HCID;
    G4THitsMap<G4double>* EvtMap;
};

#endif
