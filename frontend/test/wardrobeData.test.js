import test from 'node:test'
import assert from 'node:assert/strict'
import { startRequest } from '../src/classification.js'
import { cardDetails, getWardrobe, imageUrl } from '../src/wardrobeData.js'

const garment = { id: 1, category: 'Tshirts', ownership_status: 'owned', image_url: null }
const custom = { id: 2, category: 'Other', custom_category: 'Joggers', ownership_status: 'considering_purchase' }

test('loads all records from the proxy without caching, newest first', async () => {
  const signal = new AbortController().signal
  let received
  const records = await getWardrobe(signal, async (...args) => {
    received = args
    return Response.json([garment, custom])
  })
  assert.deepEqual(received, ['/api/garments', { signal, cache: 'no-store' }])
  assert.deepEqual(records, [custom, garment])
})

test('an empty array is a valid empty wardrobe and a fresh request reflects a save', async () => {
  const stored = []
  const request = async () => Response.json(stored)
  assert.deepEqual(await getWardrobe(undefined, request), [])
  stored.push(garment)
  assert.deepEqual(await getWardrobe(undefined, request), [garment])
})

test('malformed lists, duplicate IDs and invalid record fields fail validation', async () => {
  for (const data of [null, {}, [null], [garment, garment], ...[
    { id: -1 }, { category: 'Other' }, { category: 'Unknown' }, { price: -1 },
    { price: 'free' }, { ownership_status: 'unknown' }, { size: [] }, { image_url: {} },
  ].map(change => [{ ...garment, ...change }])]) {
    await assert.rejects(getWardrobe(undefined, async () => Response.json(data)), /read/)
  }
})

test('network, HTTP and JSON failures are distinct from an empty list', async () => {
  await assert.rejects(getWardrobe(undefined, async () => { throw new Error() }), /reach/)
  await assert.rejects(getWardrobe(undefined, async () => new Response('', { status: 500 })), /load/)
  await assert.rejects(getWardrobe(undefined, async () => new Response('bad')), /read/)
})

test('only the matching local garment image path is proxied', () => {
  assert.equal(imageUrl({ ...garment, image_url: '/garments/1/image' }), '/api/garments/1/image')
  for (const path of [null, undefined, '/garments/2/image', '//external/img', '../image', 'data:image/png,x']) {
    assert.equal(imageUrl({ ...garment, image_url: path }), null)
  }
})

test('card labels preserve custom names, rupee grouping and up to three supplied attributes', () => {
  assert.deepEqual(cardDetails(garment), { title: 'T-shirts', attributes: [], price: null })
  assert.equal(cardDetails({ ...garment, price: 0 }).price, '₹0.00')
  assert.deepEqual(cardDetails({ ...custom, color: 'Grey', size: 'M', fit: 'Loose', season: 'Winter', price: 123456.5 }), {
    title: 'Joggers', price: '₹1,23,456.50', attributes: [['Colour', 'Grey'], ['Size', 'M'], ['Fit', 'Loose']],
  })
})

test('an earlier slow list response cannot overwrite the refreshed wardrobe', async () => {
  const old = Promise.withResolvers()
  const fresh = Promise.withResolvers()
  const updates = []
  const cancel = startRequest(signal => getWardrobe(signal, () => old.promise), result => updates.push(result))
  cancel()
  startRequest(signal => getWardrobe(signal, async () => Response.json([custom])), result => {
    updates.push(result)
    fresh.resolve()
  })
  await fresh.promise
  old.resolve(Response.json([]))
  await new Promise(resolve => setImmediate(resolve))
  assert.deepEqual(updates, [{ data: [custom] }])
})
