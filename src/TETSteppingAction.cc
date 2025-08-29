#include "TETSteppingAction.hh"
#include "G4Track.hh"

TETSteppingAction::TETSteppingAction()
: G4UserSteppingAction(), fKCarTolerance(1.0000000000000002e-07), fStepCounter(0),
  fCheckFlag(false)
{}

void TETSteppingAction::UserSteppingAction(const G4Step* step)
{
    // ========================================================================
    // MODIFICATION: The entire stepping action is temporarily commented out
    // for diagnostic purposes. This code can be un-commented later if needed.
    // ========================================================================
    /*
     G4Track* theTrack = step->GetTrack();
     [cite_start]G4bool CheckingLength = (step->GetStepLength() < fKCarTolerance); [cite: 534]
     if(CheckingLength)
     {
      ++fStepCounter;
      if( fCheckFlag && fStepCounter>=5 )
      {
       [cite_start]theTrack->SetTrackStatus(fStopAndKill); [cite: 535]
       [cite_start]fStepCounter=0; [cite: 535]
       [cite_start]fCheckFlag=false; [cite: 535]
    }
     else if(fStepCounter>=5 )
      {
       theTrack->SetPosition(theTrack->GetPosition() + theTrack->GetMomentumDirection()*fKCarTolerance);
       [cite_start]fCheckFlag=true; [cite: 536]
      }
     }
    else {
        fStepCounter=0;
        fCheckFlag=false;
     }
    */
}
