import { useEffect, useRef, useState, type FormEvent } from 'react';
import { authorizedJson, type Identity } from './auth';

type Envelope<T> = { data: T };
type Listing = { id: string; make: string; model: string; year: number; mileage_km: number | null; transmission: string | null; fuel_type: string | null; asking_price_centavos: number; location: string; description: string; tag_ids: string[]; seller_name: string; has_photo: boolean; photo_count: number; status?: 'active' | 'withdrawn' };
type SellerTag = { id: string; label: string };
type PriceContext = { make: string; model_family: string; year_min: number; year_max: number; listing_count: number; as_of: string | null; dataset_version: string | null; suppressed: boolean; median_centavos: number | null; min_centavos: number | null; max_centavos: number | null };
type Conversation = { id: string; listing_id: string; make: string; model: string; year: number; other_name: string };
type Message = { id: string; sender_id: string; body: string; created_at: string };
type Thread = { conversation: Conversation; messages: Message[] };
const pesos = (centavos: number) => new Intl.NumberFormat('en-PH', { style: 'currency', currency: 'PHP', maximumFractionDigits: 0 }).format(centavos / 100);
const vehicleLabel = (value: string | null) => value ? value.toUpperCase() === 'CVT' ? 'CVT' : value[0].toUpperCase() + value.slice(1) : 'Not provided';

async function compactPhoto(file: File): Promise<File> {
  const image = await createImageBitmap(file);
  try {
    for (const maxSide of [1600, 1200, 900]) {
      const scale = Math.min(1, maxSide / Math.max(image.width, image.height));
      const canvas = document.createElement('canvas');
      canvas.width = Math.round(image.width * scale);
      canvas.height = Math.round(image.height * scale);
      const context = canvas.getContext('2d');
      if (!context) throw new Error('Could not prepare the car photo.');
      context.fillStyle = '#fff';
      context.fillRect(0, 0, canvas.width, canvas.height);
      context.drawImage(image, 0, 0, canvas.width, canvas.height);
      for (const quality of [0.82, 0.65, 0.5]) {
        const blob = await new Promise<Blob | null>((resolve) => canvas.toBlob(resolve, 'image/jpeg', quality));
        if (blob && blob.size <= 650_000) return new File([blob], file.name.replace(/\.[^.]+$/, '') + '.jpg', { type: 'image/jpeg' });
      }
    }
    throw new Error('This photo could not be reduced for upload. Choose a smaller image.');
  } finally { image.close(); }
}

function PhotoGallery({ listing, large = false }: { listing: Listing; large?: boolean }) {
  const [index, setIndex] = useState(0);
  if (!listing.has_photo) return <div className="photo-missing">Photo unavailable</div>;
  const count = Math.max(1, listing.photo_count);
  const shown = Math.min(index, count - 1);
  return <div className={large ? 'market-gallery detail-gallery' : 'market-gallery'}>
    <img className="market-photo" src={`/api/v1/marketplace/listings/${listing.id}/photo?index=${shown}`} alt={`${listing.year} ${listing.make} ${listing.model} seller photo ${shown + 1} of ${count}`} width="640" height="400" loading="lazy" />
    {count > 1 && <div className="gallery-controls"><button type="button" onClick={() => setIndex((shown + count - 1) % count)} aria-label={`Previous photo of ${listing.year} ${listing.make} ${listing.model}`}>‹</button><span aria-live="polite">{shown + 1} / {count}</span><button type="button" onClick={() => setIndex((shown + 1) % count)} aria-label={`Next photo of ${listing.year} ${listing.make} ${listing.model}`}>›</button></div>}
  </div>;
}

const buyerChecks = [
  'Ask to see the original OR/CR and confirm the seller can explain the ownership documents.',
  'Compare the engine and chassis numbers on the car with the documents.',
  'Request service records and ask about repairs, flooding, and accidents.',
  'Inspect the car in person and take a test drive with the seller’s permission.',
  'Arrange an independent mechanic inspection before paying.',
];

function BuyerChecklist() {
  return <fieldset className="buyer-checklist"><legend>Before you pay</legend><p>Use these reminders during your own inspection. Checking a box does not verify the car.</p>{buyerChecks.map((item) => <label key={item}><input type="checkbox" />{item}</label>)}</fieldset>;
}

export default function Marketplace({ identity, onSignIn }: { identity: Identity | null; onSignIn: () => void }) {
  const [listings, setListings] = useState<Listing[]>([]);
  const [tags, setTags] = useState<SellerTag[]>([]);
  const [filterQuery, setFilterQuery] = useState('');
  const [myListings, setMyListings] = useState<Listing[]>([]);
  const [detailId, setDetailId] = useState<string | null>(() => new URLSearchParams(location.search).get('listing'));
  const [selected, setSelected] = useState<Listing | null>(null);
  const [priceContext, setPriceContext] = useState<PriceContext | null>(null);
  const [contextError, setContextError] = useState(false);
  const [detailError, setDetailError] = useState('');
  const [editing, setEditing] = useState<Listing | null>(null);
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [thread, setThread] = useState<Thread | null>(null);
  const [view, setView] = useState<'browse' | 'detail' | 'sell' | 'mine' | 'messages'>(() => new URLSearchParams(location.search).has('listing') ? 'detail' : 'browse');
  const [contact, setContact] = useState<Listing | null>(null);
  const [body, setBody] = useState('');
  const [reply, setReply] = useState('');
  const [status, setStatus] = useState('');
  const [busy, setBusy] = useState(false);
  const contactDialog = useRef<HTMLDialogElement>(null);
  const detailHeading = useRef<HTMLHeadingElement>(null);
  const detailBack = useRef<HTMLButtonElement>(null);
  const detailOpenerId = useRef<string | null>(null);

  async function loadListings(query = filterQuery) {
    const response = await fetch(`/api/v1/marketplace/listings${query ? `?${query}` : ''}`);
    if (!response.ok) throw new Error('Marketplace listings are unavailable.');
    const result = await response.json() as Envelope<Listing[]>;
    setListings(result.data);
  }
  async function loadConversations() {
    const result = await authorizedJson<Envelope<Conversation[]>>('/api/v1/me/conversations');
    setConversations(result.data);
  }
  async function loadMyListings() {
    const result = await authorizedJson<Envelope<Listing[]>>('/api/v1/me/listings');
    setMyListings(result.data);
  }
  async function uploadPhotos(id: string, files: File[]) {
    const data = new FormData();
    for (const file of files) data.append('photos', await compactPhoto(file));
    await authorizedJson(`/api/v1/marketplace/listings/${id}/photos`, { method: 'POST', body: data });
  }
  async function openThread(id: string) {
    try {
      const result = await authorizedJson<Envelope<Thread>>(`/api/v1/me/conversations/${id}/messages`);
      setThread(result.data);
      setView('messages');
    } catch (cause) { setStatus(cause instanceof Error ? cause.message : 'Could not open messages.'); }
  }

  useEffect(() => {
    void loadListings().catch(() => setStatus('Marketplace listings are unavailable.'));
    void fetch('/api/v1/marketplace/tags').then((response) => response.json()).then((result: Envelope<SellerTag[]>) => setTags(result.data)).catch(() => setStatus('Seller tags are unavailable.'));
  }, []);
  useEffect(() => {
    const syncDetail = () => {
      const id = new URLSearchParams(location.search).get('listing');
      setDetailId(id);
      setView(id ? 'detail' : 'browse');
    };
    window.addEventListener('popstate', syncDetail);
    return () => window.removeEventListener('popstate', syncDetail);
  }, []);
  useEffect(() => {
    if (!detailId) { setSelected(null); setPriceContext(null); return; }
    const controller = new AbortController();
    setSelected(null); setPriceContext(null); setDetailError(''); setContextError(false);
    fetch(`/api/v1/marketplace/listings/${encodeURIComponent(detailId)}`, { signal: controller.signal })
      .then((response) => { if (!response.ok) throw new Error('This listing is unavailable.'); return response.json() as Promise<Envelope<Listing>>; })
      .then((result) => setSelected(result.data))
      .catch((cause) => { if (cause.name !== 'AbortError') setDetailError('This listing is unavailable.'); });
    fetch(`/api/v1/marketplace/listings/${encodeURIComponent(detailId)}/price-context`, { signal: controller.signal })
      .then((response) => { if (!response.ok) throw new Error('Price comparison unavailable'); return response.json() as Promise<Envelope<PriceContext>>; })
      .then((result) => setPriceContext(result.data))
      .catch((cause) => { if (cause.name !== 'AbortError') setContextError(true); });
    return () => controller.abort();
  }, [detailId]);
  useEffect(() => {
    if (view === 'detail' && selected) detailHeading.current?.focus();
    else if (view === 'detail' && detailError) detailBack.current?.focus();
    else if (view === 'browse' && detailOpenerId.current) document.getElementById(`listing-link-${detailOpenerId.current}`)?.focus();
  }, [view, selected, detailError]);
  useEffect(() => { if (contact && !contactDialog.current?.open) contactDialog.current?.showModal(); }, [contact]);
  useEffect(() => {
    if (identity?.profile) void loadConversations().catch(() => setStatus('Messages are unavailable.'));
    else { setConversations([]); setThread(null); }
  }, [identity?.id, identity?.profile?.role]);

  function openDetail(listing: Listing) {
    detailOpenerId.current = listing.id;
    const url = new URL(location.href);
    url.searchParams.set('listing', listing.id);
    history.pushState({ autoPresyoListing: listing.id }, '', url);
    setDetailId(listing.id);
    setView('detail');
    window.scrollTo(0, 0);
  }

  function closeDetail() {
    if (history.state?.autoPresyoListing === detailId) { history.back(); return; }
    const url = new URL(location.href);
    url.searchParams.delete('listing');
    history.replaceState(null, '', url);
    setDetailId(null);
    setView('browse');
  }

  async function postListing(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    const price = Number(data.get('price_php'));
    if (!Number.isSafeInteger(price) || price <= 0) { setStatus('Enter a valid whole-peso asking price.'); return; }
    const photos = data.getAll('photos').filter((item): item is File => item instanceof File && item.size > 0);
    if (photos.length > 5) { setStatus('Choose up to 5 photos.'); return; }
    if (photos.some((photo) => photo.size > 5 * 1024 * 1024)) { setStatus('Each photo must be smaller than 5 MB.'); return; }
    if (!editing && photos.length === 0) { setStatus('Choose at least one car photo.'); return; }
    setBusy(true); setStatus('');
    let createdId: string | null = null;
    let photoSaved = false;
    let detailsSaved = false;
    try {
      const payload = {
        make: data.get('make'), model: data.get('model'), year: Number(data.get('year')),
        mileage_km: Number(data.get('mileage_km')), transmission: data.get('transmission'), fuel_type: data.get('fuel_type'),
        asking_price_centavos: price * 100, location: data.get('location'), description: data.get('description'),
        tag_ids: data.getAll('tag_ids'),
      };
      if (editing) {
        await authorizedJson(`/api/v1/marketplace/listings/${editing.id}`, { method: 'PUT', body: JSON.stringify({ ...payload, status: data.get('status') }) });
        detailsSaved = true;
      } else {
        const result = await authorizedJson<Envelope<{ id: string }>>('/api/v1/marketplace/listings', { method: 'POST', body: JSON.stringify(payload) });
        createdId = result.data.id;
      }
      if (photos.length > 0) await uploadPhotos(editing?.id || createdId!, photos);
      photoSaved = true;
      form.reset();
      setEditing(null);
      await Promise.all([loadListings(), loadMyListings()]);
      setView('mine');
      setStatus(editing ? 'Listing updated.' : 'Your listing is live with its photos. Buyers can message you here.');
    } catch (cause) {
      if (createdId && !photoSaved) {
        setEditing(null);
        await Promise.all([loadListings(), loadMyListings()]).catch(() => {});
        setView('mine');
        setStatus('Listing was posted, but its photos could not be saved. Edit the listing to retry the upload.');
      } else if (editing && detailsSaved && !photoSaved) {
        await Promise.all([loadListings(), loadMyListings()]).catch(() => {});
        setStatus('Listing details were saved, but the photos could not be replaced. Retry the photo upload.');
      } else setStatus(cause instanceof Error ? cause.message : 'Could not save listing.');
    }
    finally { setBusy(false); }
  }

  async function contactSeller(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!contact) return;
    setBusy(true); setStatus('');
    try {
      const result = await authorizedJson<Envelope<{ conversation_id: string }>>(`/api/v1/marketplace/listings/${contact.id}/contact`, { method: 'POST', body: JSON.stringify({ body }) });
      contactDialog.current?.close(); setBody('');
      await loadConversations();
      await openThread(result.data.conversation_id);
      setStatus('Message sent to the seller.');
    } catch (cause) { setStatus(cause instanceof Error ? cause.message : 'Could not send message.'); }
    finally { setBusy(false); }
  }

  async function sendReply(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!thread) return;
    setBusy(true); setStatus('');
    try {
      await authorizedJson(`/api/v1/me/conversations/${thread.conversation.id}/messages`, { method: 'POST', body: JSON.stringify({ body: reply }) });
      setReply('');
      await openThread(thread.conversation.id);
      await loadConversations();
      setStatus('Message sent.');
    } catch (cause) { setStatus(cause instanceof Error ? cause.message : 'Could not send message.'); }
    finally { setBusy(false); }
  }

  const role = identity?.profile?.role;
  return <main className="marketplace" id="marketplace">
    <div className="marketplace-head"><div><p className="eyebrow">AUTO PRESYO MARKETPLACE</p><h1>Buy and sell used cars</h1><p>Contact sellers inside Auto Presyo. Messages are visible only to the buyer and seller.</p></div><div className="marketplace-actions"><button type="button" aria-current={view === 'browse' ? 'page' : undefined} onClick={() => setView('browse')}>Browse cars</button>{role === 'seller' && <><button type="button" aria-current={view === 'sell' ? 'page' : undefined} onClick={() => { setEditing(null); setView('sell'); }}>Post a car</button><button type="button" aria-current={view === 'mine' ? 'page' : undefined} onClick={() => { setView('mine'); void loadMyListings(); }}>My cars</button></>}{identity && <button type="button" aria-current={view === 'messages' ? 'page' : undefined} onClick={() => { setView('messages'); void loadConversations(); }}>Messages</button>}</div></div>
    {status && <p className="market-status" role="status">{status}</p>}
    {view === 'browse' && <section aria-labelledby="cars-for-sale">
      <h2 id="cars-for-sale">Cars for sale</h2>
      <p className="market-note">These are posted by Auto Presyo sellers. The 51 research listings in Market data have no verified seller account here.</p>
      <form className="market-filters" onSubmit={(event) => {
        event.preventDefault();
        const query = new URLSearchParams();
        for (const [key, value] of new FormData(event.currentTarget)) if (typeof value === 'string' && value) query.set(key, value);
        setFilterQuery(query.toString());
        void loadListings(query.toString()).catch(() => setStatus('Marketplace listings are unavailable.'));
      }}>
        <label>Seller tag<select name="tag_id"><option value="">All tags</option>{tags.map((tag) => <option key={tag.id} value={tag.id}>{tag.label}</option>)}</select></label>
        <label>Transmission<select name="transmission"><option value="">Any</option><option value="automatic">Automatic</option><option value="manual">Manual</option><option value="cvt">CVT</option><option value="other">Other</option></select></label>
        <label>Fuel type<select name="fuel_type"><option value="">Any</option><option value="gasoline">Gasoline</option><option value="diesel">Diesel</option><option value="hybrid">Hybrid</option><option value="electric">Electric</option><option value="other">Other</option></select></label>
        <label>Maximum mileage (km)<input name="max_mileage_km" type="number" min="0" max="1000000" step="1" placeholder="Any" /></label>
        <button type="submit">Apply filters</button><button type="reset" className="secondary" onClick={() => { setFilterQuery(''); void loadListings('').catch(() => setStatus('Marketplace listings are unavailable.')); }}>Clear</button>
      </form>
      {listings.length ? <div className="grid">{listings.map((listing) => <article className="card market-card" key={listing.id}>
        <PhotoGallery listing={listing} />
        <div className="card-body"><h3>{listing.year} {listing.make} {listing.model}</h3><strong>{pesos(listing.asking_price_centavos)}</strong><p>{listing.location} · Seller: {listing.seller_name}</p><p>{listing.mileage_km === null ? 'Mileage not provided' : `${listing.mileage_km.toLocaleString('en-PH')} km`} · {vehicleLabel(listing.transmission)} · {vehicleLabel(listing.fuel_type)}</p><p>{listing.description}</p>
          {listing.tag_ids?.length > 0 && <div className="seller-claims"><span>Seller reports</span><ul>{listing.tag_ids.map((id) => <li key={id}>{tags.find((tag) => tag.id === id)?.label || id}</li>)}</ul></div>}
          <a id={`listing-link-${listing.id}`} className="market-detail-link" href={`?listing=${listing.id}`} onClick={(event) => { if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return; event.preventDefault(); openDetail(listing); }}>View car details</a>
          {role === 'buyer' ? <button type="button" onClick={() => { setContact(listing); setBody(''); setStatus(''); }}>Contact seller</button> : !identity ? <button type="button" onClick={onSignIn}>Sign in to contact seller</button> : null}
        </div>
      </article>)}</div> : <p className="market-empty">{filterQuery ? 'No cars match these filters.' : 'No seller listings yet. Sellers can sign in and post the first car.'}</p>}
    </section>}
    {view === 'detail' && <section className="market-detail-page" aria-label="Car details">
      <button className="market-back" ref={detailBack} type="button" onClick={closeDetail}>← Back to cars for sale</button>
      {detailError ? <p className="market-empty" role="status">{detailError}</p> : !selected ? <p role="status">Loading car details…</p> : <>
        <div className="market-detail-main"><PhotoGallery listing={selected} large /><div className="market-detail-summary">
          <p className="eyebrow">SELLER LISTING</p><h1 id="market-detail-title" tabIndex={-1} ref={detailHeading}>{selected.year} {selected.make} {selected.model}</h1>
          <strong className="detail-price">{pesos(selected.asking_price_centavos)}</strong><p>Seller asking price · {selected.location}</p>
          <dl><div><dt>Mileage</dt><dd>{selected.mileage_km === null ? 'Not provided' : `${selected.mileage_km.toLocaleString('en-PH')} km`}</dd></div><div><dt>Transmission</dt><dd>{vehicleLabel(selected.transmission)}</dd></div><div><dt>Fuel type</dt><dd>{vehicleLabel(selected.fuel_type)}</dd></div><div><dt>Seller</dt><dd>{selected.seller_name}</dd></div></dl>
          <h2>About this car</h2><p className="market-description">{selected.description}</p>
          {selected.tag_ids?.length > 0 && <div className="seller-claims"><span>Seller reports · these claims have not been inspected by Auto Presyo</span><ul>{selected.tag_ids.map((id) => <li key={id}>{tags.find((tag) => tag.id === id)?.label || id}</li>)}</ul></div>}
          {role === 'buyer' ? <button className="market-contact" type="button" onClick={() => { setContact(selected); setBody(''); setStatus(''); }}>Contact seller</button> : !identity ? <button className="market-contact" type="button" onClick={onSignIn}>Sign in to contact seller</button> : null}
        </div></div>
        <div className="market-detail-lower"><section className="price-context" aria-labelledby="price-context-title"><h2 id="price-context-title">Compare asking prices</h2>
          {contextError ? <p>Research price comparison is unavailable right now.</p> : !priceContext ? <p>Loading research prices…</p> : !priceContext.dataset_version ? <p>No local research snapshot is installed, so there is no comparison yet.</p> : <>
            <p>{priceContext.listing_count} research {priceContext.listing_count === 1 ? 'listing' : 'listings'} matched {priceContext.make} {priceContext.model_family} across model years {priceContext.year_min}–{priceContext.year_max}{priceContext.as_of ? `, observed ${priceContext.as_of}` : ''}.</p>
            {priceContext.suppressed ? <p>Price figures appear when at least 10 research listings match.</p> : <><strong className="price-context-median">{pesos(priceContext.median_centavos!)}</strong><p>Median asking price · observed range {pesos(priceContext.min_centavos!)}–{pesos(priceContext.max_centavos!)}</p></>}
            <p className="price-context-caveat">These are advertised asking prices, not completed sales or a valuation of this car. Trims, mileage, condition, and location can differ.</p>
          </>}
        </section><BuyerChecklist /></div>
      </>}
    </section>}
    {view === 'mine' && role === 'seller' && <section aria-labelledby="my-cars-title"><h2 id="my-cars-title">My cars</h2>{myListings.length ? <div className="my-cars">{myListings.map((listing) => <article key={listing.id}><div><h3>{listing.year} {listing.make} {listing.model}</h3><p>{pesos(listing.asking_price_centavos)} · {listing.status} · {listing.photo_count} {listing.photo_count === 1 ? 'photo' : 'photos'}</p></div><button type="button" onClick={() => { setEditing(listing); setView('sell'); setStatus(''); }}>Edit listing</button></article>)}</div> : <p className="market-empty">You have not posted a car yet.</p>}</section>}
    {view === 'sell' && role === 'seller' && <section className="market-form-panel" aria-labelledby="post-car-title"><h2 id="post-car-title">{editing ? 'Edit your car' : 'Post a car'}</h2><p>Describe your own car accurately. Buyers can send you private messages after posting.</p><form key={editing?.id || 'new'} method="post" onSubmit={(event) => void postListing(event)} className="market-form" aria-labelledby="post-car-title">
      <label>Make<input name="make" required minLength={2} maxLength={80} defaultValue={editing?.make} /></label>
      <label>Model<input name="model" required maxLength={120} defaultValue={editing?.model} /></label>
      <label>Year<input name="year" type="number" min={1900} max={2100} required defaultValue={editing?.year} /></label>
      <label>Mileage (km)<input name="mileage_km" type="number" min={0} max={1000000} step={1} required defaultValue={editing?.mileage_km ?? undefined} /></label>
      <label>Transmission<select name="transmission" required defaultValue={editing?.transmission ?? ''}><option value="" disabled>Choose transmission</option><option value="automatic">Automatic</option><option value="manual">Manual</option><option value="cvt">CVT</option><option value="other">Other</option></select></label>
      <label>Fuel type<select name="fuel_type" required defaultValue={editing?.fuel_type ?? ''}><option value="" disabled>Choose fuel type</option><option value="gasoline">Gasoline</option><option value="diesel">Diesel</option><option value="hybrid">Hybrid</option><option value="electric">Electric</option><option value="other">Other</option></select></label>
      <label>Asking price (PHP)<input name="price_php" type="number" min={1} max={1000000000} step={1} required defaultValue={editing ? editing.asking_price_centavos / 100 : undefined} /></label>
      <label>Location<input name="location" required minLength={2} maxLength={120} defaultValue={editing?.location} /></label>
      {editing && <label>Status<select name="status" defaultValue={editing.status || 'active'}><option value="active">Active</option><option value="withdrawn">Withdrawn</option></select></label>}
      <label className="wide">Description<textarea name="description" required minLength={10} maxLength={2000} rows={5} defaultValue={editing?.description} /></label>
      <fieldset className="seller-tags"><legend>Common seller tags</legend><p>Select only claims you can personally confirm. Buyers see these as your statements, not inspection results.</p><div className="seller-tag-options">{tags.map((tag) => <label key={tag.id}><input type="checkbox" name="tag_ids" value={tag.id} defaultChecked={editing?.tag_ids?.includes(tag.id)} />{tag.label}</label>)}</div></fieldset>
        <label className="wide">Car photos {editing?.has_photo && `(currently ${editing.photo_count})`}<input name="photos" type="file" accept="image/jpeg,image/png,image/webp" multiple required={!editing?.has_photo} /><span className="field-help">Choose 1–5 JPEG, PNG, or WebP photos, each up to 5 MB. The first is the cover. On edit, selecting photos replaces the current gallery; leave empty to keep it. Photos are reduced for upload and metadata is removed.</span></label>
      <button type="submit" disabled={busy}>{busy ? 'Saving…' : editing ? 'Save changes' : 'Post car'}</button>{editing && <button className="secondary" type="button" onClick={() => { setEditing(null); setView('mine'); }}>Cancel</button>}</form></section>}
    {view === 'messages' && identity && <section aria-labelledby="messages-title"><h2 id="messages-title">Messages</h2><div className="inbox"><div className="inbox-list">{conversations.length ? conversations.map((item) => <button type="button" key={item.id} aria-current={thread?.conversation.id === item.id ? 'true' : undefined} onClick={() => void openThread(item.id)}><strong>{item.year} {item.make} {item.model}</strong><span>{item.other_name}</span></button>) : <p>No conversations yet.</p>}</div><div className="thread">{thread ? <><h3>{thread.conversation.year} {thread.conversation.make} {thread.conversation.model}</h3><p>Conversation with {thread.conversation.other_name}</p><ol className="message-list">{thread.messages.map((message) => <li key={message.id} className={message.sender_id === identity.id ? 'own' : ''}><span>{message.sender_id === identity.id ? 'You' : thread.conversation.other_name}</span><p>{message.body}</p></li>)}</ol><form onSubmit={(event) => void sendReply(event)} method="post" className="message-form"><label>Reply<textarea name="reply" rows={3} maxLength={2000} required value={reply} onChange={(event) => setReply(event.target.value)} /></label><button type="submit" disabled={busy}>{busy ? 'Sending…' : 'Send reply'}</button></form></> : <p>Choose a conversation to read and reply.</p>}</div></div></section>}
    <dialog ref={contactDialog} onClose={() => setContact(null)} className="contact-dialog" aria-labelledby="contact-title">{contact && <form method="post" onSubmit={(event) => void contactSeller(event)} className="contact-panel"><div className="dialog-top"><h2 id="contact-title">Contact {contact.seller_name}</h2><button type="button" onClick={() => contactDialog.current?.close()}>Close ×</button></div><p>About the {contact.year} {contact.make} {contact.model}</p><label>Your message<textarea name="message" rows={5} minLength={1} maxLength={2000} required value={body} onChange={(event) => setBody(event.target.value)} placeholder="Is this car still available?" /></label><button type="submit" disabled={busy}>{busy ? 'Sending…' : 'Send message'}</button></form>}</dialog>
  </main>;
}
