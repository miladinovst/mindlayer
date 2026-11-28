param location string = resourceGroup().location
param searchServiceUrl string

resource apiApp 'Microsoft.App/containerApps@2024-03-01' = {
  name: 'rag-document-api'
  location: location
  properties: {
    template: {
      containers: [
        {
          name: 'api'
          image: 'mcr.microsoft.com/azuredocs/containerapps-helloworld:latest'
          env: [
            {
              name: 'AZURE_SEARCH_ENDPOINT'
              value: searchServiceUrl
            }
            {
              name: 'SEARCH_INDEX_NAME'
              value: 'documents'
            }
          ]
        }
      ]
    }
  }
}
