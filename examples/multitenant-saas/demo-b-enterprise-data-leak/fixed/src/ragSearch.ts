import { SearchClient } from "@azure/search-documents";

export interface AuthContext {
  userId: string;
  tenantId: string;
}

const TENANT_ID_RE = /^[0-9a-fA-F-]{8,64}$/;

export async function retrieveTenantDocs(
  searchClient: SearchClient<Record<string, unknown>>,
  auth: AuthContext,
  query: string
) {
  if (!auth.tenantId || !TENANT_ID_RE.test(auth.tenantId)) {
    throw new Error("Invalid verified tenantId");
  }
  return searchClient.search(query, {
    top: 5,
    queryType: "semantic",
    filter: `tenantId eq '${auth.tenantId}'`,
    select: ["id", "title", "content", "tenantId"],
  });
}
