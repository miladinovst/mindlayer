param location string = resourceGroup().location
param searchServiceUrl string
param sbNamespaceHost string
param searchServiceId string

resource sbNs 'Microsoft.ServiceBus/namespaces@2022-10-01-preview' = {
  name: 'sb-healthy-rag'
  location: location
}

resource docQueue 'Microsoft.ServiceBus/namespaces/queues@2022-10-01-preview' = {
  parent: sbNs
  name: 'document-events'
}

resource apiApp 'Microsoft.App/containerApps@2024-03-01' = {
  name: 'healthy-rag-api'
  location: location
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    configuration: {
      ingress: {
        external: true
        targetPort: 8080
      }
    }
    template: {
      containers: [
        {
          name: 'api'
          image: 'mcr.microsoft.com/azuredocs/containerapps-helloworld:latest'
          probes: [
            {
              type: 'Readiness'
              httpGet: {
                path: '/healthz'
                port: 8080
              }
            }
          ]
          env: [
            { name: 'AZURE_SEARCH_ENDPOINT', value: searchServiceUrl }
            { name: 'AZURE_SEARCH_INDEX', value: 'documents' }
            { name: 'SERVICEBUS_NAMESPACE', value: sbNamespaceHost }
            { name: 'APPLICATIONINSIGHTS_CONNECTION_STRING', value: 'InstrumentationKey=placeholder-redacted' }
          ]
        }
      ]
    }
  }
}

resource searchDataReader 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(searchServiceId, apiApp.id, '1407120a-92aa-4202-b7e9-c0e197c71c8f')
  properties: {
    principalId: apiApp.identity.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '1407120a-92aa-4202-b7e9-c0e197c71c8f')
  }
}
