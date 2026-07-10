param tags object
param name string
param properties object
param location string

resource Container 'Microsoft.App/containerApps@2024-10-02-preview' = {
  kind: 'containerapps'
  location: location
  name: name
  properties: properties
  tags: tags
  identity: {
    type: 'SystemAssigned'
  }
}

output ManagedIdentity string = Container.identity.principalId
