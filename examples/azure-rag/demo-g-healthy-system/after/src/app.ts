import express from "express";
import { DefaultAzureCredential } from "@azure/identity";
import { SearchClient } from "@azure/search-documents";
import { ServiceBusClient } from "@azure/service-bus";

const endpoint = process.env.AZURE_SEARCH_ENDPOINT;
const indexName = process.env.AZURE_SEARCH_INDEX ?? "documents";
const sbNamespace = process.env.SERVICEBUS_NAMESPACE;

if (!endpoint || !sbNamespace) {
  throw new Error("Missing required Azure configuration");
}

const credential = new DefaultAzureCredential();
const searchClient = new SearchClient(endpoint, indexName, credential);
const sbClient = new ServiceBusClient(sbNamespace, credential);

export function createHealthyApp() {
  const app = express();
  app.get("/healthz", (_req, res) => res.status(200).json({ status: "ok" }));

  app.get("/api/search", async (req: any, res, next) => {
    try {
      const tenantId: string = req.user.tenantId;
      if (!/^[0-9a-fA-F-]{8,64}$/.test(tenantId)) {
        return res.status(403).json({ error: "Invalid tenant context" });
      }
      const results = await searchClient.search(String(req.query.q ?? ""), {
        top: 5,
        filter: `tenantId eq '${tenantId}'`,
      });
      return res.json({ results });
    } catch (err) {
      return next(err);
    }
  });

  app.post("/api/documents", async (req: any, res, next) => {
    try {
      const sender = sbClient.createSender("document-events");
      await sender.sendMessages({ body: { tenantId: req.user.tenantId, payload: req.body } });
      await sender.close();
      return res.status(202).json({ status: "queued" });
    } catch (err) {
      return next(err);
    }
  });

  return app;
}
