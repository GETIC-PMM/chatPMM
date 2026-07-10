import { ApimOpenAISubsInfoType } from 'types.bicep'
@description('Apim OpenAI Subscription Info')
param apimOpenAISubsInfo ApimOpenAISubsInfoType

resource apimService 'Microsoft.ApiManagement/service@2024-05-01' existing = {
  name: apimOpenAISubsInfo.apimServiceName
}

var productID = resourceId(
  'Microsoft.ApiManagement/service/products',
  apimOpenAISubsInfo.apimServiceName,
  apimOpenAISubsInfo.productName
)
resource apimOpenAISubs 'Microsoft.ApiManagement/service/subscriptions@2024-06-01-preview' = {
  name: apimOpenAISubsInfo.name
  parent: apimService
  properties: {
    displayName: apimOpenAISubsInfo.displayName
    scope: productID
    state: 'active'
  }
}

output displayName string = apimOpenAISubs.properties.displayName
output id string = apimOpenAISubs.id
