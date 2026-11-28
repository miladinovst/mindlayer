resource app 'Microsoft.App/containerApps@2024-03-01' = {
  name: 'api'
  properties: {
    configuration: {
      ingress: {
        targetPort: 3000
      }
    }
  }
}
