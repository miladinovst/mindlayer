export async function answerQuestion(openai: any, searchClient: any, question: string) {
  const embedding = await openai.embeddings.create({ model: "text-embedding-3-small", input: question });
  const docs = await searchClient.search(question, { top: 5, vector: embedding.data[0].embedding });

  const scored: any[] = [];
  for (const doc of docs) {
    // Cost regression: re-embeds every doc AND runs a separate LLM call per chunk!
    await openai.embeddings.create({ model: "text-embedding-3-small", input: doc.content });
    const score = await openai.chat.completions.create({
      model: "gpt-4o",
      messages: [{ role: "user", content: `Rate relevance 1-10: ${doc.content}` }],
    });
    scored.push({ doc, score });
  }

  const completion = await openai.chat.completions.create({
    model: "gpt-4o",
    messages: [{ role: "user", content: `${question}\n${JSON.stringify(scored)}` }],
  });
  return completion.choices[0].message.content;
}
