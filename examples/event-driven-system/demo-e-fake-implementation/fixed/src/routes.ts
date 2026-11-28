import express from "express";
import { ServiceBusClient } from "@azure/service-bus";

export function createApp(sbClient: ServiceBusClient, queueName: string) {
  const app = express();
  app.get("/health", (_req, res) => res.json({ status: "ok" }));

  app.post("/api/documents/upload", async (req, res, next) => {
    try {
      const docId = `doc-${Date.now()}`;
      const sender = sbClient.createSender(queueName);
      await sender.sendMessages({ body: { documentId: docId, payload: req.body } });
      await sender.close();
      return res.status(202).json({ status: "queued", documentId: docId });
    } catch (err) {
      return next(err);
    }
  });

  return app;
}
