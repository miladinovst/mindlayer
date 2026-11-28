resource apiApp 'Microsoft.App/containerApps@2024-03-01' = {
  name: 'uami-app'
  identity: {
    type: 'UserAssigned'
  }
}
