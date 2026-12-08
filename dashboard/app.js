const listingGrid = document.querySelector('#listing-grid');
const searchInput = document.querySelector('#search-input');
const makeFilter = document.querySelector('#make-filter');
const tagFilter = document.querySelector('#tag-filter');
const sortFilter = document.querySelector('#sort-filter');
const resultSummary = document.querySelector('#results-summary');
const emptyState = document.querySelector('#empty-state');
const suppressionNote = document.querySelector('#suppression-note');
const carDialog = document.querySelector('#car-dialog');
const carDialogContent = document.querySelector('#car-dialog-content');

const formatPhp = (centavos) => new Intl.NumberFormat('en-PH', {
  style: 'currency', currency: 'PHP', maximumFractionDigits: 0
}).format(centavos / 100);
const escapeHTML = (value) => String(value ?? '').replace(/[&<>"']/g, (character) => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
}[character]));

function listingCard(record, tagNames) {
  const heading = [record.year, record.make, record.model].filter(Boolean).join(' ');
  const mileage = record.mileage_km
    ? new Intl.NumberFormat('en-PH').format(record.mileage_km) + ' km'
    : (record.mileage_stated || 'Mileage not stated');
  const specs = [record.transmission, record.fuel, mileage].filter(Boolean);
  const claims = (record.seller_reported_claims || []).slice(0, 3);
  const issues = (record.seller_reported_issues || []).slice(0, 2);
  const photoPath = record.local_photo_path ? '../' + record.local_photo_path : '';
  const sourceUrl = record.source_post_url || record.commerce_url || '';
  const city = record.location_stated || 'Location not stated';
  const price = formatPhp(record.asking_price_centavos);
  const claimMarkup = claims.map((claim) => '<span class="claim-tag">' + escapeHTML(claim) + '</span>').join('');
  const issueMarkup = issues.map((issue) => '<span class="claim-tag issue-tag">' + escapeHTML(issue) + '</span>').join('');
  const imageMarkup = photoPath
    ? '<img class="listing-photo" src="' + escapeHTML(photoPath) + '" alt="' + escapeHTML('Seller listing photo for ' + heading) + '" loading="lazy" width="640" height="400">'
    : '<span class="photo-placeholder">Photo not available</span>';
  const sourceMarkup = sourceUrl
    ? '<a class="listing-source" href="' + escapeHTML(sourceUrl) + '" target="_blank" rel="noopener noreferrer">View source <span aria-hidden="true">↗</span></a>'
    : '<span class="listing-source" aria-disabled="true">Source link unavailable</span>';
  const scaleMarkup = (record.quality_flags || []).includes('user_authorized_price_scale_interpretation')
    ? '<div class="scale-note">Recorded as PHP350,000 at the user’s direction; source card displayed “PHP350”.</div>'
    : '';
  return '<article class="listing-card">' +
    '<div class="listing-photo-wrap"><button type="button" class="listing-photo-button" data-car-id="' + escapeHTML(record.id) + '" aria-label="View ' + escapeHTML(heading) + ' details">' + imageMarkup + '</button><span class="photo-label">Listing photo</span></div>' +
    '<div class="listing-body"><div class="listing-topline"><h3 class="listing-title">' +
    (record.year ? '<span class="listing-year">' + escapeHTML(record.year) + '</span>' : '') +
    escapeHTML([record.make, record.model].filter(Boolean).join(' ')) +
    '</h3><div class="listing-price">' + escapeHTML(price) + '<small>ASKING PRICE</small></div></div>' +
    '<div class="listing-specs">' + specs.map((spec) => '<span>' + escapeHTML(spec) + '</span>').join('') + '</div>' +
    '<p class="claim-label">Seller reports</p><div class="claim-list">' +
    (claimMarkup || '<span class="claim-empty">No condition details supplied</span>') + issueMarkup + '</div>' +
    scaleMarkup + '<div class="listing-footer"><span class="listing-location">' +
    escapeHTML(city) + '</span><button type="button" class="listing-view" data-car-id="' + escapeHTML(record.id) + '">View car</button>' + sourceMarkup + '</div><div class="source-details"><span>' +
    escapeHTML(record.source_group || 'Source group not stated') + '</span><span>Observed 08 Dec 2026</span></div></div></article>';
}

function detailList(values, emptyText) {
  return values.length
    ? '<ul>' + values.map((value) => '<li>' + escapeHTML(value) + '</li>').join('') + '</ul>'
    : '<p class="car-detail-empty">' + emptyText + '</p>';
}

function openCar(record, tagNames) {
  const heading = [record.year, record.make, record.model].filter(Boolean).join(' ');
  const photoPath = record.local_photo_path ? '../' + record.local_photo_path : '';
  const sourceUrl = record.source_post_url || record.commerce_url;
  const mileage = record.mileage_km
    ? new Intl.NumberFormat('en-PH').format(record.mileage_km) + ' km'
    : (record.mileage_stated || 'Not stated');
  const specs = [
    ['Year', record.year || 'Not stated'], ['Transmission', record.transmission || 'Not stated'],
    ['Fuel', record.fuel || 'Not stated'], ['Mileage', mileage],
    ['Location', record.location_stated || 'Not stated']
  ];
  const tags = (record.seller_reported_tag_ids || []).map((id) => (tagNames.get(id) || id).split(' / ')[0]);
  const flags = record.quality_flags || [];
  const notes = [
    flags.includes('sold_at_observation_asking_price_only')
      ? 'Marked sold when observed. This is the displayed asking price, not a confirmed sale price.' : '',
    flags.includes('user_authorized_price_scale_interpretation')
      ? 'Recorded as PHP350,000 at the project owner’s direction; the source card displayed PHP350.' : ''
  ].filter(Boolean);
  carDialogContent.innerHTML =
    '<div class="car-detail-layout"><div class="car-detail-media">' +
      (photoPath ? '<img src="' + escapeHTML(photoPath) + '" alt="Seller listing photo for ' + escapeHTML(heading) + '" width="960" height="640">' : '<div class="car-detail-no-photo">Photo not available</div>') +
      '<p>Saved listing photo · Observed ' + escapeHTML(record.observed_on || '08 Dec 2026') + '</p></div>' +
      '<div class="car-detail-main"><h1 id="car-dialog-title">' + escapeHTML(heading) + '</h1>' +
      '<p class="car-detail-price">' + escapeHTML(formatPhp(record.asking_price_centavos)) + '<span>Seller asking price</span></p>' +
      '<dl class="car-detail-specs">' + specs.map(([label, value]) => '<div><dt>' + label + '</dt><dd>' + escapeHTML(value) + '</dd></div>').join('') + '</dl>' +
      '<section><h2>Seller-reported details</h2>' + detailList(record.seller_reported_claims || [], 'No condition claims supplied.') + '</section>' +
      ((record.seller_reported_issues || []).length ? '<section><h2>Reported issues</h2>' + detailList(record.seller_reported_issues, '') + '</section>' : '') +
      (tags.length ? '<section><h2>Searchable tags</h2><div class="car-detail-tags">' + tags.map((tag) => '<span class="claim-tag">' + escapeHTML(tag) + '</span>').join('') + '</div></section>' : '') +
      notes.map((note) => '<p class="car-detail-note">' + escapeHTML(note) + '</p>').join('') +
      '<div class="car-detail-source"><span>Source: ' + escapeHTML(record.source_group || 'Facebook listing') + '</span>' +
      (record.source_price_evidence ? '<span>Price text: ' + escapeHTML(record.source_price_evidence) + '</span>' : '') +
      (sourceUrl ? '<a href="' + escapeHTML(sourceUrl) + '" target="_blank" rel="noopener noreferrer">Open original listing <span aria-hidden="true">↗</span></a>' : '<span>Original link unavailable</span>') +
      '</div></div></div>';
  carDialog.showModal();
  const url = new URL(window.location.href);
  url.searchParams.set('car', record.id);
  window.history.replaceState(null, '', url);
}

function median(values) {
  const ordered = [...values].sort((a, b) => a - b);
  const middle = Math.floor(ordered.length / 2);
  return ordered.length % 2 ? ordered[middle] : Math.round((ordered[middle - 1] + ordered[middle]) / 2);
}

function updateMetrics(rows) {
  if (rows.length < 10) {
    document.querySelector('#metric-count').textContent = rows.length;
    document.querySelector('#metric-median').textContent = '—';
    document.querySelector('#metric-range').textContent = '—';
    document.querySelector('#metric-photos').textContent = '—';
    suppressionNote.hidden = false;
    return;
  }
  const prices = rows.map((row) => row.asking_price_centavos).filter(Number.isFinite);
  const photos = rows.filter((row) => row.local_photo_path).length;
  document.querySelector('#metric-count').textContent = rows.length;
  document.querySelector('#metric-median').textContent = formatPhp(median(prices));
  document.querySelector('#metric-range').textContent = formatPhp(Math.min(...prices)) + ' – ' + formatPhp(Math.max(...prices));
  document.querySelector('#metric-photos').textContent = photos + '/' + rows.length;
  suppressionNote.hidden = true;
}

function render(records, tagNames) {
  const query = searchInput.value.trim().toLocaleLowerCase();
  const make = makeFilter.value;
  const tag = tagFilter.value;
  const sort = sortFilter.value;
  const visible = records.filter((record) => {
    const searchText = [record.make, record.model, record.year, record.location_stated, record.source_group,
      record.fuel, record.transmission, record.mileage_stated, ...(record.seller_reported_claims || []),
      ...(record.seller_reported_issues || [])].filter(Boolean).join(' ').toLocaleLowerCase();
    const tagMatchesSearch = (record.seller_reported_tag_ids || []).some((id) =>
      (tagNames.get(id) || '').toLocaleLowerCase().includes(query));
    return (!query || searchText.includes(query) || tagMatchesSearch) &&
      (!make || record.make === make) &&
      (!tag || (record.seller_reported_tag_ids || []).includes(tag));
  });
  if (sort === 'price-low') visible.sort((a, b) => a.asking_price_centavos - b.asking_price_centavos);
  if (sort === 'price-high') visible.sort((a, b) => b.asking_price_centavos - a.asking_price_centavos);
  if (sort === 'year-new') visible.sort((a, b) => (b.year || 0) - (a.year || 0));
  const url = new URL(window.location.href);
  for (const [key, value] of [['q', searchInput.value.trim()], ['make', make], ['tag', tag], ['sort', sort === 'source-order' ? '' : sort]]) {
    if (value) url.searchParams.set(key, value);
    else url.searchParams.delete(key);
  }
  window.history.replaceState(null, '', url);
  resultSummary.innerHTML = '<strong>' + visible.length + '</strong> ' + (visible.length === 1 ? 'listing' : 'listings') + ' <span>found in this sample</span>';
  document.querySelector('#heading-count').textContent = visible.length;
  document.querySelector('#nav-count').textContent = visible.length;
  updateMetrics(visible);
  listingGrid.innerHTML = visible.map((record) => listingCard(record, tagNames)).join('');
  listingGrid.setAttribute('aria-busy', 'false');
  emptyState.hidden = visible.length !== 0;
}

async function initPrediction() {
  const output = document.querySelector('#prediction-output');
  const footnote = document.querySelector('#model-footnote');
  try {
    const response = await fetch('./model.json');
    if (!response.ok) throw new Error('Model artifact unavailable');
    const model = await response.json();
    const familyField = document.querySelector('#prediction-family');
    const yearField = document.querySelector('#prediction-year');
    const askingField = document.querySelector('#prediction-asking');
    model.family_order.forEach((family) => {
      const option = document.createElement('option');
      option.value = family;
      option.textContent = family + ' (' + model.families[family].count + ' listings)';
      familyField.append(option);
    });
    familyField.addEventListener('change', () => {
      yearField.replaceChildren(new Option('Choose a year', ''));
      const support = model.families[familyField.value];
      yearField.disabled = !support;
      if (!support) return;
      for (let year = support.max_year; year >= support.min_year; year--) {
        yearField.append(new Option(String(year), String(year)));
      }
    });
    document.querySelector('#prediction-form').addEventListener('submit', (event) => {
      event.preventDefault();
      const family = familyField.value;
      const support = model.families[family];
      const year = Number(yearField.value);
      if (!support || !year || year < support.min_year || year > support.max_year) {
        output.innerHTML = '<p class="output-kicker">MODEL RESULT</p><p class="output-placeholder">Choose a supported family and model year.</p>';
        return;
      }
      if (!event.currentTarget.reportValidity()) return;
      const familyIndex = model.family_order.indexOf(family);
      const logPrice = model.coefficients[0] +
        model.coefficients[1] * ((year - model.reference_year) / 5) +
        model.coefficients[familyIndex + 2];
      const estimate = Math.exp(logPrice);
      const listed = askingField.value ? Number(askingField.value) : null;
      const gap = listed === null ? '' : '<p class="price-check">Your listed price is ' +
        formatPhp(Math.abs(listed - estimate) * 100) +
        (listed >= estimate ? ' above' : ' below') + ' this model estimate.</p>';
      output.innerHTML = '<p class="output-kicker">EXPERIMENTAL ASKING PRICE</p>' +
        '<strong class="predicted-price">' + formatPhp(estimate * 100) + '</strong>' +
        '<p class="prediction-context">' + escapeHTML(family) + ' · ' + year +
        ' · ' + support.count + ' observed family listings</p>' + gap +
        '<p class="prediction-caution">Past leave-one-out error for this family: ' +
        formatPhp(model.validation.family_mae_php[family] * 100) +
        ' MAE. This is not a prediction interval. No condition adjustment.</p>';
    });
    footnote.textContent = model.model_version + ' · Trained on ' + model.training_rows +
      ' of ' + model.total_accepted_rows + ' asking-price records · Leave-one-out MAE ' +
      formatPhp(model.validation.mae_php * 100) + ' · Median baseline MAE ' +
      formatPhp(model.validation.median_baseline_mae_php * 100) +
      ' · No separate final holdout or calibrated interval.';
  } catch {
    output.innerHTML = '<p class="output-kicker">MODEL UNAVAILABLE</p><p class="output-placeholder">Train the local model to enable prediction.</p>';
    footnote.textContent = 'Run python scripts/train_demo_prediction.py from the project root.';
  }
}

async function start() {
  try {
    const [listingsResponse, tagsResponse] = await Promise.all([
      fetch('../data/facebook/listings-demo.json'),
      fetch('../data/facebook/tag-candidates.json')
    ]);
    if (!listingsResponse.ok || !tagsResponse.ok) throw new Error('Local data files could not be loaded.');
    const [records, tagData] = await Promise.all([listingsResponse.json(), tagsResponse.json()]);
    const tagNames = new Map(tagData.candidates.map((tag) =>
      [tag.id, [tag.label_fil, tag.label_en, ...(tag.aliases || [])].join(' / ')]
    ));
    [...new Set(records.map((record) => record.make).filter(Boolean))].sort().forEach((make) => {
      const option = document.createElement('option');
      option.value = make;
      option.textContent = make;
      makeFilter.append(option);
    });
    const presentTagIds = new Set(records.flatMap((record) => record.seller_reported_tag_ids || []));
    tagData.candidates.filter((tag) => presentTagIds.has(tag.id))
      .sort((a, b) => a.label_fil.localeCompare(b.label_fil, 'fil')).forEach((tag) => {
        const option = document.createElement('option');
        option.value = tag.id;
        option.textContent = tag.label_fil;
        tagFilter.append(option);
      });
    const saved = new URL(window.location.href).searchParams;
    searchInput.value = saved.get('q') || '';
    if ([...makeFilter.options].some((option) => option.value === saved.get('make'))) makeFilter.value = saved.get('make');
    if ([...tagFilter.options].some((option) => option.value === saved.get('tag'))) tagFilter.value = saved.get('tag');
    if ([...sortFilter.options].some((option) => option.value === saved.get('sort'))) sortFilter.value = saved.get('sort');
    render(records, tagNames);
    const recordsById = new Map(records.map((record) => [record.id, record]));
    listingGrid.addEventListener('click', (event) => {
      const button = event.target.closest('[data-car-id]');
      if (!button) return;
      const record = recordsById.get(button.dataset.carId);
      if (record) openCar(record, tagNames);
    });
    carDialog.addEventListener('close', () => {
      const url = new URL(window.location.href);
      url.searchParams.delete('car');
      window.history.replaceState(null, '', url);
    });
    if (!('closedBy' in HTMLDialogElement.prototype)) {
      const outside = (event) => {
        const box = carDialog.getBoundingClientRect();
        return event.clientX < box.left || event.clientX > box.right ||
          event.clientY < box.top || event.clientY > box.bottom;
      };
      let pressedOutside = false;
      carDialog.addEventListener('pointerdown', (event) => { pressedOutside = outside(event); });
      carDialog.addEventListener('pointerup', (event) => {
        if (pressedOutside && outside(event)) carDialog.close();
      });
    }
    const linkedCar = recordsById.get(saved.get('car'));
    if (linkedCar) openCar(linkedCar, tagNames);
    document.querySelector('#filters').addEventListener('submit', (event) => event.preventDefault());
    [searchInput, makeFilter, tagFilter, sortFilter].forEach((control) => {
      control.addEventListener('input', () => render(records, tagNames));
      control.addEventListener('change', () => render(records, tagNames));
    });
    const reset = () => {
      searchInput.value = ''; makeFilter.value = ''; tagFilter.value = ''; sortFilter.value = 'source-order';
      render(records, tagNames); searchInput.focus();
    };
    document.querySelector('#reset-filters').addEventListener('click', reset);
    document.querySelector('#empty-reset').addEventListener('click', reset);
    document.addEventListener('keydown', (event) => {
      if (event.key === '/' && !['INPUT', 'SELECT', 'TEXTAREA'].includes(document.activeElement.tagName)) {
        event.preventDefault(); searchInput.focus();
      }
    });
    initPrediction();
  } catch (error) {
    listingGrid.setAttribute('aria-busy', 'false');
    listingGrid.innerHTML = '<div class="empty-state"><h3>Could not load the local listing data.</h3><p>Start the local server from the project folder. See dashboard/README.md.</p></div>';
    resultSummary.textContent = 'Local data unavailable';
  }
}
start();
