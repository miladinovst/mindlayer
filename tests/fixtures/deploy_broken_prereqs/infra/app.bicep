resource apiApp 'Microsoft.App/containerApps@2024-03-01' = {
  name: 'broken-api'
  properties: {
    configuration: {
      secrets: [
        { name: 'db-conn', value: 'redacted' }
      ]
    }
    template: {
      containers: [
        {
          name: 'api'
          probes: [
            {
              type: 'Readiness'
              httpGet: {
                path: '/readyz'
                port: 8080
              }
            }
          ]
          env: [
            { name: 'OPENAI_KEY', secretRef: 'openai-key' }
          ]
        }
      ]
    }
  }
}
