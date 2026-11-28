param principalId string
param searchServiceId string

// Mistakenly switched to Search Service Contributor (control-plane ONLY) — data-plane queries fail with 403!
resource controlPlaneOnlyRole 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(searchServiceId, principalId, '7ca78c08-252a-4471-8644-bb5ff32d4ba0')
  properties: {
    principalId: principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '7ca78c08-252a-4471-8644-bb5ff32d4ba0')
  }
}
