import test from 'node:test'
import assert from 'node:assert/strict'
import { confirmedEntry, optionalFields, saveGarment } from '../src/garments.js'

const fields = { category: 'Jeans', ownership_status: 'owned' }
// A generated 2 × 2 blue PNG.
const png = 'iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAIAAAD91JpzAAAAEklEQVR4nGNkYPjPwMDAxAAGAAsfAQMU4wsAAAAAAElFTkSuQmCC'
const image = new File([Buffer.from(png, 'base64')], 'private.png', { type: 'image/png' })

test('manual entry sends confirmed JSON without an image or classifier', async () => {
  const calls = []
  const result = await saveGarment(fields, 'manual', null, async (url, options) => {
    calls.push([url, options])
    return Response.json({ id: 1, ...fields }, { status: 201 })
  })
  assert.equal(result.id, 1)
  assert.equal(calls.length, 1)
  const [[url, options]] = calls
  assert.equal(url, '/api/garments')
  assert.equal(options.method, 'POST')
  assert.equal(options.headers['Content-Type'], 'application/json')
  assert.deepEqual(JSON.parse(options.body), { ...fields, confirmed: true, entry_method: 'manual' })
})

test('photos, screenshots and manual attachments use the final selection and omit AI fields', async () => {
  for (const method of ['photo', 'screenshot', 'manual']) {
    let sent
    await saveGarment({ ...fields, predictions: ['Shorts'], score: 0.9, color: '  ' }, method, image,
      async (url, options) => {
        sent = options.body
        return Response.json({ id: 2, category: 'Jeans' }, { status: 201 })
      })
    assert.deepEqual([...sent.keys()].sort(), ['category', 'confirmed', 'entry_method', 'file', 'ownership_status'])
    assert.equal(sent.get('category'), 'Jeans')
    assert.equal(sent.get('entry_method'), method)
    assert.equal(sent.get('confirmed'), 'true')
    assert.equal(sent.get('file').name, 'garment.png')
    assert.deepEqual(await sent.get('file').bytes(), await image.bytes())
  }
})

test('Other requires a description and normal categories omit stale custom names', () => {
  const other = { category: 'Other', ownership_status: 'considering_purchase' }
  assert.throws(() => confirmedEntry({ ...other, custom_category: ' ' }, 'manual'), /name/)
  const entry = confirmedEntry({ ...other, custom_category: ' Joggers ' }, 'manual')
  assert.equal(entry.custom_category, 'Joggers')
  assert.equal(entry.ownership_status, 'considering_purchase')
  assert.equal(confirmedEntry({ ...fields, custom_category: 'Joggers' }, 'manual').custom_category, undefined)
})

test('optional fields preserve supplied text and decimal rupees exactly', () => {
  const details = Object.fromEntries(optionalFields.map(([key]) => [key, key + ' value']))
  const entry = confirmedEntry({ ...fields, ...details, price: '1250.50' }, 'manual')
  assert.deepEqual(entry, { ...fields, ...details, price: '1250.50', confirmed: true, entry_method: 'manual' })
  assert.equal(confirmedEntry({ ...fields, price: '0' }, 'manual').price, '0')
})

test('invalid inputs never reach the storage endpoint', async () => {
  let calls = 0
  for (const invalid of [{ category: '' }, { ownership_status: '' }, { category: 'Other' },
    ...['-1', '9.999', '1e5', '11111111111', 'free'].map(price => ({ price }))]) {
    await assert.rejects(saveGarment({ ...fields, ...invalid }, 'manual', null, () => calls++))
  }
  await assert.rejects(saveGarment(fields, 'photo', null, () => calls++), /image/)
  assert.equal(calls, 0)
})

test('save failures preserve input and never retry automatically', async () => {
  const draft = { ...fields, price: '499.50' }
  for (const status of [413, 422, 500, 503, 201]) {
    let calls = 0
    await assert.rejects(saveGarment(draft, 'manual', image, async () => {
      calls++
      return Response.json({}, { status })
    }))
    assert.equal(calls, 1)
    assert.deepEqual(draft, { ...fields, price: '499.50' })
  }
  await assert.rejects(saveGarment(draft, 'manual', image, async () => { throw new Error() }), /duplicate/)
})
