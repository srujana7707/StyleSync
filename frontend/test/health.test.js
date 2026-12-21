import test from 'node:test'
import assert from 'node:assert/strict'
import { isHealthy } from '../src/health.js'

test('only accepts a successful healthy response', async () => {
  for (const [status, code, expected] of [
    ['healthy', 200, true], ['unhealthy', 200, false], ['healthy', 503, false],
  ]) {
    const request = async url => {
      assert.equal(url, '/api/health')
      return Response.json({ status }, { status: code })
    }
    assert.equal(await isHealthy(undefined, request), expected)
  }
})

test('passes malformed responses and network errors to the status component', async () => {
  await assert.rejects(isHealthy(undefined, async () => new Response('invalid')), SyntaxError)
  await assert.rejects(isHealthy(undefined, async () => { throw new Error('offline') }), /offline/)
})
