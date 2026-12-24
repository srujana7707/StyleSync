export const maxBytes = 10 * 1024 * 1024
// Shared by saved records and manual entry when the category request fails.
export const v1Labels = ['Tshirts', 'Shirts', 'Kurtas', 'Tops', 'Jeans', 'Shorts', 'Dresses', 'Sarees', 'Sweatshirts']

export function validateImage(file) {
  if (!file?.size) throw new Error('Choose a non-empty image.')
  if (file.size > maxBytes) throw new Error('Choose an image of 10 MiB or less.')
  if (!['image/jpeg', 'image/png'].includes(file.type)) {
    throw new Error('Choose a JPEG or PNG image.')
  }
}

export function displayName(label) {
  return label === 'Tshirts' ? 'T-shirts' : label
}

async function fetchJson(path, options, request) {
  let response
  try {
    response = await request(path, options)
  } catch {
    throw new Error('Could not reach StyleSync. Check the backend connection and retry.')
  }
  if (!response.ok) {
    if (path === '/api/classify') {
      if (response.status === 503) throw new Error('The classifier is unavailable. Your image is still selected.')
      if (response.status === 413) throw new Error('Choose a smaller image within 10 MiB and 25 megapixels.')
      if ([400, 415, 422].includes(response.status)) throw new Error('Choose a valid still JPEG or PNG image.')
    }
    throw new Error('StyleSync could not complete this request. Please retry.')
  }
  try {
    return await response.json()
  } catch {
    throw new Error('StyleSync returned an unreadable response. Please retry.')
  }
}

export async function getCategories(signal, request = fetch) {
  const data = await fetchJson('/api/categories', { signal }, request)
  const categories = data?.categories
  if (!Array.isArray(categories) || categories.length !== 9 ||
      categories.some((item, i) => item?.class_id !== i || typeof item.label !== 'string' || !item.label.trim()) ||
      new Set(categories.map(item => item.label)).size !== 9) {
    throw new Error('Could not verify the Model V1 categories. Please retry.')
  }
  return categories
}

export async function classify(file, categories, signal, request = fetch) {
  validateImage(file)
  const body = new FormData()
  body.append('file', file, file.type === 'image/png' ? 'garment.png' : 'garment.jpg')
  const data = await fetchJson('/api/classify', { method: 'POST', body, signal }, request)
  const results = data?.predictions
  if (data?.model_version !== 'v1' || data.requires_confirmation !== true ||
      !Array.isArray(results) || results.length !== 3 ||
      results.some(item => !Number.isInteger(item?.class_id) || !categories[item.class_id] ||
        categories[item.class_id].label !== item.label || !Number.isFinite(item.score) ||
        item.score < 0 || item.score > 1) ||
      new Set(results.map(item => item.class_id)).size !== 3) {
    throw new Error('Could not verify the category suggestions. Please retry.')
  }
  return results
}

// Effect cleanup cancels the request and also guards against a late response
// from a proxy or client that finished just before cancellation.
export function startRequest(task, update) {
  const controller = new AbortController()
  const timer = setTimeout(() => {
    controller.abort()
    update({ error: 'This request timed out. Please retry.' })
  }, 60000)
  function finish(result) {
    clearTimeout(timer)
    if (!controller.signal.aborted) update(result)
  }
  task(controller.signal).then(data => finish({ data }), error => finish({ error: error.message }))
  return () => {
    clearTimeout(timer)
    controller.abort()
  }
}
