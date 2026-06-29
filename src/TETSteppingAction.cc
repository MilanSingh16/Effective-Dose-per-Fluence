//
// ********************************************************************
// * License and Disclaimer                                           *
// *                                                                  *
// * The  Geant4 software  is  copyright of the Copyright Holders  of *
// * the Geant4 Collaboration.  It is provided  under  the terms  and *
// * conditions of the Geant4 Software License,  included in the file *
// * LICENSE and available at  http://cern.ch/geant4/license .  These *
// * include a list of copyright holders.                             *
// *                                                                  *
// * Neither the authors of this software system, nor their employing *
// * institutes,nor the agencies providing financial support for this *
// * work  make  any representation or  warranty, express or implied, *
// * regarding  this  software system or assume any liability for its *
// * use.  Please see the license in the file  LICENSE  and URL above *
// * for the full disclaimer and the limitation of liability.         *
// *                                                                  *
// * This  code  implementation is the result of  the  scientific and *
// * technical work of the GEANT4 collaboration.                      *
// * By using,  copying,  modifying or  distributing the software (or *
// * any work based  on the software)  you  agree  to acknowledge its *
// * use  in  resulting  scientific  publications,  and indicate your *
// * acceptance of all terms of the Geant4 Software license.          *
// ********************************************************************
//
// Author: Haegin Han
// Contributor: Min Cheol Han, Bangho Shin, Chansoo Choi, Yeon Soo Yeom,
//              Jonghwi Jeong, Chan Hyeong Kim
// Reference: ICRP Publication 145. Ann. ICRP 49(3), 2020.
// Geant4 Contributors: J. Allison and S. Guatelli
//
// --------------------------------------------------------------------
// Modified by Milan Singh, 2026.
// Custom modifications are provided under the MIT License.
// --------------------------------------------------------------------
//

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
