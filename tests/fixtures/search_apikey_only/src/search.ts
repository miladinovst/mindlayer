import { DefaultAzureCredential } from "@azure/identity";
import { SearchClient } from "@azure/search-documents";
export const client = new SearchClient("https://example.search.windows.net", "docs", new DefaultAzureCredential());
