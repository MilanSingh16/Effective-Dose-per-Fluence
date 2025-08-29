#include "TETPSKerma.hh"
#include "G4SystemOfUnits.hh"
#include "G4Track.hh"
#include "G4VProcess.hh"
#include "G4ParticleDefinition.hh"
#include "G4Electron.hh"
#include "G4Positron.hh"
#include "G4Gamma.hh"

TETPSKerma::TETPSKerma(G4String name, G4int depth)
  : G4VPrimitiveScorer(name, depth), HCID(-1), EvtMap(0)
{}

TETPSKerma::~TETPSKerma()
{}

void TETPSKerma::Initialize(G4HCofThisEvent* HCE)
{
  EvtMap = new G4THitsMap<G4double>(GetMultiFunctionalDetector()->GetName(), GetName());
  if(HCID < 0) {
    HCID = GetCollectionID(0);
  }
  HCE->AddHitsCollection(HCID, EvtMap);
}

G4bool TETPSKerma::ProcessHits(G4Step* aStep, G4TouchableHistory*)
{
  // This scorer only considers energy transferred from photons
  if (aStep->GetTrack()->GetDefinition() != G4Gamma::Gamma()) return false;

  // Get the secondary tracks from the step
  const std::vector<const G4Track*>* secondaries = aStep->GetSecondaryInCurrentStep();
  if (secondaries->empty()) return false;

  G4double energyDeposit = 0.;

  // Sum the kinetic energy of all secondary electrons and positrons
  for (const auto& track : *secondaries) {
    if (track->GetDefinition() == G4Electron::Electron() || track->GetDefinition() == G4Positron::Positron()) {
      energyDeposit += track->GetKineticEnergy();
    }
  }

  // If energy was transferred, add it to the hits map
  if (energyDeposit > 0.) {
    G4int index = GetIndex(aStep);
    EvtMap->add(index, energyDeposit);
    return true;
  }

  return false;
}

void TETPSKerma::EndOfEvent(G4HCofThisEvent*)
{}

void TETPSKerma::clear()
{
  EvtMap->clear();
}

void TETPSKerma::DrawAll()
{}

void TETPSKerma::PrintAll()
{
  G4cout << " PrimitiveScorer " << GetName() << G4endl;
  G4cout << " Number of entries " << EvtMap->entries() << G4endl;
  for (const auto& [copyNb, edep] : *(EvtMap->GetMap())) {
    G4cout << "  copy no.: " << copyNb
           << "  Kerma: " << *(edep) / GetUnitValue()
           << " [" << GetUnit() << "]"
           << G4endl;
  }
}
