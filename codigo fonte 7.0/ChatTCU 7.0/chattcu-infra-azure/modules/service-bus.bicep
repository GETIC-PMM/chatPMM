import {serviceBusNamespaceInfoType} from 'types.bicep'
param serviceBusNamespaceInfo serviceBusNamespaceInfoType

import {serviceBusQueuesListType} from 'types.bicep'
param serviceBusQueues serviceBusQueuesListType[]
param tags object


@description('Location for all resources.')
param location string

resource serviceBusNamespace 'Microsoft.ServiceBus/namespaces@2022-01-01-preview' = {
  name: serviceBusNamespaceInfo.name
  location: location
  sku: {
    name: serviceBusNamespaceInfo.skuName
  }
  properties: {}
  tags: tags
}

resource serviceBusQueue 'Microsoft.ServiceBus/namespaces/queues@2022-01-01-preview' = [for Index in serviceBusQueues: {
  parent: serviceBusNamespace
  name: Index.name
  properties: Index.properties
}]
