// ============================================================
// Azure Infrastructure - Bicep IaC
// Creates: Resource Group, ACR, Container Apps Environment
// ============================================================
param location string = resourceGroup().location
param appName string = 'secure-flask-app'
param acrName string = 'secureflaskacr${uniqueString(resourceGroup().id)}'

// --- Azure Container Registry ---
resource acr 'Microsoft.ContainerRegistry/registries@2023-07-01' = {
  name: acrName
  location: location
  sku: { name: 'Basic' }
  properties: {
    adminUserEnabled: false   // use managed identity, not admin password
  }
}

// --- Log Analytics for monitoring ---
resource logAnalytics 'Microsoft.OperationalInsights/workspaces@2022-10-01' = {
  name: '${appName}-logs'
  location: location
  properties: {
    sku: { name: 'PerGB2018' }
    retentionInDays: 30
  }
}

// --- Container Apps Environment ---
resource containerEnv 'Microsoft.App/managedEnvironments@2023-05-01' = {
  name: '${appName}-env'
  location: location
  properties: {
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsConfiguration: {
        customerId: logAnalytics.properties.customerId
        sharedKey: logAnalytics.listKeys().primarySharedKey
      }
    }
  }
}

// --- Container App ---
resource containerApp 'Microsoft.App/containerApps@2023-05-01' = {
  name: appName
  location: location
  properties: {
    managedEnvironmentId: containerEnv.id
    configuration: {
      ingress: {
        external: true
        targetPort: 8080
        transport: 'http'
      }
      secrets: [
        { name: 'api-key', value: 'REPLACE-WITH-KEY-VAULT-REF' }
      ]
    }
    template: {
      containers: [
        {
          name: appName
          image: '${acr.properties.loginServer}/${appName}:latest'
          resources: { cpu: json('0.5'), memory: '1Gi' }
          env: [
            { name: 'API_KEY', secretRef: 'api-key' }
            { name: 'FLASK_DEBUG', value: 'false' }
          ]
        }
      ]
      scale: { minReplicas: 1, maxReplicas: 3 }
    }
  }
}

output acrLoginServer string = acr.properties.loginServer
output appUrl string = 'https://${containerApp.properties.configuration.ingress.fqdn}'
