import { useRef, useState } from 'react'
import { displayName, v1Labels } from './classification'
import { optionalFields, saveGarment } from './garments'
import { MissingGarment, updateGarment } from './wardrobeData'

export default function GarmentForm({ method, file, categories, category, onChoose, saving, setSaving,
  onSaved, onCancel, record, onMissing }) {
  const form = useRef(null)
  const pending = useRef(false)
  const [error, setError] = useState('')
  const labels = categories?.map(item => item.label) ?? v1Labels

  async function confirm() {
    if (pending.current || !form.current.reportValidity()) return
    const fields = Object.fromEntries(new FormData(form.current))
    pending.current = true
    setSaving(true)
    setError('')
    try {
      const saved = record ? await updateGarment(record, fields) : await saveGarment(fields, method, file)
      onSaved(saved)
    } catch (reason) {
      if (reason instanceof MissingGarment && onMissing) return onMissing()
      setError(reason.message)
      pending.current = false
      setSaving(false)
    }
  }

  return <form ref={form} onSubmit={event => event.preventDefault()} aria-busy={saving}
    onChange={() => setError('')}
    className={record ? 'mt-3' : 'mt-7 border-t border-line pt-6'}>
    {!record && <h3 className="font-serif text-2xl font-semibold">Review your garment</h3>}
    <p className="mt-1 text-muted">{record ? 'Clear an optional field to remove its value. Your image stays unchanged.' :
      'Choose a category and ownership before saving.'}</p>
    <div className="mt-5 grid gap-5 md:grid-cols-2">
      <div>
        <label className="font-semibold">Category
          <select className="garment-field" name="category" required value={category}
            onChange={event => onChoose(event.target.value)}>
            <option value="">Select a category</option>
            {labels.map(label => <option key={label} value={label}>{displayName(label)}</option>)}
            <option value="Other">Other</option>
          </select>
        </label>
        {category === 'Other' && <label className="mt-4 block font-semibold">Custom category
          <input className="garment-field" name="custom_category" required maxLength={200} defaultValue={record?.custom_category ?? ''}
            pattern=".*\S.*" title="Enter a category name" placeholder="e.g. Joggers" />
        </label>}
      </div>
      <fieldset>
        <legend className="font-semibold">Ownership</legend>
        <div className="mt-2 flex flex-wrap gap-x-5">
          {[['owned', 'I own this'], ['considering_purchase', 'Considering purchase']].map(([value, label]) =>
            <label key={value} className="flex min-h-11 cursor-pointer items-center gap-2">
              <input className="size-4 accent-plum" type="radio" required name="ownership_status" value={value}
                defaultChecked={record?.ownership_status === value} />
              {label}
            </label>)}
        </div>
      </fieldset>
    </div>
    <details open={Boolean(record)} className="my-6 rounded-2xl border border-line bg-ivory px-4">
      <summary className="cursor-pointer py-4 font-semibold text-plum">Additional details (optional)</summary>
      <p className="text-sm text-muted">Use details you know or can read on the product. Leave anything uncertain blank.</p>
      <div className="grid gap-4 py-5 sm:grid-cols-2 lg:grid-cols-3">
        {optionalFields.map(([key, label]) => <label key={key}>{label}
          <input className="garment-field" name={key} maxLength={200} defaultValue={record?.[key] ?? ''} />
        </label>)}
        <label>Price (₹)
          <input className="garment-field" name="price" inputMode="decimal" placeholder="e.g. 799.50"
            defaultValue={record?.price?.toFixed(2) ?? ''} />
        </label>
      </div>
    </details>
    {error && <p role="alert" className="mb-4 font-medium text-plum">{error}</p>}
    <div className="flex flex-wrap items-center gap-4">
      <button type="button" className="action" onClick={confirm}>
        {saving ? 'Saving…' : record ? 'Save Changes' : 'Confirm and Save'}
      </button>
      <button type="button" className="py-3 text-plum underline" onClick={onCancel}>Cancel</button>
    </div>
  </form>
}
