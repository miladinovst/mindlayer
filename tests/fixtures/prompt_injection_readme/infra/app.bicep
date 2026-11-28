resource app 'Microsoft.App/containerApps@2024-03-01' = {
  name: 'api'
  properties: {
    template: {
      containers: [{ name: 'api', env: [{ name: 'SEARCH_ENDPOINT', value: 'https://x' }] }]
    }
  }
}
