import { AISearchInfoType } from 'types.bicep'
@description('IA Search Info')
param aiSearchInfo AISearchInfoType

@description('VNet Resource Group Name')
param vnetRGName string

@description('Subnet reference - <vnetName>/<subnetName>')
param subnetRef string

@description('Private endpoint')
param peGroupId string

resource searchService 'Microsoft.Search/searchServices@2023-11-01' = {
  name: aiSearchInfo.name
  location: aiSearchInfo.location
  sku: {
    name: aiSearchInfo.skuName
  }
  identity: aiSearchInfo.skuName == 'free'
    ? null
    : {
        type: 'SystemAssigned'
      }
  properties: {
    replicaCount: aiSearchInfo.replicaCount
    partitionCount: aiSearchInfo.partitionCount
    semanticSearch: aiSearchInfo.semanticSearch
    publicNetworkAccess: aiSearchInfo.enablePublicNetworkAccess ? 'enabled' : 'disabled'
    authOptions: {
      aadOrApiKey: {
        aadAuthFailureMode: 'http403'
      }
    }
    disableLocalAuth: false
    encryptionWithCmk: {
      enforcement: 'Unspecified'
    }
  }
}

resource iaSearchLock 'Microsoft.Authorization/locks@2020-05-01' = if (aiSearchInfo.lock != 'NotSpecified') {
  name: '${aiSearchInfo.name}-lock'
  scope: searchService
  properties: {
    level: aiSearchInfo.lock
    notes: aiSearchInfo.lock == 'CanNotDelete'
      ? 'Cannot delete resource or child resources.'
      : 'Cannot modify the resource or child resources.'
  }
}

module prvtEndpoint 'prvt-endpoints.bicep' = {
  scope: resourceGroup(vnetRGName)
  name: 'pe-${aiSearchInfo.name}'
  params: {
    location: aiSearchInfo.location
    name: 'pe-${aiSearchInfo.name}'
    subnetRef: subnetRef
    groupId: peGroupId
    privateLinkServiceId: searchService.id
  }
}

var roleAssignments = aiSearchInfo.roleAssignments
@batchSize(1)

module resourceGroupRoleAssignment 'rgRoleAssignment.bicep' = [
  for (roleAssignment, index) in (roleAssignments ?? []): {
    name: 'rgRoleAssignment-${aiSearchInfo.name}-${index}'
    scope: resourceGroup()
    params: {
      principalId: roleAssignment.principalId
      // principalType: roleAssignment.?principalType
      roleDefinitionId: subscriptionResourceId(
        'Microsoft.Authorization/roleDefinitions',
        roleAssignment.roleDefinitionIdOrName
      )
    }
  }
]
// var roleAssignments = aiSearchInfo.roleAssignments
// @batchSize(1)
// resource resourceGroup_roleAssignments 'Microsoft.Authorization/roleAssignments@2022-04-01' = [
//   for (roleAssignment, index) in (roleAssignments ?? []): {
//     name: guid(resourceGroup().id, roleAssignment.principalId, roleAssignment.roleDefinitionIdOrName)
//     scope: searchService
//     properties: {
//       roleDefinitionId: contains(
//           roleAssignment.roleDefinitionIdOrName,
//           '/providers/Microsoft.Authorization/roleDefinitions/'
//         )
//         ? roleAssignment.roleDefinitionIdOrName
//         : subscriptionResourceId('Microsoft.Authorization/roleDefinitions', roleAssignment.roleDefinitionIdOrName)
//       principalId: roleAssignment.principalId
//       description: roleAssignment.?description
//       principalType: roleAssignment.?principalType
//       condition: roleAssignment.?condition
//       conditionVersion: !empty(roleAssignment.?condition) ? (roleAssignment.?conditionVersion ?? '2.0') : null // Must only be set if condition is set
//       delegatedManagedIdentityResourceId: roleAssignment.?delegatedManagedIdentityResourceId
//     }
//   }
// ]

output id string = searchService.id
