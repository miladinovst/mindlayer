export async function sendPriority(sbClient: any, payload: any) {
  const sender = sbClient.createSender("invoice-priority");
  await sender.sendMessages({ body: payload });
}
