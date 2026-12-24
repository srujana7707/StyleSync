import test from 'node:test'
import assert from 'node:assert/strict'
import { classify, displayName, getCategories, maxBytes, startRequest, validateImage } from '../src/classification.js'

const categories = 'Tshirts Shirts Kurtas Tops Jeans Shorts Dresses Sarees Sweatshirts'
  .split(' ').map((label, class_id) => ({ class_id, label }))
const file = new File(['sample'], 'personal.jpg', { type: 'image/jpeg' })
const predictions = categories.slice(0, 3).map((item, i) => ({ ...item, score: [0.65, 0.2, 0.1][i] }))
const response = { model_version: 'v1', requires_confirmation: true, predictions }

test('categories use the proxy and preserve all nine IDs', async () => {
  const signal = new AbortController().signal
  const result = await getCategories(signal, async (path, options) => {
    assert.equal(path, '/api/categories')
    assert.equal(options.signal, signal)
    return Response.json({ categories, manual_categories: ['Other'] })
  })
  assert.deepEqual(result, categories)
  assert.equal(displayName('Tshirts'), 'T-shirts')
  assert.equal(displayName('Sarees'), 'Sarees')
  await assert.rejects(getCategories(signal, async () => Response.json({ categories: [] })), /categories/)
})

test('classify sends only the selected image using multipart and passes on real scores', async () => {
  const signal = new AbortController().signal
  let sent
  const result = await classify(file, categories, signal, async (url, options) => {
    sent = { url, ...options }
    return Response.json(response)
  })
  assert.equal(sent.url, '/api/classify')
  assert.equal(sent.method, 'POST')
  assert.equal(sent.signal, signal)
  assert.deepEqual([...sent.body.keys()], ['file'])
  assert.equal(sent.body.get('file').name, 'garment.jpg')
  assert.equal(await sent.body.get('file').text(), await file.text())
  assert.deepEqual(result, predictions)
})

test('JPEG and PNG up to 10 MiB are allowed, invalid files never reach fetch', async () => {
  validateImage(file)
  validateImage({ size: 10 * 1024 * 1024, type: 'image/png' })
  let calls = 0
  for (const bad of [{ size: 0 }, { size: maxBytes + 1, type: 'image/jpeg' }, { size: 4, type: 'image/gif' }]) {
    await assert.rejects(classify(bad, categories, undefined, () => calls++), /Choose/)
  }
  assert.equal(calls, 0)
})

test('rejects mismatched labels, malformed JSON, missing confirmation and invalid scores', async () => {
  for (const change of [
    { predictions: [] }, { requires_confirmation: false }, { model_version: 'v2' },
    ...[{ label: 'Other' }, { score: 1.5 }, { score: null }, predictions[1]].map(patch => ({
      predictions: [{ ...predictions[0], ...patch }, ...predictions.slice(1)],
    })),
  ]) {
    await assert.rejects(classify(file, categories, undefined, async () => Response.json({ ...response, ...change })), /verify/)
  }
  await assert.rejects(getCategories(undefined, async () => new Response('bad')), /unreadable/)
})

test('handles unavailability, image errors and network failures', async () => {
  for (const [status, message] of [[503, /unavailable/], [413, /smaller/], [400, /valid/], [415, /valid/], [500, /retry/]]) {
    await assert.rejects(classify(file, categories, undefined, async () => new Response('', { status })), message)
  }
  await assert.rejects(getCategories(undefined, async () => { throw new Error() }), /connection/)
})

test('removal cancels requests and ignores late successes and failures after replacement', async () => {
  const updates = []
  for (const fail of [false, true]) {
    const old = Promise.withResolvers()
    let signal
    const cancel = startRequest(s => { signal = s; return old.promise }, value => updates.push(value))
    cancel()
    assert.equal(signal.aborted, true)
    startRequest(async () => 'new', value => updates.push(value))
    if (fail) old.reject(new Error('old error'))
    else old.resolve('old')
    await Promise.resolve()
  }
  assert.deepEqual(updates, [{ data: 'new' }, { data: 'new' }])
})
