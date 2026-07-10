import {roleAssignmentInfoType} from 'types.bicep'
param roleAssignmentInfo roleAssignmentInfoType


resource roleAssignment 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: roleAssignmentInfo.name
  properties: {
    roleDefinitionId: roleAssignmentInfo.roleDefinitionId
    principalId: roleAssignmentInfo.principalId
    principalType: 'ServicePrincipal'
  }
}
