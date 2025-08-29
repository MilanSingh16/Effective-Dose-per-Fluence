#include "TETModelImport.hh"

TETModelImport::TETModelImport(G4bool isAF, G4UIExecutive* ui)
{
  char* pPATH = std::getenv("PHANTOM_PATH");
  if( pPATH == nullptr )
  {
    G4Exception("TETModelImport::TETModelImport","",JustWarning,
                G4String("PHANTOM_PATH environment variable was not set. Using ./ICRP145data.").c_str());
    fPhantomDataPath = "./ICRP145data";
  }
  else
  {
    fPhantomDataPath = pPATH;
  }

  if(!isAF) fPhantomName = "MRCP_AM";
  else      fPhantomName = "MRCP_AF";

  G4cout << "================================================================================"<<G4endl;
  G4cout << "\t" << fPhantomName << " was implemented in this CODE!!   "<< G4endl;
  G4cout << "================================================================================"<<G4endl;

  G4String eleFile      =  fPhantomName + ".ele";
  G4String nodeFile     =  fPhantomName + ".node";
  G4String materialFile =  fPhantomName + ".material";

  DataRead(eleFile, nodeFile);
  MaterialRead(materialFile);
  if(ui) ColourRead();
  PrintMaterialInfomation();
}

void TETModelImport::DataRead(G4String eleFile, G4String nodeFile)
{
  G4String tempStr;
  G4int tempInt;

  std::ifstream ifpNode;

  ifpNode.open((fPhantomDataPath + "/" + nodeFile).c_str());
  if(!ifpNode.is_open())
  {
    G4Exception("TETModelImport::DataRead","",FatalErrorInArgument,
                G4String("      There is no " + nodeFile ).c_str());
  }
  G4cout << "  Opening TETGEN node (vertex points: x y z) file '"
         << nodeFile << "'" <<G4endl;

  G4int numVertex;
  G4double xPos, yPos, zPos;
  G4double xMin(DBL_MAX), yMin(DBL_MAX), zMin(DBL_MAX);
  G4double xMax(DBL_MIN), yMax(DBL_MIN), zMax(DBL_MIN);

  ifpNode >> numVertex >> tempInt >> tempInt >> tempInt;

  for(G4int i=0; i<numVertex; ++i)
  {
    ifpNode >> tempInt >> xPos >> yPos >> zPos;
 
    xPos*=cm;
    yPos*=cm;
    zPos*=cm;

    fVertexVector.push_back(G4ThreeVector(xPos, yPos, zPos));

    if (xPos < xMin) xMin = xPos;
    if (xPos > xMax) xMax = xPos;
    if (yPos < yMin) yMin = yPos;
    if (yPos > yMax) yMax = yPos;
    if (zPos < zMin) zMin = zPos;
    if (zPos > zMax) zMax = zPos;
  }

  fBoundingBox_Min = G4ThreeVector(xMin,yMin,zMin);
  fBoundingBox_Max = G4ThreeVector(xMax,yMax,zMax);
  fPhantomSize = G4ThreeVector(xMax-xMin,yMax-yMin,zMax-zMin);

  ifpNode.close();

  std::ifstream ifpEle;

  ifpEle.open((fPhantomDataPath + "/" + eleFile).c_str());
  if(!ifpEle.is_open())
  {
    G4Exception("TETModelImport::DataRead","",FatalErrorInArgument,
                G4String("      There is no " + eleFile ).c_str());
  }
  G4cout << "  Opening TETGEN elements (tetrahedron with node No.) file '"
         << eleFile << "'" <<G4endl;

  G4int numEle;
  ifpEle >> numEle  >> tempInt >> tempInt;

  for(G4int i=0; i<numEle; ++i)
  {
    ifpEle >> tempInt;
    auto* ele = new G4int[4];
    for(G4int j=0;j<4;j++)
    {
      ifpEle >> tempInt;
      ele[j]=tempInt;
    }
    fEleVector.push_back(ele);
    ifpEle >> tempInt;
    fMaterialVector.push_back(tempInt);

    fTetVector.push_back(new G4Tet("Tet_Solid",
                                   fVertexVector[ele[0]],
                                   fVertexVector[ele[1]],
                                   fVertexVector[ele[2]],
                                   fVertexVector[ele[3]]));

    auto FindIter = fVolumeMap.find(fMaterialVector[i]);
 
    if(FindIter!=fVolumeMap.end())
    {
      FindIter->second += fTetVector[i]->GetCubicVolume();
      fNumTetMap[fMaterialVector[i]]++;
    }
    else
    {
      fVolumeMap[fMaterialVector[i]] = fTetVector[i]->GetCubicVolume();
      fNumTetMap[fMaterialVector[i]] = 1;
    }
  }
  ifpEle.close();
}

void TETModelImport::MaterialRead(G4String materialFile)
{
  std::ifstream ifpMat;

  ifpMat.open((fPhantomDataPath + "/" + materialFile).c_str());
  if(!ifpMat.is_open())
  {
    G4Exception("TETModelImport::DataRead","",FatalErrorInArgument,
    G4String("      There is no " + materialFile ).c_str());
  }

  G4cout << "  Opening material file '" << materialFile << "'" <<G4endl;

  char read_data[50];
  char* token;
  G4double zaid;
  G4double fraction;
  G4String MaterialName;
  G4double density;
  G4int i=0;

  while(!ifpMat.eof())
  {
    ifpMat >> read_data;
    ifpMat >> MaterialName;
    ifpMat >> read_data;
    density = std::atof(read_data);
    ifpMat >> read_data;
    ifpMat >> read_data;
    token = std::strtok(read_data,"m");
    G4int matID = std::atoi(token);
    fMaterialIndex.push_back(matID);
    fOrganNameMap[matID]= MaterialName;
    fDensityMap[matID] = density*g/cm3;

    for(i=0 ;  ; ++i)
    {
      ifpMat >> read_data;
      if(std::strcmp(read_data, "C")==0 || ifpMat.eof()) break;

      zaid = (G4int)(std::atoi(read_data)/1000);
      ifpMat >> read_data;
      fraction = -1.0 * std::atof(read_data);
      fMaterialIndexMap[matID].push_back(std::make_pair(G4int(zaid), fraction));
    }
  }
  ifpMat.close();

  G4NistManager* nistManager = G4NistManager::Instance();

  for(i=0;i<(G4int)fMaterialIndex.size();++i)
  {
    G4int idx = fMaterialIndex[i];
    auto* mat = new G4Material(fOrganNameMap[idx], fDensityMap[idx],
                               G4int(fMaterialIndexMap[idx].size()),
                               kStateSolid, NTP_Temperature, STP_Pressure);
    for(G4int j=0;j<G4int(fMaterialIndexMap[idx].size());++j)
    {
      mat->AddElement(nistManager->FindOrBuildElement(fMaterialIndexMap[idx][j].first),
                                                      fMaterialIndexMap[idx][j].second);
    }
    fMaterialMap[idx]=mat;
    fMassMap[idx]=fDensityMap[idx]*fVolumeMap[idx];
  }
}

void TETModelImport::ColourRead()
{
  std::ifstream ifpColour;

  ifpColour.open((fPhantomDataPath + "/" + "colour.dat").c_str());
  if(!ifpColour.is_open())
  {
    G4Exception("TETModelImport::DataRead","",FatalErrorInArgument,
                G4String("Colour data file was not found ").c_str());
  }

  G4cout << "  Opening colour data file 'colour.dat'" <<G4endl;

  G4int organID;
  G4double red, green, blue, alpha;
  while( ifpColour >> organID >> red >> green >> blue >> alpha )
  {
    fColourMap[organID] = G4Colour(red, green, blue, alpha);
  }

  ifpColour.close();
}

void TETModelImport::PrintMaterialInfomation()
{
  G4cout << G4endl
         << std::setw(9)  << "Organ ID"
         << std::setw(11) << "# of Tet"
         << std::setw(11) << "vol [cm3]"
         << std::setw(11) << "d [g/cm3]"
         << std::setw(11) << "mass [g]"
         << "\t" << "organ/tissue"<< G4endl ;

  G4cout << "--------------------------------------------------------------------------------"<<G4endl;

  std::map<G4int, G4Material*>::const_iterator matIter;
  G4cout<<std::setiosflags(std::ios::fixed);
  G4cout.precision(3);
  for(matIter=fMaterialMap.cbegin(); matIter!=fMaterialMap.cend(); ++matIter)
  {
    G4int idx = matIter->first;
    G4cout << std::setw(9)  << idx
           << std::setw(11) << fNumTetMap[idx]
           << std::setw(11) << fVolumeMap[idx]/cm3
           << std::setw(11) << fMaterialMap[idx] ->GetDensity()/(g/cm3)
           << std::setw(11) << fMassMap[idx]/g
           << "\t"<<fMaterialMap[idx]->GetName() << G4endl;
  }
}
