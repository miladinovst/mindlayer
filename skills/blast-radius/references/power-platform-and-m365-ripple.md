# Power Platform, Logic Apps & Microsoft 365 Ripple Patterns

## Problem Addressed
Enterprise Microsoft systems frequently have **low-code consumers outside the application codebase** — Power Automate flows, Azure Logic Apps, Copilot Studio connectors, and SharePoint/Teams webhooks — that break silently when backend APIs, Function URLs, or Dataverse/SharePoint field names change.

## Files & Evidence to Inspect
- **OpenAPI / Swagger contracts** (`openapi.yaml`, `swagger.json`) used to generate Power Platform Custom Connectors
- **Azure Functions HTTP routes** (`route: 'v1/approvals'`, `authLevel`) invoked by Logic Apps / Power Automate HTTP actions
- **Logic Apps workflow definitions** (`workflow.json`, `*.bicep` `Microsoft.Logic/workflows`) referencing JSON property expressions like `@body('Call_API')?['customerTier']`
- **SharePoint / Dataverse schemas** (`solution.xml`, schema JSON, Graph list item queries referencing SharePoint **internal column names** — which differ from display names!)

## High-Risk Breaking Changes
1. Renaming or removing a JSON response property breaks Logic Apps / Power Automate `Parse JSON` schemas and Copilot Studio topic variable bindings.
2. Changing an Azure Function HTTP `authLevel` from `function` to `anonymous` (or rotating host keys) breaks Logic Apps actions storing `?code=...`.
3. Changing an endpoint from synchronous `200 OK` to async `202 Accepted` breaks Power Automate flows expecting an immediate payload unless `Location` polling headers follow the Async Pattern.
4. Changing webhook signature verification headers or payload nesting breaks Teams outgoing webhooks and Graph change notification handlers.

## Required Unknown-Dependency Disclosure
Because Power Automate flows and Copilot Studio topics frequently live in Power Platform Environments rather than Git, **always** disclose them under `Unknown Dependencies` whenever a public or internal HTTP/webhook/Function contract changes, and recommend checking APIM / Application Insights caller telemetry for `PowerAutomate` / `LogicApps` user agents before shipping breaking changes.
