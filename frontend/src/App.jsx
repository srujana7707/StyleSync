import { useEffect, useRef, useState } from 'react'
import ConnectionStatus from './ConnectionStatus'
import Wardrobe from './Wardrobe'
import wardrobe from './wardrobe.svg'

const features = [
  {
    title: 'My Wardrobe',
    description: 'Try AI category suggestions with a garment photo or shopping screenshot.',
    href: '#wardrobe',
    icon: 'M12 9V7a2.5 2.5 0 1 0-2.5-2.5M12 9 2 16q-2 2 1 2h18q3 0 1-2Z',
  },
  {
    title: 'Outfit Recommendations',
    description: 'Discover combinations that work for your day.',
    detail: 'You’ll see outfits made from clothes you own, with an explanation of how each combination suits your occasion and preferences.',
    icon: 'M10 4Q11 12 18 13Q11 14 10 22Q9 14 2 13Q9 12 10 4ZM19 2Q19 5 22 6Q19 7 19 10Q18 7 15 6Q18 5 19 2Z',
  },
  {
    title: 'Style Profile',
    description: 'Define what feels comfortable and true to you.',
    detail: 'You’ll be able to share your preferred styles, fits, coverage and budget to guide your outfit suggestions.',
    icon: 'M16 7a4 4 0 1 1-8 0 4 4 0 1 1 8 0ZM4 21a8 7 0 0 1 16 0Z',
  },
]

function Icon({ path }) {
  return <svg aria-hidden="true" width="28" height="28" viewBox="0 0 24 24" fill="none"
    stroke="currentColor" strokeWidth="1.55" strokeLinecap="round" strokeLinejoin="round">
    <path d={path} />
  </svg>
}

function Header({ onSelect, inWardrobe }) {
  return (
    <header className="border-b border-line">
      <div className="wrap flex flex-wrap items-center justify-between gap-4 py-5">
        <a href="#home" className="flex items-center gap-2 font-serif text-3xl font-bold tracking-tight text-plum">
          <Icon path={features[0].icon + 'M19 2v6m-3-3h6'} /> StyleSync
        </a>
        <nav aria-label="Main" className="order-last mx-auto flex w-full max-w-[19rem] flex-wrap justify-center gap-x-6 gap-y-3 text-sm font-medium sm:max-w-none lg:order-none lg:mx-0 lg:w-auto">
          <a aria-current={inWardrobe ? undefined : 'page'} className="pb-1 hover:underline" href="#home">Home</a>
          <a aria-current={inWardrobe ? 'page' : undefined} className="pb-1 hover:underline" href="#wardrobe">My Wardrobe</a>
          {features.slice(1).map(feature => (
            <button key={feature.title} aria-haspopup="dialog" className="pb-1 hover:underline"
              onClick={() => onSelect(feature)}>{feature.title}</button>
          ))}
        </nav>
        <ConnectionStatus />
      </div>
    </header>
  )
}

function FeatureCard({ feature, onSelect }) {
  return (
    <article className="relative rounded-3xl border border-line bg-white/60 p-6">
      <div className="flex items-center justify-between gap-2 text-plum">
        <Icon path={feature.icon} />
        <span className="rounded-full bg-[#f4e7eb] px-3 py-1 text-xs font-medium">{feature.href ? 'AI suggestions' : 'Under development'}</span>
      </div>
      <h3 className="mt-5 font-serif text-[1.35rem] font-semibold leading-snug">
        {feature.href ? <a href={feature.href} className="after:absolute after:inset-0 hover:underline">
          {feature.title} <span aria-hidden="true">↗</span>
        </a> : <button aria-haspopup="dialog" className="text-left text-balance hover:underline" onClick={() => onSelect(feature)}>
          {feature.title}<span aria-hidden="true">&nbsp;↗</span>
        </button>}
      </h3>
      <p className="mt-2 text-muted">{feature.description}</p>

    </article>
  )
}

export default function App() {
  const dialog = useRef(null)
  const [selected, setSelected] = useState(features[1])
  const [inWardrobe, setInWardrobe] = useState(location.hash === '#wardrobe')
  useEffect(() => {
    function navigate() {
      setInWardrobe(location.hash === '#wardrobe')
    }
    window.addEventListener('hashchange', navigate)
    return () => window.removeEventListener('hashchange', navigate)
  }, [])
  function showFeature(feature) {
    setSelected(feature)
    dialog.current.showModal()
  }
  return (
    <div id="home">
      <Header onSelect={showFeature} inWardrobe={inWardrobe} />
      <main className="wrap">
        {inWardrobe ? <Wardrobe /> : <>
        <section className="grid items-center gap-4 py-10 md:grid-cols-2 lg:py-14">
          <div>
            <h1 className="font-serif text-[clamp(3rem,6.4vw,5.9rem)] leading-[1.03] tracking-[-0.05em]">
              Personal styling<br /><em className="text-plum">for everyone.</em>
            </h1>
            <p className="mt-6 max-w-sm text-xl leading-relaxed text-muted">Wear what you have. Discover what works. Feel confident.</p>
            <a href="#explore" className="action mt-8">Explore StyleSync <span aria-hidden="true">↓</span></a>
          </div>
          <img src={wardrobe} alt="" width="600" height="480" className="w-full" />
        </section>
        <section id="explore" className="border-t border-line pt-9 pb-16">
          <h2 className="mb-6 font-serif text-4xl tracking-tight">Explore StyleSync</h2>
          <div className="grid gap-5 lg:grid-cols-3">
            {features.map(feature => (
              <FeatureCard key={feature.title} feature={feature} onSelect={showFeature} />
            ))}
          </div>
        </section>
        </>}
      </main>
      <dialog ref={dialog} aria-label={selected.title} className="m-auto w-[90%] max-w-md rounded-3xl bg-ivory p-8 backdrop:bg-black/40">
        <p className="text-sm font-semibold text-plum">Under development</p>
        <h3 className="my-4 font-serif text-3xl">{selected.title}</h3>
        <p>{selected.detail}</p>
        <form method="dialog"><button className="action mt-6">Close</button></form>
      </dialog>
    </div>
  )
}
