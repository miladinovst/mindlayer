param principalId string

resource kv 'Microsoft.KeyVault/vaults@2023-07-01' = {
  name: 'kv-mindlayer-test'
  properties: {
    enableRbacAuthorization: false
  }
}

resource kvSecretsUser 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(kv.id, principalId, '4633458b-17de-408a-b874-0445c86b69e6')
  properties: {
    principalId: principalId
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '4633458b-17de-408a-b874-0445c86b69e6')
  }
}
