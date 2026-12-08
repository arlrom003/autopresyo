import { useEffect, useRef, useState, type FormEvent } from 'react';
import { authorizedJson, type Identity } from './auth';

type Envelope<T> = { data: T };
type Listing = { id: string; make: string; model: string; year: number; mileage_km: number | null; transmission: string | null; fuel_type: string | null; asking_price_centavos: number; location: string; description: string; tag_ids: string[]; seller_name: string; has_photo: boolean; photo_count: number; status?: 'active' | 'withdrawn' };
type SellerTag = { id: string; label: string };
type Conversation = { id: string; listing_id: string; make: string; model: string; year: number; other_name: string };
type Message = { id: string; sender_id: string; body: string; created_at: string };
type Thread = { conversation: Conversation; messages: Message[] };
const pesos = (centavos: number) => new Intl.NumberFormat('en-PH', { style: 'currency', currency: 'PHP', maximumFractionDigits: 0 }).format(centavos / 100);
const vehicleLabel = (value: string | null) => value ? value.toUpperCase() === 'CVT' ? 'CVT' : value[0].toUpperCase() + value.slice(1) : 'Not provided';

function PhotoGallery({ listing }: { listing: Listing }) {
  const [index, setIndex] = useState(0);
  if (!listing.has_photo) return <div className="photo-missing">Photo unavailable</div>;
  const count = Math.max(1, listing.photo_count);
  const shown = Math.min(index, count - 1);
  return <div className="market-gallery">
    <img className="market-photo" src={`/api/v1/marketplace/listings/${listing.id}/photo?index=${shown}`} alt={`${listing.year} ${listing.make} ${listing.model} seller photo ${shown + 1} of ${count}`} width="640" height="400" loading="lazy" />
    {count > 1 && <div className="gallery-controls"><button type="button" onClick={() => setIndex((shown + count - 1) % count)} aria-label={`Previous photo of ${listing.year} ${listing.make} ${listing.model}`}>‹</button><span aria-live="polite">{shown + 1} / {count}</span><button type="button" onClick={() => setIndex((shown + 1) % count)} aria-label={`Next photo of ${listing.year} ${listing.make} ${listing.model}`}>›</button></div>}
  </div>;
}

export default function Marketplace({ identity, onSignIn }: { identity: Identity | null; onSignIn: () => void }) {
  const [listings, setListings] = useState<Listing[]>([]);
  const [tags, setTags] = useState<SellerTag[]>([]);
  const [filterQuery, setFilterQuery] = useState('');
  const [myListings, setMyListings] = useState<Listing[]>([]);
  const [editing, setEditing] = useState<Listing | null>(null);
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [thread, setThread] = useState<Thread | null>(null);
  const [view, setView] = useState<'browse' | 'sell' | 'mine' | 'messages'>('browse');
  const [contact, setContact] = useState<Listing | null>(null);
  const [body, setBody] = useState('');
  const [reply, setReply] = useState('');
  const [status, setStatus] = useState('');
  const [busy, setBusy] = useState(false);
  const contactDialog = useRef<HTMLDialogElement>(null);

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
    files.forEach((file) => data.append('photos', file));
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
  useEffect(() => { if (contact && !contactDialog.current?.open) contactDialog.current?.showModal(); }, [contact]);
  useEffect(() => {
    if (identity?.profile) void loadConversations().catch(() => setStatus('Messages are unavailable.'));
    else { setConversations([]); setThread(null); }
  }, [identity?.id, identity?.profile?.role]);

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
          {role === 'buyer' ? <button type="button" onClick={() => { setContact(listing); setBody(''); setStatus(''); }}>Contact seller</button> : !identity ? <button type="button" onClick={onSignIn}>Sign in to contact seller</button> : null}
        </div>
      </article>)}</div> : <p className="market-empty">{filterQuery ? 'No cars match these filters.' : 'No seller listings yet. Sellers can sign in and post the first car.'}</p>}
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
      <label className="wide">Car photos {editing?.has_photo && `(currently ${editing.photo_count})`}<input name="photos" type="file" accept="image/jpeg,image/png,image/webp" multiple required={!editing?.has_photo} /><span className="field-help">Choose 1–5 JPEG, PNG, or WebP photos, each up to 5 MB. The first is the cover. On edit, selecting photos replaces the current gallery; leave empty to keep it. Photos are resized and metadata is removed.</span></label>
      <button type="submit" disabled={busy}>{busy ? 'Saving…' : editing ? 'Save changes' : 'Post car'}</button>{editing && <button className="secondary" type="button" onClick={() => { setEditing(null); setView('mine'); }}>Cancel</button>}</form></section>}
    {view === 'messages' && identity && <section aria-labelledby="messages-title"><h2 id="messages-title">Messages</h2><div className="inbox"><div className="inbox-list">{conversations.length ? conversations.map((item) => <button type="button" key={item.id} aria-current={thread?.conversation.id === item.id ? 'true' : undefined} onClick={() => void openThread(item.id)}><strong>{item.year} {item.make} {item.model}</strong><span>{item.other_name}</span></button>) : <p>No conversations yet.</p>}</div><div className="thread">{thread ? <><h3>{thread.conversation.year} {thread.conversation.make} {thread.conversation.model}</h3><p>Conversation with {thread.conversation.other_name}</p><ol className="message-list">{thread.messages.map((message) => <li key={message.id} className={message.sender_id === identity.id ? 'own' : ''}><span>{message.sender_id === identity.id ? 'You' : thread.conversation.other_name}</span><p>{message.body}</p></li>)}</ol><form onSubmit={(event) => void sendReply(event)} method="post" className="message-form"><label>Reply<textarea name="reply" rows={3} maxLength={2000} required value={reply} onChange={(event) => setReply(event.target.value)} /></label><button type="submit" disabled={busy}>{busy ? 'Sending…' : 'Send reply'}</button></form></> : <p>Choose a conversation to read and reply.</p>}</div></div></section>}
    <dialog ref={contactDialog} onClose={() => setContact(null)} className="contact-dialog" aria-labelledby="contact-title">{contact && <form method="post" onSubmit={(event) => void contactSeller(event)} className="contact-panel"><div className="dialog-top"><h2 id="contact-title">Contact {contact.seller_name}</h2><button type="button" onClick={() => contactDialog.current?.close()}>Close ×</button></div><p>About the {contact.year} {contact.make} {contact.model}</p><label>Your message<textarea name="message" rows={5} minLength={1} maxLength={2000} required value={body} onChange={(event) => setBody(event.target.value)} placeholder="Is this car still available?" /></label><button type="submit" disabled={busy}>{busy ? 'Sending…' : 'Send message'}</button></form>}</dialog>
  </main>;
}
