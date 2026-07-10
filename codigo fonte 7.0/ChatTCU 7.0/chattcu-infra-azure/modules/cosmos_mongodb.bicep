import { CosmosMongoDBInfoType } from 'types.bicep'
@description('Cosmos MongoDB Info')
param cosmosMongoDBInfo CosmosMongoDBInfoType

@description('VNet Resource Group Name')
param vnetRGName string
@description('Subnet reference - <vnetName>/<subnetName>')
param subnetRef string

@description('Private endpoint')
param peGroupId string

resource cosmosMongoDB 'Microsoft.DocumentDB/databaseAccounts@2024-05-15' = {
  location: cosmosMongoDBInfo.location
  name: cosmosMongoDBInfo.name
  kind: 'MongoDB'
  properties: cosmosMongoDBInfo.properties
  identity: {
    type: 'SystemAssigned'
  }
}

module prvtEndpoint 'prvt-endpoints.bicep' = {
  scope: resourceGroup(vnetRGName)
  name: 'pe-${cosmosMongoDBInfo.name}'
  params: {
    location: cosmosMongoDBInfo.location
    name: 'pe-${cosmosMongoDBInfo.name}'
    subnetRef: subnetRef
    groupId: peGroupId
    privateLinkServiceId: cosmosMongoDB.id
  }
}

import { roleAssignmentType } from 'types.bicep'
@description('Optional. Array of role assignments to create.')
param roleAssignments roleAssignmentType

resource resourceGroup_roleAssignments 'Microsoft.Authorization/roleAssignments@2022-04-01' = [
  for (roleAssignment, index) in (roleAssignments ?? []): {
    name: guid(resourceGroup().id, roleAssignment.principalId, roleAssignment.roleDefinitionIdOrName)
    scope: cosmosMongoDB
    properties: {
      roleDefinitionId: contains(
          roleAssignment.roleDefinitionIdOrName,
          '/providers/Microsoft.Authorization/roleDefinitions/'
        )
        ? roleAssignment.roleDefinitionIdOrName
        : subscriptionResourceId('Microsoft.Authorization/roleDefinitions', roleAssignment.roleDefinitionIdOrName)
      principalId: roleAssignment.principalId
      description: roleAssignment.?description
      principalType: roleAssignment.?principalType
      condition: roleAssignment.?condition
      conditionVersion: !empty(roleAssignment.?condition) ? (roleAssignment.?conditionVersion ?? '2.0') : null // Must only be set if condtion is set
      delegatedManagedIdentityResourceId: roleAssignment.?delegatedManagedIdentityResourceId
    }
  }
]

resource cosmosMongoDBLock 'Microsoft.Authorization/locks@2020-05-01' = if (cosmosMongoDBInfo.lock != 'NotSpecified') {
  name: '${cosmosMongoDBInfo.name}-lock'
  scope: cosmosMongoDB
  properties: {
    level: cosmosMongoDBInfo.lock
    notes: cosmosMongoDBInfo.lock == 'CanNotDelete'
      ? 'Cannot delete resource or child resources.'
      : 'Cannot modify the resource or child resources.'
  }
}

output id string = cosmosMongoDB.id
