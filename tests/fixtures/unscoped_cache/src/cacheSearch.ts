export async function getCachedAnswer(redis: any, tenantId: string, docId: string) {
  // Missing tenantId prefix in shared Redis cache!
  return redis.get(`doc:${docId}`);
}
