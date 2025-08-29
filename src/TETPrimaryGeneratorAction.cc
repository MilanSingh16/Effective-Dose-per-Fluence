#include "TETPrimaryGeneratorAction.hh"

TETPrimaryGeneratorAction::TETPrimaryGeneratorAction()
:G4VUserPrimaryGeneratorAction(), fGeneralParticleSource(nullptr)
{
 fGeneralParticleSource = new G4GeneralParticleSource();
}

TETPrimaryGeneratorAction::~TETPrimaryGeneratorAction()
{
 delete fGeneralParticleSource;
}

void TETPrimaryGeneratorAction::GeneratePrimaries(G4Event* anEvent)
{
 fGeneralParticleSource->GeneratePrimaryVertex(anEvent);
}

