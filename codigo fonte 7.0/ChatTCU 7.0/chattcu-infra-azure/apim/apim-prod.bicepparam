using 'apim.bicep'
param dev = false
param location = 'East US'
param contactemail = 'selmison.miranda@tcu.gov.br'
param apimRGName = 'rg-apim-tcu-ai'
var OpenAPI = 'https://github.com/Azure/azure-rest-api-specs/blob/main/specification/cognitiveservices/data-plane/AzureOpenAI/inference/stable/2024-10-21/inference.json'
param azureOpenAIName = 'openai-tcu-prod-eastus-002'
var policyFragments = [
  {
    name: 'backend-logic'
    content: loadTextContent('apim-prod/backend-logic.xml')
  }
  {
    name: 'backend'
    content: loadTextContent('apim-prod/backend.xml')
  }
  {
    name: 'quota-claude'
    content: loadTextContent('apim-prod/quota-claude.xml')
  }
  {
    name: 'quotas-usuarios'
    content: loadTextContent('apim-prod/quotas-usuarios.xml')
  }
  {
    name: 'quota-update-completions-claude'
    content: loadTextContent('apim-prod/quota-update-completions-claude.xml')
  }
  {
    name: 'quota-update-completions-usuarios'
    content: loadTextContent('apim-prod/quota-update-completions-usuarios.xml')
  }
  {
    name: 'quota-update-embeddings-claude'
    content: loadTextContent('apim-prod/quota-update-embeddings-claude.xml')
  }
  {
    name: 'quota-update-embeddings-usuarios'
    content: loadTextContent('apim-prod/quota-update-embeddings-usuarios.xml')
  }
]

param apimInfo = {
  name: 'apim-tcu-ai'
  location: location
  sku: 'Standard v2'
  policyFragments: policyFragments
  capacity: 1
  openAIServiceName: 'openai-tcu-eastus-002'
  openAPIDefinition: OpenAPI
  Backends: ['openai-tcu-eastus-002', 'openai-tcu-eastus-003', 'openai-tcu-eastus-004', 'openai-tcu-eastus-005']
  properties:{
    publisherEmail: 'campelom@tcu.gov.br'
    publisherName: 'TCU'
  }
}
