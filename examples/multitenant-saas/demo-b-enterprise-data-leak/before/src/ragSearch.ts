import { SearchClient } from "@azure/search-documents";

export interface AuthContext {
  userId: string;
  tenantId: string;
}

export async function retrieveTenantDocs(
  searchClient: SearchClient<Record<string, unknown>>,
  auth: AuthContext,
  query: string
) {
  const safeTenantId = auth.tenantId.replace(/'/g, "''");
  return searchClient.search(query, {
    top: 5,
    filter: `tenantId eq '${safeTenantId}'`,
    select: ["id", "title", "content", "tenantId"],
  });
}
