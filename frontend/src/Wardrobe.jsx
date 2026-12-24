import { useEffect, useRef, useState } from 'react'
import { classify, displayName, getCategories, startRequest, validateImage } from './classification'
import GarmentForm from './GarmentForm'
import WardrobeList from './WardrobeList'

const methods = { photo: 'Clothing photo', screenshot: 'Shopping screenshot', manual: 'Manual entry' }

function Retry({ error, onRetry }) {
  return <div role="alert" className="mt-4 text-plum">
    <p>{error}</p>
    <button className="py-2 font-semibold underline" onClick={onRetry}>Retry</button>
  </div>
}

function Suggestions({ file, categories, category, onChoose }) {
  const [result, setResult] = useState({})
  const [attempt, setAttempt] = useState(0)
  useEffect(() => {
    return startRequest(signal => classify(file, categories, signal), setResult)
  }, [file, categories, attempt])

  if (result.error) return <Retry error={result.error} onRetry={() => {
    setResult({})
    setAttempt(value => value + 1)
  }} />
  if (!result.data) return <p role="status" className="mt-5">Looking for matching categories…</p>
  return <div aria-live="polite">
    <ol className="my-4 space-y-2">
      {result.data.map(({ class_id, label, score }) => (
        <li key={class_id}>
          <button aria-pressed={category === label} onClick={() => onChoose(label)}
            className="flex w-full justify-between gap-2 rounded-xl border border-transparent bg-[#f4e7eb] px-4 py-3 text-plum hover:border-plum aria-pressed:bg-plum aria-pressed:text-white">
            <strong>{displayName(label)}</strong>
            <span className="tabular-nums">{(score * 100).toFixed(2)}%</span>
          </button>
        </li>
      ))}
    </ol>
    <p className="text-sm leading-relaxed text-muted">AI suggestions can be wrong. Scores show how strongly the model favours each category. A score of 90% doesn’t mean a 90% chance of being correct.</p>
  </div>
}

function Preview({ file, categories, manual, category, onChoose }) {
  const [url, setUrl] = useState()
  const [failed, setFailed] = useState(false)
  useEffect(() => {
    const preview = URL.createObjectURL(file)
    setUrl(preview)
    return () => URL.revokeObjectURL(preview)
  }, [file])
  return <div className={manual ? 'mt-5' : 'mt-5 grid gap-6 md:grid-cols-2'}>
    {failed ? <p role="alert">Could not preview this file. Choose another image.</p> :
      <img className="h-52 w-full rounded-2xl bg-ivory object-contain md:h-80"
        src={url} alt="Selected garment" onError={() => setFailed(true)} />}
    {!manual && <section>
      <h3 className="font-serif text-2xl font-semibold">AI category suggestions</h3>
      <p className="mt-1 text-sm text-muted">Select a suggestion or choose any category below.</p>
      {categories && <Suggestions file={file} categories={categories} category={category} onChoose={onChoose} />}
    </section>}
  </div>
}

function Entry({ method, setMethod, onCancel, onSaved }) {
  const manual = method === 'manual'
  const [saving, setSaving] = useState(false)
  const [category, setCategory] = useState('')
  const picker = useRef(null)
  const [selection, setSelection] = useState({ id: 0 })
  const [error, setError] = useState('')
  const [categories, setCategories] = useState({})
  const [attempt, setAttempt] = useState(0)
  useEffect(() => startRequest(getCategories, setCategories), [attempt])

  function select(file) {
    setError('')
    try {
      if (file) validateImage(file)
      if (selection.file && !manual) setCategory('')
      // A new key discards the old preview and suggestions, even for the same file.
      setSelection(previous => ({ file, id: previous.id + 1 }))
    } catch (reason) {
      setError(reason.message)
    }
  }

  return <fieldset disabled={saving} className="mt-5 min-w-0">
    <div role="group" aria-label="Entry method" className="mb-5 flex flex-wrap gap-2">
      {Object.entries(methods).map(([key, label]) => <button key={key} aria-pressed={key === method}
        className="rounded-full border border-line px-4 py-3 text-sm font-semibold text-plum hover:border-plum aria-pressed:border-plum aria-pressed:bg-[#f4e7eb]"
        onClick={() => setMethod(key)}>{label}</button>)}
    </div>
    <p id="image-help" className="leading-relaxed text-muted">
      {manual ? 'An image is optional. Manual entry skips AI suggestions.' :
        method === 'screenshot' ? 'Choose a screenshot with one clearly visible target garment.' :
          'Choose a clear photo showing the whole garment.'}
      {' '}JPEG or PNG, up to 10 MiB and 25 megapixels.
      {!manual && ' The local classifier will suggest categories.'} Only Confirm and Save adds a garment.
    </p>
    <input hidden type="file" ref={picker} accept="image/jpeg,image/png" aria-label="Garment image"
      onChange={event => {
        const file = event.target.files[0]
        event.target.value = ''
        if (file) select(file)
      }} />
    <div className="mt-4 flex flex-wrap items-center gap-x-5 gap-y-2">
      <button className="action" aria-describedby="image-help" onClick={() => picker.current.click()}>
        {selection.file ? 'Replace image' : 'Choose image'}
      </button>
      {selection.file && <button className="py-3 font-semibold text-plum underline"
        onClick={() => select(null)}>Remove image</button>}
    </div>
    {error && <p role="alert" className="mt-3 text-plum">{error}</p>}
    {!manual && (categories.error ? <Retry error={categories.error} onRetry={() => {
      setCategories({})
      setAttempt(value => value + 1)
    }} /> : !categories.data && <p role="status" className="mt-4">Loading categories…</p>)}
    {selection.file && <Preview key={selection.id} file={selection.file} manual={manual}
      categories={categories.data} category={category} onChoose={setCategory} />}
    <GarmentForm method={method} file={selection.file} categories={categories.data}
      category={category} onChoose={setCategory} saving={saving} setSaving={setSaving}
      onSaved={onSaved} onCancel={onCancel} />
  </fieldset>
}

export default function Wardrobe() {
  const [success, setSuccess] = useState('')
  const [method, setMethod] = useState(null)
  const heading = useRef(null)
  const add = useRef(null)
  const formTitle = useRef(null)
  const adding = method !== null
  useEffect(() => {
    window.scrollTo(0, 0)
    heading.current.focus({ preventScroll: true })
  }, [])
  useEffect(() => {
    if (adding) formTitle.current.focus()
  }, [adding])

  function finish(saved) {
    setSuccess(saved ? 'Saved to My Wardrobe · ' + (saved.custom_category || displayName(saved.category)) : '')
    setMethod(null)
    requestAnimationFrame(() => add.current?.focus())
  }

  return <section className="py-8 md:py-12">
    <h1 ref={heading} tabIndex={-1} className="font-serif text-5xl tracking-tight focus:outline-none">My Wardrobe</h1>
    {success && <p role="status" className="mt-5 rounded-2xl bg-[#e4f2e9] p-4 font-semibold wrap-anywhere">
      {success}
    </p>}
    {method === null ?
      <WardrobeList addRef={add} onNotice={setSuccess} onAdd={() => { setSuccess(''); setMethod('photo') }} /> :
      <section className="mt-6 rounded-3xl border border-line bg-white/60 p-5 md:p-8">
        <h2 ref={formTitle} tabIndex={-1} className="font-serif text-3xl focus:outline-none">Add Garment</h2>
        <Entry method={method} setMethod={setMethod} onCancel={() => finish()} onSaved={finish} />
      </section>}
  </section>
}
