import { validateImage, v1Labels } from './classification.js'

export const optionalFields = [
  ['color', 'Colour'], ['size', 'Size'], ['material', 'Fabric'], ['pattern', 'Pattern'],
  ['fit', 'Fit'], ['sleeve', 'Sleeve'], ['length', 'Length'], ['occasion', 'Occasion'],
  ['comfort', 'Comfort'], ['season', 'Season'],
]

function validatedDetails(fields) {
  if (fields.category !== 'Other' && !v1Labels.includes(fields.category)) throw new Error('Select a category.')
  if (!['owned', 'considering_purchase'].includes(fields.ownership_status)) {
    throw new Error('Choose whether you own this garment or are considering it.')
  }
  const entry = {
    category: fields.category,
    ownership_status: fields.ownership_status,
  }
  if (fields.category === 'Other') {
    const custom = fields.custom_category?.trim()
    if (!custom) throw new Error('Enter a name for the Other category.')
    entry.custom_category = custom
  }
  for (const [key] of optionalFields) {
    const value = fields[key]?.trim()
    if (value) entry[key] = value
  }
  const price = fields.price?.trim()
  if (price) {
    if (!/^\d{1,10}(\.\d{1,2})?$/.test(price)) {
      throw new Error('Enter a non-negative rupee amount with up to 10 digits and 2 decimal places.')
    }
    // Keep the decimal string intact for the backend's Decimal validation.
    entry.price = price
  }
  return entry
}

export function confirmedEntry(fields, method, file) {
  if (method !== 'manual' && !file) throw new Error('Choose an image or switch to manual entry.')
  if (file) validateImage(file)
  return { ...validatedDetails(fields), confirmed: true, entry_method: method }
}

export function garmentChanges(record, fields) {
  const values = validatedDetails({
    ...record, price: record.price?.toString(), ...fields,
  })
  // Blank controls clear values. Missing controls and immutable fields stay untouched.
  const changes = {}
  const keys = ['category', 'custom_category', 'ownership_status', 'price', ...optionalFields.map(([key]) => key)]
  for (const key of keys) {
    const next = values[key] ?? null
    const previous = record[key] ?? null
    if (key === 'price' && next !== null && Number(next) === previous) continue
    if (next !== previous) changes[key] = next
  }
  return changes
}

export async function saveGarment(fields, method, file, request = fetch) {
  const entry = confirmedEntry(fields, method, file)
  const options = { method: 'POST', signal: AbortSignal.timeout(60000) }
  if (file) {
    const body = new FormData()
    for (const [key, value] of Object.entries(entry)) body.append(key, value)
    body.append('file', file, file.type === 'image/png' ? 'garment.png' : 'garment.jpg')
    options.body = body
  } else {
    options.headers = { 'Content-Type': 'application/json' }
    options.body = JSON.stringify(entry)
  }

  const unknown = 'Could not confirm the save. Check your connection before trying again. A retry could create a duplicate.'
  let response
  try {
    response = await request('/api/garments', options)
  } catch {
    throw new Error(unknown)
  }
  if (response.status === 422) throw new Error('Check the category, ownership and optional details, then try again.')
  if ([400, 413, 415].includes(response.status)) throw new Error('Check the image format and size, or choose another image.')
  if (!response.ok) throw new Error('Could not save the garment. Your details are still here. Please try again.')
  const saved = await response.json().catch(() => null)
  if (response.status !== 201 || !Number.isInteger(saved?.id) || saved.category !== entry.category) {
    throw new Error(unknown)
  }
  return saved
}
