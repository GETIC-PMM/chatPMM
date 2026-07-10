param roleDefinitionId string = subscriptionResourceId('Microsoft.Authorization/roleDefinitions','5e0bd9bd-7b93-4f28-af87-19fc36ad61bd')
param ApimName string
param OpenAIName string
param apimSubscriptionID string
param openAiSubscriptionID string
param dev bool
targetScope = 'subscription'

resource rgApim 'microsoft.resources/resourcegroups@2024-07-01' existing = {
  name: 'rg-${ApimName}'
  scope: subscription(apimSubscriptionID)
}

resource apim 'Microsoft.ApiManagement/service@2024-06-01-preview' existing = {
  name: ApimName
  scope: rgApim
}

resource rgOpenai 'microsoft.resources/resourcegroups@2024-07-01' existing = {
  name: dev ? 'rg-chattcu-dev' : 'rg-${OpenAIName}'
  scope: subscription(openAiSubscriptionID)
}

resource openai 'Microsoft.CognitiveServices/accounts@2023-05-01' existing = {
  name: OpenAIName
  scope: rgOpenai
}

var roleAssignmentInfo = {
  name: ApimName
  principalId: apim.identity.principalId
  roleDefinitionId: '${openAiSubscriptionID}/providers/Microsoft.Authorization/roleDefinitions/${roleDefinitionId}'
}

module ApimRoleAssignment 'role_assignment.bicep' = {
  name: guid(openai.id, roleDefinitionId)
  scope: rgOpenai
  params: {
    roleAssignmentInfo: roleAssignmentInfo
  }
}
