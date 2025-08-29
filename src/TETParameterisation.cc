#include "TETParameterisation.hh"
#include "G4LogicalVolume.hh"
#include "G4VisExecutive.hh"
#include "G4RunManager.hh"

TETParameterisation::TETParameterisation(TETModelImport* _tetData)
: G4VPVParameterisation(), fTetData(_tetData)
{
 auto colourMap =  fTetData->GetColourMap();
 for(auto colour : colourMap){	
     fVisAttMap[colour.first] = new G4VisAttributes(colour.second);
	}

 if(colourMap.size()) fIsforVis = true;
 else                 fIsforVis = false;
}

G4VSolid* TETParameterisation::ComputeSolid(const G4int copyNo, G4VPhysicalVolume* )
{
 return fTetData->GetTetrahedron(copyNo);
}

void TETParameterisation::ComputeTransformation(const G4int, G4VPhysicalVolume*) const
{}

G4Material* TETParameterisation::ComputeMaterial(const G4int copyNo,
                                                 G4VPhysicalVolume* phy,
                                                 const G4VTouchable* )
{
    G4int materialIndex = fTetData->GetMaterialIndex(copyNo);
    G4Material* material = fTetData->GetMaterial(materialIndex);
    phy->GetLogicalVolume()->SetMaterial(material);

    if(fIsforVis) {
        phy->GetLogicalVolume()->SetVisAttributes(fVisAttMap[materialIndex]);
    }
    return material;
}

