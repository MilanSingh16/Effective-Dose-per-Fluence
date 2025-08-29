#ifndef TETPrimaryGeneratorAction_h
#define TETPrimaryGeneratorAction_h 1

#include "G4VUserPrimaryGeneratorAction.hh"
#include "globals.hh"
#include "G4Event.hh"
#include "G4GeneralParticleSource.hh"
#include "G4SystemOfUnits.hh"

class TETPrimaryGeneratorAction : public G4VUserPrimaryGeneratorAction
{
public:
    explicit TETPrimaryGeneratorAction();
    virtual ~TETPrimaryGeneratorAction();

public:
    virtual void GeneratePrimaries(G4Event* anEvent) override;

private:
    G4GeneralParticleSource* fGeneralParticleSource;
};
#endif
