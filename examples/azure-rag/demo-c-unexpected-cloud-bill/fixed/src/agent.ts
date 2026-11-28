export async function answerQuestion(openai: any, searchClient: any, question: string) {
  // Single query embedding + rely on Azure AI Search semantic ranker (no per-doc LLM/embed loop)
  const embedding = await openai.embeddings.create({ model: "text-embedding-3-small", input: question });
  const docs = await searchClient.search(question, {
    top: 5,
    queryType: "semantic",
    vector: embedding.data[0].embedding,
  });

  const completion = await openai.chat.completions.create({
    model: "gpt-4o",
    messages: [{ role: "user", content: `${question}\n${JSON.stringify(docs)}` }],
  });
  return completion.choices[0].message.content;
}
