# Microsoft 365, SharePoint & Power Platform Multi-Tenant / ACL Isolation

## Problem Addressed
In enterprise Microsoft 365 RAG and Copilot systems, the biggest data-leak risk is **broken document-level permission trimming**: an ingestion pipeline indexes SharePoint Online libraries, Teams files, or Dataverse records using an Application permission (`Sites.Read.All` / `Files.Read.All`), and then serves search results to *all* authenticated employees without filtering by each document's SharePoint ACLs (`allowedGroups`, `allowedUsers`, `tenantId`).

## Files & Evidence to Inspect
- **SharePoint / Graph ingestion pipeline**:
  - Does ingestion call `/drives/{driveId}/items/{itemId}/permissions` (or Graph Connectors ACL API) and stamp `allowedUsers` (`oid`) and `allowedGroups` (Entra Security Group IDs) onto every indexed chunk in Azure AI Search?
  - Are `allowedUsers` and `allowedGroups` defined as `Collection(Edm.String)` with `"filterable": true` in the Azure AI Search index schema?
- **Query-time security trimming**:
  - Does the query pipeline resolve the signed-in user's Entra `oid` AND transitive group memberships (`POST /v1.0/me/getMemberGroups` or `groups` token claim — watch for **group overage** when a user belongs to > 200 Entra groups, where the JWT omits `groups` and sets `_claim_names: { groups: "src1" }`!)
  - Does the Azure AI Search OData filter enforce:
    `tenantId eq '<tid>' and (allowedUsers/any(u: u eq '<oid>') or allowedGroups/any(g: search.in(g, '<group-list>', ',')))`?
- **Power Platform & Dataverse**:
  - Verify Dataverse custom connectors and Copilot Studio actions run under **per-user OAuth / OBO** rather than a shared service-account connection that bypasses Dataverse table/row security roles!
  - Verify Power Platform Environment boundaries (`Dev` / `Test` / `Prod`) never point staging Copilot Studio agents at production Dataverse or SharePoint sites.

## Common False Positives
- Microsoft 365 Copilot built-in SharePoint grounding (via Microsoft Graph Copilot Retrieval API) enforces SharePoint permissions natively — this check applies to **custom RAG pipelines indexing M365 data into Azure AI Search or external vector stores**.

## Remediation & Verification
Enforce ACL stamping at ingestion, handle Entra JWT group overage via Microsoft Graph `/getMemberGroups`, fail closed when ACL claims cannot be resolved, and add a synthetic two-user/two-group regression test proving a non-HR employee cannot retrieve HR-only chunks.
