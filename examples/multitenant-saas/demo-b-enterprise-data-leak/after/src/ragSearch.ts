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
  // Refactored to use semantic query — accidentally dropped tenantId filter!
  return searchClient.search(query, {
    top: 5,
    queryType: "semantic",
    select: ["id", "title", "content", "tenantId"],
  });
}
