@export()
type ACRInfoType = {
  name: string
  location: string
  lock: LockType
  networkRuleAction: string
}

@export()
type ACRTasksType = {
  name: string
  location: string
}

@export()
type CosmosMongoDBInfoType = {
  name: string
  location: string
  roleAssignments: roleAssignmentType
  lock: LockType
  properties: object
}

type DeploymentType = {
  name: string
  sku: {
    name: string
    capacity: int
  }
  properties: {
    model: {
      format: string
      name: string
      version: string
    }
    versionUpgradeOption: string
  }
}

@export()
type FunctionAppInfoType = {
  name: string
  location: string
  linuxFxVersion: string
  workloadProfileName: string?
  functionAppScaleLimit: int
  minimumElasticInstanceCount: int
  funcStorageAccountName: string
  appStorageAccountName: string
  acrName: string
  lock: LockType
  memory: string
}

@export()
type ContainerAppsEnvInfoType = {
  name: string
  location: string
  mtls: bool
  workloadProfiles: WorkloadProfile[]?
  @description('Resource ID of a subnet for infrastructure components')
  lock: LockType
}

type WorkloadProfile = {
  name: string
  workloadProfileType: string
  minimumCount: int?
  maximumCount: int?
}

@export()
type KeyVaultInfoType = {
  name: string
  location: string
  @description('Specifies whether soft delete should be enabled for the Key Vault.')
  enableSoftDelete: bool
  @description('The number of days to retain deleted data in the Key Vault.')
  softDeleteRetentionInDays: int
  @description('The SKU name of the Key Vault.')
  skuName: 'standard' | 'premium'
  @description('The SKU family of the Key Vault.')
  skuFamily: 'A' | 'B'
  enableRbacAuthorization: bool
  enablePublicNetworkAccess: bool
  roleAssignments: roleAssignmentType
  lock: LockType
}

type LockType = 'CanNotDelete' | 'NotSpecified' | 'ReadOnly'

@export()
type AISearchInfoType = {
  name: string
  type: 'sistemas' | 'docs'
  location: string
  skuName:
    | 'basic'
    | 'free'
    | 'standard'
    | 'standard2'
    | 'standard3'
    | 'storage_optimized_l1'
    | 'storage_optimized_l2'
    | null
  // skuName: string
  partitionCount: int
  replicaCount: int
  enablePublicNetworkAccess: bool
  semanticSearch: 'disabled' | 'free' | 'standard'
  roleAssignments: roleAssignmentType
  lock: LockType
}

@export()
type OpenAIServiceType = {
  name: string
  location: string
  @description('The name of the SKU. Be aware that not all SKUs may be available for your Subscription. Allowed = ["F0", "S0", "S1", "S2", "S3", "S4"]. See: https://learn.microsoft.com/en-us/rest/api/cognitiveservices/accountmanagement/resource-skus')
  skuName: string
  kind: string
  customSubDomainName: string
  enablePublicNetworkAccess: bool
  deployments: DeploymentType[]
  roleAssignments: roleAssignmentType
  lock: LockType
}

@export()
type roleAssignmentType = {
  @description('Required. The role to assign. You can provide either the display name of the role definition, the role definition GUID, or its fully qualified ID in the following format: \'/providers/Microsoft.Authorization/roleDefinitions/c2f4ef07-c644-48eb-af81-4b1b4947fb11\'.')
  roleDefinitionIdOrName: string

  @description('Required. The principal ID of the principal (user/group/identity) to assign the role to.')
  principalId: string

  @description('Optional. The principal type of the assigned principal ID.')
  principalType: ('ServicePrincipal' | 'Group' | 'User' | 'ForeignGroup' | 'Device')?

  @description('Optional. The description of the role assignment.')
  description: string?

  @description('Optional. The conditions on the role assignment. This limits the resources it can be assigned to. e.g.: @Resource[Microsoft.Storage/storageAccounts/blobServices/containers:ContainerName] StringEqualsIgnoreCase "foo_storage_container".')
  condition: string?

  @description('Optional. Version of the condition.')
  conditionVersion: '2.0'?

  @description('Optional. The Resource Id of the delegated managed identity resource.')
  delegatedManagedIdentityResourceId: string?
}[]?

@export()
type FuncStorageAccountInfoType = {
  name: string
  location: string
  funcAppNames: string[]
  lock: LockType
}

@export()
type StorageAccountInfoType = {
  name: string
  location: string
  enablePublicNetworkAccess: bool
  roleAssignments: roleAssignmentType
  lock: LockType
}

@export()
type ApimOpenAISubsInfoType = {
  rgName: string
  apimServiceName: string
  name: string
  productName: string
  displayName: string
}

@export()
type AppServicePlanInfoType = {
  appServicePlanName: string
  location: string
  sku: string
  kind: string
}

@export()
type FunctionApp2Type = {
  location: string
  appInsightsLocation: string
  functionAppName: string
  hostingPlanName: string
  applicationInsightsName: string
  storageAccountName: string
  functionWorkerRuntime: string
  functionName: string
}

@export()
type ApimInfoType = {
  location: string
  name: string
  sku: string
  capacity: int
  properties: object
  openAIServiceName: string
  openAPIDefinition: string
  policyFragments: array
  Backends: array
}

@export()
type azureOpenAIInfotype = {
  location: string
  name: array
  sku: string
  publicNetwork: string
  subnetRef: string
  Deployments: array
}

@export()
type roleAssignmentInfoType = {
  name: string
  principalId: string
  roleDefinitionId: string
}

@export()
type serviceBusNamespaceInfoType = {
  name: string
  skuName: string
}

@export()
type serviceBusQueuesListType = {
  name: string
  properties: object
}

@export()
type ContainerInfoType = {
  name: string
  properties: object
}
