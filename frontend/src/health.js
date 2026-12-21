export async function isHealthy(signal, request = fetch) {
  const response = await request('/api/health', { signal, cache: 'no-store' })
  return response.ok && (await response.json())?.status === 'healthy'
}
