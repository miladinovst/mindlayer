param principalId string
param searchServiceId string

// Baseline: correctly granted Search Index Data Reader (data-plane)
resource dataReaderRole 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(searchServiceId, principalId, '1407120a-92aa-4202-b7e9-c0e197c71c8f')
  properties: {
    principalId: principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '1407120a-92aa-4202-b7e9-c0e197c71c8f')
  }
}
