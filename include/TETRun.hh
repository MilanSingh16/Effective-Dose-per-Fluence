#ifndef TETRun_h
#define TETRun_h 1

#include "G4Run.hh"
#include "G4Event.hh"
#include "G4THitsMap.hh"
#include "G4SDManager.hh"

typedef std::map<G4int, std::pair<G4double, G4double>> EDEPMAP;

class TETRun : public G4Run 
{
public:
 explicit TETRun();
 virtual ~TETRun();

 virtual void RecordEvent(const G4Event*);
 virtual void Merge(const G4Run*);

 EDEPMAP* GetEdepMap() {return &fEdepMap;};

private:
 EDEPMAP fEdepMap;
 G4int fCollID_phantom;
 G4int fCollID_air;
};
#endif
