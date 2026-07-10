import { ACRInfoType } from 'types.bicep'
@description('Azure Container Registry Info')
param acrInfo ACRInfoType

import { ACRTasksType } from 'types.bicep'
@description('Azure Container Registry Tasks Info')
param acrTasks ACRTasksType

resource acrService 'Microsoft.ContainerRegistry/registries@2025-04-01' existing = {
  name: acrInfo.name
}

resource purgeTask 'Microsoft.ContainerRegistry/registries/tasks@2025-03-01-preview' = {
  parent: acrService
  name: acrTasks.name
  location: acrTasks.location
  tags: {
    Projeto: 'NIA - Parts'
  }
  properties: {
    status: 'Enabled'
    platform: {
      os: 'linux'
      architecture: 'amd64'
    }
    agentConfiguration: {
      cpu: 2
    }
    timeout: 3600
    step: {
      type: 'EncodedTask'
      encodedTaskContent: 'dmVyc2lvbjogdjEuMS4wCnN0ZXBzOiAKICAtIGNtZDogYWNyIHB1cmdlIC0tZmlsdGVyICo6LiogLS1hZ28gMTgwZCAtLWtlZXAgMTAgLS11bnRhZ2dlZAogICAgZGlzYWJsZVdvcmtpbmdEaXJlY3RvcnlPdmVycmlkZTogdHJ1ZQogICAgdGltZW91dDogMzYwMAo='
      values: []
    }
    trigger: {
      timerTriggers: [
        {
          schedule: '0 3 * * *'
          status: 'Enabled'
          name: 't1'
        }
      ]
      baseImageTrigger: {
        baseImageTriggerType: 'Runtime'
        updateTriggerPayloadType: 'Default'
        status: 'Enabled'
        name: 'defaultBaseimageTriggerName'
      }
    }
    isSystemTask: false
  }
}
