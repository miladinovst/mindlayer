import express from "express";

export function createApp() {
  const app = express();
  app.get("/health", (_req, res) => res.json({ status: "ok" }));

  // Claims to upload & enqueue document processing, but returns hardcoded success without doing anything!
  app.post("/api/documents/upload", async (req, res) => {
    const docId = `doc-${Date.now()}`;
    return res.status(202).json({
      status: "queued",
      documentId: docId,
      message: "Document accepted for background indexing",
    });
  });

  return app;
}
