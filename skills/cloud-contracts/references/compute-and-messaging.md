# Compute, Container Ports & Messaging Contracts

## Problem Addressed
Deployments succeed while runtime traffic fails because container ports, health probes, or Service Bus / Event Grid / Storage queue names diverge between application code, Dockerfiles, IaC, and CI/CD.

## Files & Evidence to Inspect
- **Container ports & health checks**:
  - Code: `app.listen(PORT)`, `uvicorn --port`, `ASPNETCORE_URLS`, health endpoint routes (`/health`, `/healthz`, `/ready`)
  - `Dockerfile`: `EXPOSE`, `CMD` / `ENTRYPOINT` port flags
  - Bicep/Terraform: Container Apps `ingress.targetPort`, `probes[].httpGet.path` and `.port`; App Service `WEBSITES_PORT`; K8s `containerPort` / `targetPort`
  - CI/CD: `--target-port` flags in `az containerapp up/update` or GitHub Actions deploy steps
- **Azure Service Bus & Storage Queues**:
  - Code: `createSender("queue-name")`, `createReceiver("queue-name")`, `@app.service_bus_queue_trigger(queue_name=...)`, `[ServiceBusTrigger("queue-name", ...)]`
  - Bicep/Terraform: `Microsoft.ServiceBus/namespaces/queues`, `topics`, `subscriptions`, `azurerm_servicebus_queue`

## Verification Strategy
1. Trace port consistency end-to-end: `app listen port == Dockerfile EXPOSE == Container App targetPort == CI/CD override`.
2. Trace health probe path consistency: IaC `httpGet.path` must exist as an unauthenticated HTTP 200 route in the app.
3. Match every queue, topic, and subscription name referenced in senders/consumers against IaC definitions.

## Common False Positives
- Applications reading `process.env.PORT` dynamically where Container Apps sets `targetPort: 8080` and injects `PORT=8080` — valid if both align.
- Dynamically provisioned queues created via management SDK at startup (verify whether the managed identity actually holds control-plane permissions; usually it shouldn't in production).

## Microsoft-Specific Constraints
- Azure Container Apps defaults `ingress.targetPort` to `80` if omitted, whereas Node/FastAPI/.NET 8+ containers commonly listen on `3000`, `8000`, or `8080` (`ASPNETCORE_HTTP_PORTS=8080` since .NET 8).
- Azure Functions v4 requires `FUNCTIONS_WORKER_RUNTIME` and `AzureWebJobsStorage` (or `AzureWebJobsStorage__accountName` for identity-based connections).

## Remediation & Re-verification
Match `targetPort`, `EXPOSE`, and app listen port explicitly; ensure every static queue/topic exists in IaC. Verify with container startup smoke test hitting the exact probe path.
