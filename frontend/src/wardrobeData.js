import { displayName, v1Labels } from './classification.js'
import { garmentChanges, optionalFields } from './garments.js'

export const ownershipFilters = [
  ['all', 'All'], ['owned', 'Owned'], ['considering_purchase', 'Considering Purchase'],
]

export function filterGarments(records, filter) {
  return filter === 'all' ? records : records.filter(item => item.ownership_status === filter)
}

const rupees = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' })

export function imageUrl(record) {
  const path = `/garments/${record.id}/image`
  return record.image_url === path ? '/api' + path : null
}

function validRecord(record) {
  if (!Number.isSafeInteger(record?.id) || record.id < 1) return false
  if (record.category === 'Other') {
    if (typeof record.custom_category !== 'string' || !record.custom_category.trim()) return false
  } else if (!v1Labels.includes(record.category)) return false
  return ['owned', 'considering_purchase'].includes(record.ownership_status) &&
    ['entry_method', 'created_at', 'updated_at'].every(key => record[key] == null || typeof record[key] === 'string') &&
    (record.price == null || (Number.isFinite(record.price) && record.price >= 0)) &&
    (record.image_url == null || typeof record.image_url === 'string') &&
    optionalFields.every(([key]) => record[key] == null || typeof record[key] === 'string')
}

export function cardDetails(record) {
  const attributes = optionalFields
    .filter(([key]) => record[key]?.trim())
    .slice(0, 3)
    .map(([key, label]) => [label, record[key]])
  return {
    title: record.category === 'Other' ? record.custom_category : displayName(record.category),
    price: record.price == null ? null : rupees.format(record.price),
    attributes,
  }
}

export async function getWardrobe(signal, request = fetch) {
  let response
  try {
    response = await request('/api/garments', { signal, cache: 'no-store' })
  } catch {
    throw new Error('Could not reach your wardrobe. Check the backend connection.')
  }
  if (!response.ok) throw new Error('Could not load your wardrobe. Please try again.')
  const records = await response.json().catch(() => null)
  if (!Array.isArray(records) || !records.every(validRecord) ||
      new Set(records.map(item => item.id)).size !== records.length) {
    throw new Error('Could not read the saved garments. Please try again.')
  }
  // Match SQLite's descending auto-increment IDs even if a response is reordered.
  return records.sort((a, b) => b.id - a.id)
}

export class MissingGarment extends Error {}

async function garmentRequest(id, options, request) {
  if (!Number.isSafeInteger(id) || id < 1) throw new Error('Invalid garment ID.')
  let response
  try {
    response = await request(`/api/garments/${id}`, options)
  } catch {
    throw new Error('Connection interrupted. Check your connection and retry.')
  }
  if (response.status === 404) throw new MissingGarment('This garment is no longer in your wardrobe.')
  if (response.status === 422) throw new Error('Check your category, ownership and optional details.')
  if (!response.ok) throw new Error('Could not complete the request. Please try again.')
  if (options.method === 'DELETE') {
    if (response.status !== 204) throw new Error('Could not confirm deletion. Please retry.')
    return
  }
  const record = await response.json().catch(() => null)
  if (response.status !== 200 || !validRecord(record) || record.id !== id) {
    throw new Error('Could not verify the garment. Please retry.')
  }
  return record
}

export function getGarment(id, signal, request = fetch) {
  return garmentRequest(id, { signal, cache: 'no-store' }, request)
}

export async function updateGarment(record, fields, request = fetch) {
  const changes = garmentChanges(record, fields)
  if (!Object.keys(changes).length) throw new Error('Change a detail before saving.')
  const updated = await garmentRequest(record.id, {
    method: 'PATCH', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(changes), signal: AbortSignal.timeout(60000),
  }, request)
  for (const [key, value] of Object.entries(changes)) {
    const expected = key === 'price' && value !== null ? Number(value) : value
    if (updated[key] !== expected) throw new Error('Could not verify your changes. Please retry.')
  }
  return updated
}

export function deleteGarment(id, request = fetch) {
  return garmentRequest(id, { method: 'DELETE', signal: AbortSignal.timeout(60000) }, request)
}
