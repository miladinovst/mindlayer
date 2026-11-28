# Microsoft Entra ID, OAuth 2.0, OBO & Microsoft Graph Flows

## Problem Addressed
Multi-tier Microsoft apps frequently break across hops because of mismatched token audiences, wrong Entra v1/v2 `accessTokenAcceptedVersion`, missing On-Behalf-Of (OBO) `knownClientApplications`/pre-authorization, or confusing delegated (`scp`) vs. application (`roles`) permissions.

## Files & Evidence to Inspect
- Frontend: MSAL config (`auth.authority`, `auth.clientId`, `loginRequest.scopes`)
- Backend API: JWT middleware (`audience`, `issuer`, `Microsoft.Identity.Web` `AzureAd` section, `fastapi-azure-auth`, `passport-azure-ad` / `jose`)
- App Registration manifests / Bicep Microsoft Graph resources: `requestedAccessTokenVersion`, `oauth2PermissionScopes`, `appRoles`, `requiredResourceAccess`
- OBO exchange code: `ConfidentialClientApplication.acquireTokenOnBehalfOf`, `OnBehalfOfCredential`, downstream `scopes` (e.g., `https://graph.microsoft.com/User.Read`)

## Diagnostic Decision Matrix
| Symptom | Root Cause Class | What to Verify |
| :--- | :--- | :--- |
| Frontend requests `User.Read` and sends that token to Backend API | **Audience mismatch (`aud`)** | Frontend must request `api://<backend-client-id>/<scope>`, NOT Graph's scope directly; Backend exchanges via OBO for Graph. |
| Backend validates `aud: <guid>` but token has `aud: api://<guid>` | **v1 vs v2 token version mismatch** | Check `accessTokenAcceptedVersion` (`2` for v2) and middleware accepted audiences. |
| `AADSTS65001` on OBO exchange | **Missing consent / pre-authorization** | Backend app must pre-authorize Frontend client ID or have admin consent for downstream Graph scope. |
| `AADSTS50020` / issuer validation fails | **Tenant mismatch (`tid`)** | Single-tenant authority used with multi-tenant caller, or `validateIssuer` missing `/organizations` handling. |
| Daemon service expects `scp` claim | **Delegated vs Application confusion** | Client-credentials tokens carry `roles` (application permissions), NEVER `scp` (delegated permissions). |

## Common False Positives
- `MSAL` requesting `openid profile` alongside `api://<backend>/access_as_user` is normal (OIDC scopes do not change the access token audience).
- Using `https://graph.microsoft.com/.default` in OBO is valid when permissions are statically configured and consented on the App Registration.
