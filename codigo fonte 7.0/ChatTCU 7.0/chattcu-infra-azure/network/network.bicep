param tags object = {
  Resource     : 'Apim e Azure Open AI'
  Projeto      : 'NIA - APIM'
  source       : 'bicep'
  contactemail : contactemail
}
param contactemail string
param baseName string
param location string
var abbrs = loadJsonContent('../abbreviations.json')
targetScope = 'subscription'
param vnetInfo object
var vnetRGName = vnetInfo.rg
var vnetName = vnetInfo.name
var subnetName = vnetInfo.defaultSubnet.name
var subnetRef = '${vnetName}/${subnetName}'
var defaultRouteTableName = '${abbrs.networkRouteTables}default-${baseName}'
var peGroupIds = {
  acr: 'registry'
  aiSearch: 'searchService'
  cognitiveServices: 'account'
  cosmosMongoDB: 'MongoDB'
  keyVault: 'vault'
  stgAccount: 'blob'
}

module network '../modules/network.bicep' = {
  scope: resourceGroup(vnetRGName)
  name: vnetInfo.name
  params: {
    location: location
    vnetName: vnetName
    defaultRouteTableName: defaultRouteTableName
    subnetInfo: vnetInfo.defaultSubnet
  }
}
