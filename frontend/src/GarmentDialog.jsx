import { useEffect, useRef, useState } from 'react'
import GarmentForm from './GarmentForm'
import { startRequest } from './classification'
import { optionalFields } from './garments'
import { cardDetails, deleteGarment, getGarment, imageUrl, MissingGarment } from './wardrobeData'

const headings = { view: 'Garment details', edit: 'Edit garment', delete: 'Delete garment?' }

export function GarmentImage({ record, title }) {
  const [failed, setFailed] = useState(false)
  const url = imageUrl(record)
  return <div className="flex h-56 flex-col items-center justify-center gap-3 bg-[#f8f0e9] text-muted">
    {url && !failed ?
      <img className="size-full object-contain" loading="lazy" src={url}
        alt={title} onError={() => setFailed(true)} /> :
      <>
        <svg aria-hidden="true" className="size-14 text-plum" viewBox="0 0 24 24"
          fill="none" stroke="currentColor" strokeWidth="1.2" strokeLinecap="round" strokeLinejoin="round">
          <path d="M9 7a3 3 0 1 1 3 3v2L2 18q-1 1 1 1h18q2 0 1-1l-10-6" />
        </svg>
        <span className="text-sm">{record.image_url ? 'Image unavailable' : 'No image added'}</span>
      </>}
  </div>
}

function Details({ record }) {
  const { title, price } = cardDetails(record)
  const values = [
    ['Category', title],
    ['Ownership', record.ownership_status === 'owned' ? 'Owned' : 'Considering purchase'],
    ['Entry method', { manual: 'Manual entry', photo: 'Clothing photo', screenshot: 'Shopping screenshot' }[record.entry_method]],
    ['Price', price],
    ...optionalFields.map(([key, label]) => [label, record[key]]),
    ['Added', new Date(record.created_at).toLocaleString('en-IN')],
    ['Last updated', new Date(record.updated_at).toLocaleString('en-IN')],
  ]
  return <div className="my-5 grid gap-5 sm:grid-cols-[1fr_1.5fr]">
    <GarmentImage record={record} title={title} />
    <dl className="divide-y divide-line text-sm">
      {values.map(([label, value]) => <div key={label} className="flex justify-between gap-3 py-2">
        <dt className="shrink-0 text-muted">{label}</dt>
        <dd className="text-right font-medium wrap-anywhere">{value || '—'}</dd>
      </div>)}
    </dl>
  </div>
}

function Actions({ action, record, busy, setBusy, close, complete, missing }) {
  const [category, setCategory] = useState(record.category)
  const [error, setError] = useState('')
  const deleting = useRef(false)
  const { title } = cardDetails(record)

  async function remove() {
    if (deleting.current) return
    deleting.current = true
    setBusy(true)
    setError('')
    try {
      await deleteGarment(record.id)
      complete('Deleted · ' + title)
    } catch (reason) {
      if (reason instanceof MissingGarment) return missing()
      setError(reason.message)
      deleting.current = false
      setBusy(false)
    }
  }

  if (action === 'view') return <>
    <Details record={record} />
    <button className="action" onClick={close}>Close</button>
  </>
  if (action === 'edit') return <fieldset disabled={busy} className="min-w-0">
    <GarmentForm record={record} category={category} onChoose={setCategory}
      saving={busy} setSaving={setBusy} onCancel={close} onMissing={missing}
      onSaved={updated => complete('Updated · ' + cardDetails(updated).title)} />
  </fieldset>
  return <>
    <p className="my-5 wrap-anywhere">Deleting <strong>{title}</strong> permanently removes the garment
      and any saved image attached to it. This cannot be undone.</p>
    {error && <p role="alert" className="mb-4 text-plum">{error}</p>}
    <div className="flex flex-wrap gap-4">
      <button className="py-3 text-plum underline" disabled={busy} onClick={close}>Cancel</button>
      <button className="action disabled:opacity-60" disabled={busy} onClick={remove}>
        {busy ? 'Deleting…' : 'Confirm Delete'}
      </button>
    </div>
  </>
}

export default function GarmentDialog({ action, id, close, complete }) {
  const dialog = useRef(null)
  const [result, setResult] = useState({})
  const [attempt, setAttempt] = useState(0)
  const [busy, setBusy] = useState(false)
  useEffect(() => {
    const element = dialog.current
    element.showModal()
    return () => element.close()
  }, [])
  useEffect(() => startRequest(async signal => {
    try {
      return await getGarment(id, signal)
    } catch (error) {
      if (error instanceof MissingGarment) return null
      throw error
    }
  }, setResult), [id, attempt])

  const missing = () => complete('This garment is no longer in your wardrobe.')
  return <dialog ref={dialog} aria-labelledby="garment-heading" className="m-auto max-h-[90dvh] w-[92%] max-w-3xl overflow-y-auto rounded-3xl bg-ivory p-5 text-inherit backdrop:bg-black/40 sm:p-8"
    onCancel={event => { event.preventDefault(); if (!busy) close() }}>
    <div className="flex items-center justify-between gap-3">
      <h2 id="garment-heading" className="font-serif text-3xl">{headings[action]}</h2>
      <button disabled={busy} aria-label="Close dialog" className="size-11 shrink-0 text-2xl text-plum" onClick={close}>×</button>
    </div>
    {result.error ? <div role="alert">
      <p className="my-4">{result.error}</p>
      <button className="action" onClick={() => { setResult({}); setAttempt(value => value + 1) }}>Retry</button>
    </div> : result.data === null ? <>
      <p role="status" className="my-4">This garment is no longer in your wardrobe.</p>
      <button className="action" onClick={missing}>Refresh wardrobe</button>
    </> : result.data ?
      <Actions action={action} record={result.data} busy={busy} setBusy={setBusy}
        close={close} complete={complete} missing={missing} /> :
      <p role="status" className="mt-4">Loading garment…</p>}
  </dialog>
}
