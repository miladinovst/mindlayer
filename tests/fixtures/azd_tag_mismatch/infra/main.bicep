resource apiApp 'Microsoft.App/containerApps@2024-03-01' = {
  name: 'ca-doc-api'
  tags: {
    'azd-service-name': 'doc-api'
  }
}
