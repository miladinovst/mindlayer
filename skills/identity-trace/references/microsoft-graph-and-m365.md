# Microsoft Graph, Microsoft 365, SharePoint & Teams Identity Flows

## Problem Addressed
Enterprise Microsoft 365 apps (Teams tabs/bots, SharePoint integrations, Copilot Studio extensions, Graph daemons) fail with `403 AccessDenied`, `AADSTS65001` consent loops, or over-privileged tenant-wide exposure because delegated vs. application Graph permissions, OBO chains, and SharePoint `Sites.Selected` grants are misconfigured.

## Files & Evidence to Inspect
- **Graph SDK calls**: `graphClient.api("/me/...")`, `graphClient.api("/users/{id}/...")`, `graphClient.api("/sites/{siteId}/...")`, `graphClient.api("/drives/...")`, `GraphServiceClient`
- **Permission declarations**: App Registration manifests, Bicep Graph resources, MSAL `scopes`, OBO `ConfidentialClientApplication` / `OnBehalfOfCredential`
- **Teams / Bot / Copilot Studio**: `manifest.json` (`webApplicationInfo.id`, `webApplicationInfo.resource: "api://<domain>/<bot-or-app-id>"`), Bot Framework `MicrosoftAppType` (`UserAssignedMSI` vs `SingleTenant` vs `MultiTenant`)

## Critical Microsoft Graph Failure Modes
1. **`/me` endpoint called with Application (client credentials) token**:
   - Calling `GET /v1.0/me` with a daemon/client-credentials token ALWAYS fails (`400 BadRequest: /me request is only valid with delegated authentication flow`). Must use `/users/{userId}` with application permissions or OBO delegated token.
2. **Over-privileged SharePoint `Sites.Read.All` vs least-privilege `Sites.Selected`**:
   - Granting `Sites.Read.All` (Application) exposes **every SharePoint site in the entire M365 tenant** (including Executive/HR/Legal) to the app. Production apps should use `Sites.Selected` paired with explicit per-site `POST /sites/{site-id}/permissions` grants.
3. **Teams Tab SSO `webApplicationInfo.resource` mismatch**:
   - Teams SSO requires `api://<fully-qualified-domain>/<app-id>` to match the Entra App Registration's Application ID URI AND requires pre-authorizing the Microsoft Teams desktop/web/mobile client IDs (`1fec8e78-bce4-4aaf-ab1b-5451cc387264`, `5e3ce6c0-2b1f-4285-8d4b-75ee78787346`).
4. **OBO token expiry & Conditional Access (CAE / Claims challenge)**:
   - Backend receiving `401` with `WWW-Authenticate: Bearer ... claims="..."` from Graph must surface the claims challenge back to the client for step-up MFA rather than retrying infinitely.

## Common False Positives
- Requesting `https://graph.microsoft.com/.default` in a daemon service is mandatory for client-credentials flows (individual scopes cannot be dynamically requested with client credentials).
