# MindLayer Product Roadmap

MindLayer's long-term vision is a **vendor-neutral engineering intelligence layer** sitting between AI-generated software changes and production systems.

> **Open-source commitment**: The open-source core will never be artificially crippled to force a paid upgrade. Every local skill, ETG schema, deterministic verifier, and benchmark suite remains MIT-licensed.

---

## Phase 1 — Open-Source Core (Current: `v0.1.0`)

- 12 portable, independently installable Agent Skills compliant with `agentskills.io`
- Portable Engineering Truth Graph (ETG) JSON/JSONL specification and deterministic CLI (`scripts/etg.py`)
- Unified Engineering Evidence Protocol (`VERIFIED` / `INFERRED` / `UNVERIFIED` / `STALE` / `CONTRADICTED`)
- Deep Microsoft & Azure specialization (Azure AI / Foundry, Compute, Data, Integration, Entra ID, Microsoft Graph, Bicep/Terraform, GitHub Actions, Azure DevOps)
- 7 runnable synthetic demonstration repositories (Demos A–G)
- MindLayer Bench (`evals/`) with 56 structured evaluation cases and deterministic test harness

---

## Phase 2 — CI/CD & Developer Workflow Integration (Next)

- **SARIF 2.1.0 emitter**: Export deterministic MindLayer findings directly into GitHub Code Scanning and Azure DevOps Advanced Security
- **GitHub Action & Azure Pipelines template**: Reproducible pre-merge `cloud-contracts`, `tenant-isolation`, and `rollback-plan` checks on pull requests
- **Multi-agent MindLayer Bench runner**: Standardized, reproducible A/B evaluation harness comparing baseline vs. MindLayer-enabled runs across Claude Code, Cursor, GitHub Copilot, Codex, and Gemini CLI with published verified results
- **Tree-sitter / language-server optional adapters**: Upgrade heuristic TypeScript/Python/C# extractors to full AST precision when optional parsers are present

---

## Phase 3 — Multi-Cloud Ecosystem Expansion

Using MindLayer's cloud-agnostic ETG and Evidence schemas without redesign:
- **AWS pack**: IAM trust/resource policies, Lambda/ECS/EKS contracts, DynamoDB partition keys, SQS/SNS/EventBridge, Bedrock/OpenSearch RAG isolation
- **GCP pack**: IAM Workload Identity, Cloud Run/GKE contracts, Firestore/Spanner/PubSub, Vertex AI Search & Agent Builder
- **Kubernetes & Hybrid pack**: Helm/Kustomize value-to-deployment contracts, NetworkPolicies, ServiceAccount RBAC, Istio/Gateway routing

---

## Phase 4 — Enterprise Engineering Intelligence (Future Commercial Horizon)

*Not implemented in the open-source repository; documented for architectural alignment:*
- **Organization-wide Engineering Truth Graph**: Federated dependency graphs spanning hundreds of microservices and repositories
- **Cross-repository blast-radius analysis**: Trace a shared contract or Event Grid schema change across downstream consumer repositories before merge
- **Approved live cloud reconciliation**: Read-only reconciliation against Azure Resource Graph, Entra ID, AWS Config, and Kubernetes clusters with audit trails
- **Historical incident intelligence & policy governance**: Connect postmortems and organizational invariants directly into pre-ship verification gates
