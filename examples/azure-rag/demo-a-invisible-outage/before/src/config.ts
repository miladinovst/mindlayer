export interface SearchConfig {
  endpoint: string;
  indexName: string;
}

export function loadSearchConfig(): SearchConfig {
  const endpoint = process.env.SEARCH_ENDPOINT;
  const indexName = process.env.SEARCH_INDEX_NAME ?? "documents";
  if (!endpoint) {
    throw new Error("Missing SEARCH_ENDPOINT");
  }
  return { endpoint, indexName };
}
