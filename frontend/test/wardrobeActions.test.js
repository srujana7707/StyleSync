import test from 'node:test'
import assert from 'node:assert/strict'
import { garmentChanges } from '../src/garments.js'
import { deleteGarment, filterGarments, getGarment, MissingGarment, updateGarment } from '../src/wardrobeData.js'

const original = {
  id: 7, category: 'Jeans', ownership_status: 'considering_purchase',
  color: 'Blue', size: 'M', price: 1250.5, entry_method: 'photo', image_url: '/garments/7/image',
}

test('PATCH sends only changed fields and preserves the image and entry method', async () => {
  let sent
  const changed = { category: 'Shorts', ownership_status: 'owned', color: 'Navy' }
  const saved = await updateGarment(original, {
    ...changed, price: '1250.50', file: 'ignored', entry_method: 'manual', image_url: null,
  }, async (url, options) => {
    sent = { url, ...options }
    return Response.json({ ...original, ...changed })
  })
  assert.equal(sent.url, '/api/garments/7')
  assert.equal(sent.method, 'PATCH')
  assert.equal(sent.headers['Content-Type'], 'application/json')
  assert.deepEqual(JSON.parse(sent.body), changed)
  assert.equal(saved.image_url, original.image_url)
})

test('blank optional values clear fields, omitted values stay unchanged and zero is a price', () => {
  assert.deepEqual(garmentChanges(original, { price: '', color: '  ', size: 'M' }), { price: null, color: null })
  assert.deepEqual(garmentChanges(original, { price: '0' }), { price: '0' })
  assert.deepEqual(garmentChanges(original, {}), {})
})

test('custom categories validate, rename, and clear when switching to a model category', () => {
  const other = { ...original, category: 'Other', custom_category: 'Joggers' }
  assert.deepEqual(garmentChanges(other, { custom_category: ' Track pants ' }), { custom_category: 'Track pants' })
  assert.deepEqual(garmentChanges(other, { category: 'Shirts' }), { category: 'Shirts', custom_category: null })
  assert.throws(() => garmentChanges(original, { category: 'Other', custom_category: ' ' }), /name/)
})

test('invalid and unchanged submissions never reach PATCH', async () => {
  let count = 0
  for (const fields of [{}, { price: '-1' }, { category: 'Unlisted' }, { ownership_status: 'sold' }]) {
    await assert.rejects(updateGarment(original, fields, () => count++))
  }
  assert.equal(count, 0)
})

test('updates verify the response, preserve the draft and never retry automatically', async () => {
  const draft = { color: 'Pink' }
  for (const response of [Response.json(original), Response.json({ ...original, ...draft, id: 8 }),
    new Response('invalid'), new Response('', { status: 422 }), new Response('', { status: 500 })]) {
    let calls = 0
    await assert.rejects(updateGarment(original, draft, async () => { calls++; return response }))
    assert.equal(calls, 1)
    assert.deepEqual(draft, { color: 'Pink' })
  }
})

test('individual retrieval validates the ID and handles missing records for all three actions', async () => {
  assert.deepEqual(await getGarment(7, undefined, async () => Response.json(original)), original)
  await assert.rejects(getGarment(8, undefined, async () => Response.json(original)), /verify/)
  const gone = async () => new Response('', { status: 404 })
  await assert.rejects(getGarment(7, undefined, gone), MissingGarment)
  await assert.rejects(updateGarment(original, { price: '15' }, gone), MissingGarment)
  await assert.rejects(deleteGarment(7, gone), MissingGarment)
})

test('delete uses the exact garment endpoint, requires 204 and reports failures', async () => {
  let sent
  await deleteGarment(7, async (url, options) => {
    sent = [url, options.method]
    return new Response(null, { status: 204 })
  })
  assert.deepEqual(sent, ['/api/garments/7', 'DELETE'])
  await assert.rejects(deleteGarment(7, async () => Response.json({})), /confirm/)
  await assert.rejects(deleteGarment(7, async () => new Response('', { status: 500 })), /request/)
  await assert.rejects(deleteGarment(7, async () => { throw new Error() }), /Connection/)
})

test('filters preserve order and respond to ownership changes, deletion and empty lists', () => {
  const owned = { ...original, id: 6, ownership_status: 'owned' }
  const records = [original, owned]
  assert.deepEqual(filterGarments(records, 'all'), records)
  assert.deepEqual(filterGarments(records, 'owned'), [owned])
  assert.deepEqual(filterGarments(records, 'considering_purchase'), [original])
  const updated = [{ ...original, ownership_status: 'owned' }, owned]
  assert.deepEqual(filterGarments(updated, 'considering_purchase'), [])
  assert.deepEqual(filterGarments(updated.slice(1), 'owned'), [owned])
  assert.deepEqual(filterGarments([], 'all'), [])
})
