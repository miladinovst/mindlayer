import { DefaultAzureCredential } from "@azure/identity";
import { SearchClient } from "@azure/search-documents";

export function createSearchClient(endpoint: string, indexName: string) {
  const credential = new DefaultAzureCredential();
  return new SearchClient(endpoint, indexName, credential);
}
