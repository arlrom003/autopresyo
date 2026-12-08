import { useEffect, useRef, useState, type FormEvent } from 'react';
import { createRoot } from 'react-dom/client';
import { authorizedJson, supabase, type Identity } from './auth';
import Marketplace from './marketplace';
import Prediction from './prediction';
import './styles.css';

type Photo = { url: string; alt: string };
type Vehicle = {
  id: string; make: string; model: string; year: number; asking_price_centavos: number;
  mileage_km: number | null; mileage_stated: string | null; transmission: string | null;
  fuel: string | null; location_stated: string | null; source_group: string;
  source_post_url: string | null; commerce_url: string | null; observed_on: string;
  claims: string[]; issues: string[]; tag_ids: string[]; quality_flags: string[];
  price_evidence: string | null; photo_path: string | null; photos: Photo[];
};
type Stats = { listing_count: number; suppressed: boolean; median_centavos: number | null;
  min_centavos: number | null; max_centavos: number | null; dataset_version: string | null };
type Envelope<T> = { data: T; meta?: { has_more: boolean; total: number } };
type Filters = { q: string; make: string; tag: string; sort: string };

const money = (centavos: number) => new Intl.NumberFormat('en-PH', { style: 'currency', currency: 'PHP', maximumFractionDigits: 0 }).format(centavos / 100);
const initial: Filters = { q: '', make: '', tag: '', sort: 'source_order' };

async function getJson<T>(path: string, signal?: AbortSignal): Promise<T> {
  const response = await fetch(path, { signal });
  if (!response.ok) throw new Error(`API returned ${response.status}`);
  return response.json() as Promise<T>;
}

async function withPrivatePhotos(cars: Vehicle[], signedIn: boolean): Promise<Vehicle[]> {
  if (!signedIn || !supabase) return cars;
  const paths = cars.map((car) => car.photo_path).filter((path): path is string => Boolean(path));
  if (!paths.length) return cars;
  const { data, error } = await supabase.storage.from('research-photos').createSignedUrls(paths, 3600);
  if (error || !data) return cars;
  const urls = new Map(paths.map((path, index) => [path, data[index]?.signedUrl]));
  return cars.map((car) => {
    const url = car.photo_path && urls.get(car.photo_path);
    return url ? { ...car, photos: [{ url, alt: 'Seller listing photo' }] } : car;
  });
}

function App() {
  const [catalog, setCatalog] = useState<{ make: string; model: string }[]>([]);
  const [tags, setTags] = useState<{ id: string; label: string }[]>([]);
  const [draft, setDraft] = useState<Filters>(initial);
  const [filters, setFilters] = useState<Filters>(initial);
  const [page, setPage] = useState(1);
  const [vehicles, setVehicles] = useState<Vehicle[]>([]);
  const [hasMore, setHasMore] = useState(false);
  const [stats, setStats] = useState<Stats | null>(null);
  const [selected, setSelected] = useState<Vehicle | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [authMode, setAuthMode] = useState<'sign-in' | 'sign-up'>('sign-in');
  const [authError, setAuthError] = useState('');
  const [authBusy, setAuthBusy] = useState(false);
  const [identity, setIdentity] = useState<Identity | null>(null);
  const [view, setView] = useState<'dashboard' | 'marketplace' | 'prediction'>(() => new URLSearchParams(location.search).has('listing') ? 'marketplace' : 'dashboard');
  const [accountType, setAccountType] = useState<'buyer' | 'seller'>('buyer');
  const [displayName, setDisplayName] = useState('');
  const dialog = useRef<HTMLDialogElement>(null);
  const authDialog = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    if (!supabase) return;
    let active = true;
    async function refreshIdentity() {
      const { data } = await supabase!.auth.getSession();
      if (!data.session) { if (active) setIdentity(null); return; }
      let result = await authorizedJson<Envelope<{ id: string; roles: string[]; profile: Identity['profile'] }>>('/api/v1/me');
      if (!result.data.profile) {
        const proposedRole = data.session.user.user_metadata?.marketplace_role;
        const proposedName = data.session.user.user_metadata?.display_name;
        if ((proposedRole === 'buyer' || proposedRole === 'seller') && typeof proposedName === 'string') {
          await authorizedJson('/api/v1/me/profile', { method: 'POST', body: JSON.stringify({ role: proposedRole, display_name: proposedName }) }).catch(() => {});
          result = await authorizedJson('/api/v1/me');
        }
      }
      if (active) setIdentity({ id: result.data.id, email: data.session.user.email || 'Signed in', roles: result.data.roles, profile: result.data.profile });
    }
    void refreshIdentity().catch(() => { if (active) setIdentity(null); });
    const { data: listener } = supabase.auth.onAuthStateChange(() => {
      // The callback runs while the SDK holds its session lock; defer the API request.
      setTimeout(() => { void refreshIdentity().catch(() => { if (active) setIdentity(null); }); }, 0);
    });
    return () => { active = false; listener.subscription.unsubscribe(); };
  }, []);

  async function submitAuth(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!supabase) return;
    setAuthBusy(true);
    setAuthError('');
    try {
      const result = authMode === 'sign-in'
        ? await supabase.auth.signInWithPassword({ email, password })
        : await supabase.auth.signUp({ email, password, options: { data: { marketplace_role: accountType, display_name: displayName.trim() } } });
      if (result.error) throw result.error;
      setPassword('');
      if (authMode === 'sign-up' && !result.data.session) {
        setAuthError('Check your email to confirm your account, then sign in.');
      } else {
        authDialog.current?.close();
      }
    } catch (cause) {
      setAuthError(cause instanceof Error ? cause.message : 'Could not complete sign-in.');
    } finally {
      setAuthBusy(false);
    }
  }

  async function createProfile(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setAuthBusy(true);
    setAuthError('');
    try {
      await authorizedJson('/api/v1/me/profile', { method: 'POST', body: JSON.stringify({ role: accountType, display_name: displayName.trim() }) });
      const result = await authorizedJson<Envelope<{ id: string; roles: string[]; profile: Identity['profile'] }>>('/api/v1/me');
      setIdentity((current) => current ? { ...current, profile: result.data.profile } : current);
    } catch (cause) {
      setAuthError(cause instanceof Error ? cause.message : 'Could not save account type.');
    } finally { setAuthBusy(false); }
  }

  useEffect(() => {
    const controller = new AbortController();
    getJson<Envelope<{ vehicles: { make: string; model: string }[]; tags: { id: string; label: string }[] }>>('/api/v1/catalog', controller.signal)
      .then((result) => { setCatalog(result.data.vehicles); setTags(result.data.tags); }).catch(() => {});
    return () => controller.abort();
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    const query = new URLSearchParams({ page: String(page), page_size: '20', sort: filters.sort });
    if (filters.q) query.set('q', filters.q);
    if (filters.make) query.set('make', filters.make);
    if (filters.tag) query.set('tag_ids', filters.tag);
    setLoading(true);
    setError('');
    Promise.all([
      getJson<Envelope<Vehicle[]>>(`/api/v1/vehicles?${query}`, controller.signal),
      getJson<Envelope<Stats>>(`/api/v1/statistics?${query}`, controller.signal),
    ]).then(async ([list, summary]) => {
      const cars = await withPrivatePhotos(list.data, Boolean(identity));
      if (controller.signal.aborted) return;
      setVehicles((current) => page === 1 ? cars : [...current, ...cars]);
      setHasMore(Boolean(list.meta?.has_more));
      setStats(summary.data);
    }).catch((cause) => {
      if (cause.name !== 'AbortError') setError('The API is unavailable. Start PostgreSQL, seed the dataset, and run the API.');
    }).finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [filters, page, identity]);

  useEffect(() => {
    const id = new URLSearchParams(location.search).get('car');
    if (!id) return;
    const controller = new AbortController();
    getJson<Envelope<Vehicle>>(`/api/v1/vehicles/${encodeURIComponent(id)}`, controller.signal)
      .then(async (result) => {
        const [car] = await withPrivatePhotos([result.data], Boolean(identity));
        if (!controller.signal.aborted) setSelected(car);
      }).catch(() => {});
    return () => controller.abort();
  }, [identity]);

  useEffect(() => {
    if (selected && !dialog.current?.open) dialog.current?.showModal();
  }, [selected]);

  function openCar(car: Vehicle) {
    setSelected(car);
    const url = new URL(location.href);
    url.searchParams.set('car', car.id);
    history.replaceState(null, '', url);
  }

  function closeCar() {
    setSelected(null);
    const url = new URL(location.href);
    url.searchParams.delete('car');
    history.replaceState(null, '', url);
  }

  function navigate(next: 'dashboard' | 'marketplace' | 'prediction') {
    const url = new URL(location.href);
    if (url.searchParams.has('listing')) {
      url.searchParams.delete('listing');
      history.replaceState(null, '', url);
      if (next === 'marketplace') window.dispatchEvent(new PopStateEvent('popstate'));
    }
    setView(next);
  }

  const makes = [...new Set(catalog.map((car) => car.make))];
  return <>
    <a className="skip" href="#listings">Skip to listings</a>
    <header className="topbar"><a className="brand" href="#top" onClick={() => navigate('dashboard')}>auto<span>presyo</span></a><nav aria-label="Main navigation"><button type="button" aria-current={view === 'dashboard' ? 'page' : undefined} onClick={() => navigate('dashboard')}>Market data</button><button type="button" aria-current={view === 'prediction' ? 'page' : undefined} onClick={() => navigate('prediction')}>Price estimate</button><button type="button" aria-current={view === 'marketplace' ? 'page' : undefined} onClick={() => navigate('marketplace')}>Buy & sell</button></nav><div className="account">{identity ? <><span>{identity.email} · {identity.profile?.role || 'Choose account type'}</span><button type="button" onClick={() => void supabase?.auth.signOut()}>Sign out</button></> : <button type="button" onClick={() => { setAuthMode('sign-in'); setAuthError(''); authDialog.current?.showModal(); }}>Sign in</button>}</div></header>
    {view === 'marketplace' ? <Marketplace identity={identity} onSignIn={() => { setAuthMode('sign-in'); setAuthError(''); authDialog.current?.showModal(); }} /> : view === 'prediction' ? <Prediction /> :
    <main id="top">
      <section className="hero" id="overview"><div><p className="eyebrow">PHILIPPINE ASKING-PRICE DASHBOARD</p><h1>Know the asking price.<br /><em>See the listing.</em></h1><p>Reviewed Philippine listings show source links and seller-reported details. Sign in to view their saved photos.</p></div><aside><strong>Academic dataset</strong><span>{stats?.dataset_version ? `${stats.listing_count} matching asking-price records in a small observed snapshot; not completed sales.` : 'The research dataset has not been loaded. Seller-owned cars remain available under Buy & sell.'}</span></aside></section>
      <section className="metrics" aria-label="Asking-price summary"><div><span>Matching listings</span><strong>{stats?.listing_count ?? '—'}</strong></div><div><span>Median asking price</span><strong>{stats && !stats.suppressed && stats.median_centavos !== null ? money(stats.median_centavos) : '—'}</strong></div><div><span>Observed price span</span><strong>{stats && !stats.suppressed && stats.min_centavos !== null && stats.max_centavos !== null ? `${money(stats.min_centavos)} – ${money(stats.max_centavos)}` : '—'}</strong></div></section>
      {stats?.suppressed && <p className="notice">Price summary is hidden when fewer than 10 cars match.</p>}
      <section id="listings" className="listings"><div className="section-heading"><div><p className="eyebrow">EXPLORE THE SAMPLE</p><h2>Find a car</h2></div><p>Condition details are seller claims, not inspection results.</p></div>
        <search><form aria-label="Search car listings" action="/" method="get" onSubmit={(event) => { event.preventDefault(); setPage(1); setFilters({ ...draft }); }}>
          <label>Search cars<input name="q" type="search" value={draft.q} onChange={(event) => setDraft({ ...draft, q: event.target.value })} placeholder="Fortuner, Vios, Cabanatuan…" /></label>
          <label>Make<select name="make" value={draft.make} onChange={(event) => setDraft({ ...draft, make: event.target.value })}><option value="">All makes</option>{makes.map((make) => <option key={make} value={make}>{make}</option>)}</select></label>
          <label>Seller-reported tag<select name="tag" value={draft.tag} onChange={(event) => setDraft({ ...draft, tag: event.target.value })}><option value="">Any tag</option>{tags.map((tag) => <option key={tag.id} value={tag.id}>{tag.label}</option>)}</select></label>
          <label>Sort by<select name="sort" value={draft.sort} onChange={(event) => setDraft({ ...draft, sort: event.target.value })}><option value="source_order">Source order</option><option value="newest">Newest year</option><option value="price_asc">Price: low to high</option><option value="price_desc">Price: high to low</option></select></label>
          <button type="submit">Search listings</button>
        </form></search>
        <p className="result-note" role="status">{error || (loading && page === 1 ? 'Loading listings…' : `${stats?.listing_count ?? 0} listings found`)}</p>
        {!loading && vehicles.length === 0 && <p className="market-empty">{stats?.dataset_version ? 'No cars match these filters.' : 'No research listings are installed.'}</p>}
        <div className="grid">{vehicles.map((car) => <article className="card" key={car.id}>
          {car.photos[0] ? <button className="photo-button" type="button" onClick={() => openCar(car)} aria-label={`View ${car.year} ${car.make} ${car.model}`}><img src={car.photos[0].url} alt={`${car.year} ${car.make} ${car.model} seller listing photo`} width="640" height="400" loading="lazy" /></button> : <div className="photo-missing">{car.photo_path && !identity ? 'Sign in to view photo' : 'Photo unavailable'}</div>}
          <div className="card-body"><h3>{car.year} {car.make} {car.model}</h3><strong>{money(car.asking_price_centavos)}</strong><p>{[car.transmission, car.fuel, car.mileage_km !== null ? `${car.mileage_km.toLocaleString()} km` : car.mileage_stated].filter(Boolean).join(' · ') || 'Specs not stated'}</p><p>{car.location_stated || 'Location not stated'}</p><button type="button" onClick={() => openCar(car)}>View car</button></div>
        </article>)}</div>
        {hasMore && <button className="load-more" type="button" onClick={() => setPage(page + 1)} disabled={loading}>{loading ? 'Loading…' : 'Show more cars'}</button>}
      </section>
    </main>}
    <dialog ref={dialog} onClose={closeCar} aria-labelledby="car-title"><form method="dialog" className="dialog-top"><span>Car details</span><button type="submit" autoFocus>Close ×</button></form>{selected && <div className="detail"><div className="detail-photo">{selected.photos[0] ? <img src={selected.photos[0].url} alt={`${selected.year} ${selected.make} ${selected.model} seller listing photo`} width="960" height="640" /> : <p>Photo unavailable</p>}</div><div className="detail-body"><h1 id="car-title">{selected.year} {selected.make} {selected.model}</h1><strong className="detail-price">{money(selected.asking_price_centavos)}</strong><p>Seller asking price</p><dl>{[['Mileage', selected.mileage_km !== null ? `${selected.mileage_km.toLocaleString()} km` : selected.mileage_stated || 'Not stated'], ['Fuel', selected.fuel || 'Not stated'], ['Transmission', selected.transmission || 'Not stated'], ['Location', selected.location_stated || 'Not stated']].map(([key, value]) => <div key={key}><dt>{key}</dt><dd>{value}</dd></div>)}</dl><h2>Seller reports</h2>{selected.claims.length ? <ul>{selected.claims.map((claim, i) => <li key={i}>{claim}</li>)}</ul> : <p>No condition details supplied.</p>}{selected.issues.length > 0 && <><h2>Reported issues</h2><ul>{selected.issues.map((issue, i) => <li key={i}>{issue}</li>)}</ul></>}{selected.quality_flags.includes('sold_at_observation_asking_price_only') && <p className="notice">Marked sold when observed. This is the displayed asking price, not a confirmed sale price.</p>}<p>Source: {selected.source_group}</p>{selected.price_evidence && <p>Price text: {selected.price_evidence}</p>}{(selected.source_post_url || selected.commerce_url) && <a className="source" href={selected.source_post_url || selected.commerce_url || '#'} target="_blank" rel="noopener noreferrer">Open original listing ↗</a>}</div></div>}</dialog>
    <dialog ref={authDialog} className="auth-dialog" aria-labelledby="auth-title"><div className="dialog-top"><span>Account</span><button type="button" onClick={() => authDialog.current?.close()}>Close ×</button></div><form onSubmit={(event) => void submitAuth(event)} className="auth-form" method="post"><h2 id="auth-title">{authMode === 'sign-in' ? 'Sign in' : 'Create an account'}</h2><p>{authMode === 'sign-in' ? 'Open your buyer or seller account.' : 'Choose how you will use Auto Presyo.'}</p>{authMode === 'sign-up' && <><label>Display name<input name="display_name" autoComplete="name" minLength={2} maxLength={80} required value={displayName} onChange={(event) => setDisplayName(event.target.value)} /></label><fieldset><legend>Account type</legend><label><input type="radio" name="account_type" value="buyer" checked={accountType === 'buyer'} onChange={() => setAccountType('buyer')} /> Buyer</label><label><input type="radio" name="account_type" value="seller" checked={accountType === 'seller'} onChange={() => setAccountType('seller')} /> Seller</label></fieldset></>}<label>Email<input type="email" name="email" autoComplete="email" required value={email} onChange={(event) => setEmail(event.target.value)} /></label><label>Password<input type="password" name="password" autoComplete={authMode === 'sign-in' ? 'current-password' : 'new-password'} minLength={6} required value={password} onChange={(event) => setPassword(event.target.value)} /></label>{authError && <p className="auth-message" role="status">{authError}</p>}<button type="submit" disabled={authBusy || !supabase}>{authBusy ? 'Please wait…' : authMode === 'sign-in' ? 'Sign in' : 'Create account'}</button><button className="auth-switch" type="button" onClick={() => { setAuthMode(authMode === 'sign-in' ? 'sign-up' : 'sign-in'); setAuthError(''); }}>{authMode === 'sign-in' ? 'Need an account? Create one' : 'Already have an account? Sign in'}</button>{!supabase && <p className="auth-message">Supabase Auth is not configured in this build.</p>}</form></dialog>
    {identity && !identity.profile && <section className="setup-card" aria-labelledby="setup-title"><form className="auth-form" method="post" onSubmit={(event) => void createProfile(event)}><h2 id="setup-title">Choose your account type</h2><p>Existing accounts need to choose how they will use the marketplace.</p><label>Display name<input name="display_name" autoComplete="name" minLength={2} maxLength={80} required value={displayName} onChange={(event) => setDisplayName(event.target.value)} /></label><fieldset><legend>Account type</legend><label><input type="radio" name="account_type" checked={accountType === 'buyer'} onChange={() => setAccountType('buyer')} /> Buyer</label><label><input type="radio" name="account_type" checked={accountType === 'seller'} onChange={() => setAccountType('seller')} /> Seller</label></fieldset>{authError && <p role="status" className="auth-message">{authError}</p>}<button type="submit" disabled={authBusy}>Save account type</button></form></section>}
    <footer>Auto Presyo · Reviewed snapshot: 8 December 2026</footer>
  </>;
}

createRoot(document.getElementById('root')!).render(<App />);
