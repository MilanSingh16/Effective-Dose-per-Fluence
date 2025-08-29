#include "TETSteppingAction.hh"
#include "G4Track.hh"

TETSteppingAction::TETSteppingAction()
: G4UserSteppingAction(), fKCarTolerance(1.0000000000000002e-07), fStepCounter(0),
  fCheckFlag(false)
{}

void TETSteppingAction::UserSteppingAction(const G4Step* step)
{
 G4Track* theTrack = step->GetTrack();
 G4bool CheckingLength = (step->GetStepLength() < fKCarTolerance);
 if(CheckingLength)
 {
  ++fStepCounter;
  if( fCheckFlag && fStepCounter>=5 )
  {
   theTrack->SetTrackStatus(fStopAndKill);
   fStepCounter=0;
   fCheckFlag=false;
}
 else if(fStepCounter>=5 )
  {
   theTrack->SetPosition(theTrack->GetPosition() + theTrack->GetMomentumDirection()*fKCarTolerance);
   fCheckFlag=true;
  }
 }
else {
    fStepCounter=0;
    fCheckFlag=false;
 }
}
