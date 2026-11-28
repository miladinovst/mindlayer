# Azure & Microsoft Ecosystem Ripple Patterns

## Problem Addressed
Microsoft cloud architectures combine serverless triggers, managed messaging, and SaaS connectors where indirect couplings frequently go unnoticed during code-only reviews.

## High-Risk Ripple Vectors to Inspect
1. **Azure Functions bindings (`function.json` / decorators / C# attributes)**:
   - Changing a Service Bus queue/topic name, Event Grid filter, Blob path pattern, or Timer CRON alters trigger activation without compile errors.
   - Changing `authLevel` (`function` -> `anonymous` or vice versa) breaks API Management or Logic Apps callers expecting function keys.
2. **Azure API Management (APIM) policies (`*.xml`)**:
   - Changing backend path prefixes, response headers, or JWT claim names breaks `<rewrite-uri>`, `<validate-jwt>`, or `<set-body>` Liquid templates.
3. **Azure Service Bus & Event Grid**:
   - Renaming payload fields breaks downstream Logic Apps, Azure Functions, or Copilot Studio / Power Automate connectors that parse JSON properties by exact name.
   - Removing `messageId` or `sessionId` breaks duplicate detection or session-enabled queues.
4. **Azure Cosmos DB Change Feed & SQL Migrations**:
   - Dropping or renaming a document property breaks Change Feed processors and Azure AI Search indexers projecting that field.
5. **Microsoft Foundry / Azure OpenAI & Agent Tools**:
   - Changing a tool parameter name or enum breaks agent prompts or multi-agent orchestrators referencing the old tool signature.

## Common False Positives
- Azure Functions v4 TypeScript/Python code-first triggers do not use `function.json` — do not flag missing `function.json` as an error on v4 programming models.
- Cosmos DB additive fields are schema-less for readers unless strict deserializers (`JsonUnmappedMemberHandling.Disallow`) are configured.

## Microsoft-Specific Constraints
- Azure Service Bus session-enabled queues require `sessionId` on every message; removing it causes immediate send/receive exceptions.
- Azure AI Search indexers silently ignore renamed source fields unless `fieldMappings` are updated, causing stale or empty search attributes.
