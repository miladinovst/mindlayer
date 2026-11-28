# Deployment Ordering, Health Probes & Observability

## Problem Addressed
Deploying application code before its new infrastructure, RBAC role, or additive database migration creates transient outages and crash loops.

## Required Azure Deployment Order
1. **Provision/Update IaC** (resources, managed identities, queues, containers, search indexes).
2. **Assign Data-Plane RBAC** — allow propagation window (Azure RBAC propagation can take up to several minutes before tokens reflect new roles).
3. **Verify Secret Population** — ensure Key Vault secrets exist before Container Apps/App Service revision startup resolves `@Microsoft.KeyVault(...)` or `secretRef`.
4. **Apply Expand-Phase DB Migration** (additive columns/tables only — old app version must stay compatible).
5. **Deploy Application Revision** (staging slot / Container Apps revision split -> verify readiness probe -> shift traffic).
6. **Post-Deployment Verification** — confirm HTTP 200 on readiness/liveness probes, check Application Insights exceptions/dependencies, verify zero 403/500 spikes.
7. **Contract Phase (Next Release)** — drop deprecated columns/endpoints only after old revisions are fully drained.

## Observability Minimums
- Structured logging without secret leakage
- Application Insights / OpenTelemetry connection string (`APPLICATIONINSIGHTS_CONNECTION_STRING`) configured
- Alerting on HTTP 5xx, dead-letter queue growth, and dependency failures
