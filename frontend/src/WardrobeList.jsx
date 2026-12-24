import { useEffect, useState } from 'react'
import { startRequest } from './classification'
import { cardDetails, filterGarments, getWardrobe, ownershipFilters } from './wardrobeData'
import wardrobe from './wardrobe.svg'

import GarmentDialog, { GarmentImage } from './GarmentDialog'

function GarmentCard({ record, open }) {
  const { title, price, attributes } = cardDetails(record)
  const owned = record.ownership_status === 'owned'
  return <article className="flex min-w-0 flex-col overflow-hidden rounded-3xl border border-line bg-white/70">
    <GarmentImage record={record} title={title} />
    <div className="p-5 wrap-anywhere">
      <span className={'inline-block rounded-full px-3 py-1 text-sm font-medium ' +
        (owned ? 'bg-[#e4f2e9] text-[#24543c]' : 'bg-[#f4e7eb] text-plum')}>
        {owned ? 'Owned' : 'Considering purchase'}
      </span>
      <h2 className="mt-3 font-serif text-2xl font-semibold">{title}</h2>
      {price && <p className="mt-1 font-semibold text-plum">{price}</p>}
      {attributes.length > 0 && <dl className="mt-3 space-y-1 border-t border-line pt-3 text-sm">
        {attributes.map(([label, value]) => <div className="flex justify-between gap-3" key={label}>
          <dt className="shrink-0 text-muted">{label}</dt>
          <dd className="line-clamp-2 text-right">{value}</dd>
        </div>)}
      </dl>}
    </div>
    <div className="mt-auto flex flex-wrap justify-between gap-x-3 border-t border-line px-5 py-1 text-sm font-semibold text-plum">
      {[['view', 'View Details'], ['edit', 'Edit'], ['delete', 'Delete']].map(([action, label]) =>
        <button key={action} aria-label={label + ' · ' + title} aria-haspopup="dialog"
          className="min-h-11 hover:underline" onClick={() => open({ action, id: record.id })}>{label}</button>)}
    </div>
  </article>
}

export default function WardrobeList({ addRef, onAdd, onNotice }) {
  const [filter, setFilter] = useState('all')
  const [dialog, setDialog] = useState(null)
  const [result, setResult] = useState({})
  const [attempt, setAttempt] = useState(0)
  // The entry form replaces this list. Returning after a save mounts a fresh
  // request, and cleanup prevents a previous response from replacing it.
  useEffect(() => startRequest(getWardrobe, setResult), [attempt])
  const records = result.data
  const visible = records && filterGarments(records, filter)
  function refresh() {
    setResult({})
    setAttempt(value => value + 1)
  }
  function complete(message) {
    setDialog(null)
    onNotice(message)
    refresh()
    requestAnimationFrame(() => addRef.current?.focus())
  }
  const addButton = <button ref={addRef} className="action" onClick={onAdd}>
    Add Garment <span aria-hidden="true">+</span>
  </button>
  const filters = records && <div role="group" aria-label="Filter by ownership" className="my-5 flex flex-wrap gap-2">
    {ownershipFilters.map(([key, label]) =>
      <button key={key} aria-pressed={filter === key}
        className="rounded-full border border-line bg-white/60 px-4 py-3 text-sm font-semibold text-plum hover:border-plum aria-pressed:bg-plum aria-pressed:text-white"
        onClick={() => setFilter(key)}>{label} ({filterGarments(records, key).length})</button>)}
  </div>
  if (records?.length === 0) return <>{filters}<div className="mt-8 grid items-center gap-5 rounded-3xl border border-line bg-white/60 p-6 md:grid-cols-2 md:p-10">
    <div>
      <h2 className="font-serif text-3xl">Your wardrobe is empty</h2>
      <p className="my-5 text-muted">Start with a photo, a shopping screenshot or details you enter yourself.</p>
      {addButton}
    </div>
    <img src={wardrobe} alt="" className="mx-auto max-h-72" />
  </div></>

  return <>
    <div className="my-6 flex flex-wrap items-center justify-between gap-4">
      <p role="status" className="text-muted">{records ?
        `${visible.length} of ${records.length} garments · Newest first` :
        result.error ? 'Wardrobe unavailable' : 'Loading your wardrobe…'}</p>
      {addButton}
    </div>
    {result.error && <div role="alert" className="rounded-2xl border border-line bg-white/60 p-5">
      <p>{result.error}</p>
      <button className="py-3 font-semibold text-plum underline" onClick={refresh}>Retry</button>
    </div>}
    {filters}
    {visible?.length === 0 && <div className="rounded-3xl border border-line bg-white/60 p-6">
      <h2 className="font-serif text-2xl">{filter === 'owned' ? 'No owned garments yet' : 'No purchases under consideration'}</h2>
      <button className="mt-3 py-2 font-semibold text-plum underline" onClick={() => setFilter('all')}>Show all garments</button>
    </div>}
    {records && <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
      {visible.map(record => <GarmentCard open={setDialog} key={record.id} record={record} />)}
    </div>}
    {dialog && <GarmentDialog {...dialog} close={() => setDialog(null)} complete={complete} />}
  </>
}
