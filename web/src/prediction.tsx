import { useEffect, useState, type FormEvent } from 'react';

type Support = { count: number; min_year: number; max_year: number };
type Model = {
  schema_version: number; model_version: string; source_dataset: string;
  reference_year: number; family_order: string[]; families: Record<string, Support>;
  coefficients: number[]; training_rows: number; total_accepted_rows: number;
  validation: { mae_php: number; median_baseline_mae_php: number; family_mae_php: Record<string, number> };
};
type Result = { family: string; year: number; estimate_centavos: number; gap_centavos: number | null };
const money = (centavos: number) => new Intl.NumberFormat('en-PH', { style: 'currency', currency: 'PHP', maximumFractionDigits: 0 }).format(centavos / 100);

export default function Prediction() {
  const [model, setModel] = useState<Model | null>(null);
  const [error, setError] = useState('');
  const [family, setFamily] = useState('');
  const [year, setYear] = useState('');
  const [asking, setAsking] = useState('');
  const [result, setResult] = useState<Result | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    fetch('/prediction-model.json', { signal: controller.signal })
      .then((response) => { if (!response.ok) throw new Error(); return response.json() as Promise<Model>; })
      .then((data) => {
        if (data.schema_version !== 1 || data.coefficients.length !== data.family_order.length + 2) throw new Error();
        setModel(data);
      }).catch((cause) => { if (cause.name !== 'AbortError') setError('The trained model is unavailable.'); });
    return () => controller.abort();
  }, []);

  function estimate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!model) return;
    const support = model.families[family];
    const selectedYear = Number(year);
    if (!support || !Number.isInteger(selectedYear) || selectedYear < support.min_year || selectedYear > support.max_year) {
      setError('Choose a supported vehicle family and year.'); setResult(null); return;
    }
    const listed = asking === '' ? null : Number(asking);
    if (listed !== null && (!Number.isFinite(listed) || listed <= 0)) {
      setError('Enter a positive asking price, or leave it blank.'); setResult(null); return;
    }
    const index = model.family_order.indexOf(family);
    const logPrice = model.coefficients[0] + model.coefficients[1] * ((selectedYear - model.reference_year) / 5) + model.coefficients[index + 2];
    const estimate_centavos = Math.round(Math.exp(logPrice) * 100);
    setError('');
    setResult({ family, year: selectedYear, estimate_centavos,
      gap_centavos: listed === null ? null : Math.round(listed * 100 - estimate_centavos) });
  }

  const support = model?.families[family];
  return <main className="prediction-page" id="prediction">
    <p className="eyebrow">TRAINED MODEL · ACADEMIC EXPERIMENT</p>
    <h1>Estimate an asking price</h1>
    <p className="prediction-intro">This model learned from reviewed Philippine seller asking prices. It uses vehicle family and model year only. It does not inspect a car or estimate a completed sale price.</p>
    <div className="prediction-layout"><section className="prediction-input" aria-labelledby="predict-form-title"><h2 id="predict-form-title">Vehicle details</h2><form method="get" onSubmit={estimate} aria-labelledby="predict-form-title"><label>Vehicle family<select name="family" required value={family} onChange={(event) => { setFamily(event.target.value); setYear(''); setResult(null); }}><option value="">Choose a family</option>{model?.family_order.map((name) => <option key={name} value={name}>{name} ({model.families[name].count} listings)</option>)}</select></label><label>Model year<select name="year" required value={year} disabled={!support} onChange={(event) => { setYear(event.target.value); setResult(null); }}><option value="">Choose a year</option>{support && Array.from({ length: support.max_year - support.min_year + 1 }, (_, index) => support.max_year - index).map((value) => <option key={value} value={value}>{value}</option>)}</select></label><label>Your asking price (PHP, optional)<input name="asking" type="number" min={1} step={1} value={asking} onChange={(event) => { setAsking(event.target.value); setResult(null); }} /></label><button type="submit" disabled={!model}>Estimate asking price</button></form>{error && <p className="notice" role="status">{error}</p>}</section><section className="prediction-result" aria-label="Model result" aria-live="polite">{result && model ? <><p className="eyebrow">EXPERIMENTAL ASKING PRICE</p><strong>{money(result.estimate_centavos)}</strong><p>{result.family} · {result.year} · {model.families[result.family].count} observed listings in this family</p>{result.gap_centavos !== null && <p>Your asking price is {money(Math.abs(result.gap_centavos))} {result.gap_centavos >= 0 ? 'above' : 'below'} this estimate.</p>}<p className="prediction-caution">Past leave-one-out mean absolute error for this family: {money(model.validation.family_mae_php[result.family] * 100)}. This error is not a prediction interval.</p></> : <p>Choose a supported vehicle and select <strong>Estimate asking price</strong> to see the trained result.</p>}</section></div>
    {model && <p className="prediction-method">Model {model.model_version} · Trained on {model.training_rows} of {model.total_accepted_rows} reviewed asking-price records. Overall leave-one-out MAE: {money(model.validation.mae_php * 100)} versus {money(model.validation.median_baseline_mae_php * 100)} for a median-only baseline. No separate final holdout, calibrated interval, or adjustment for mileage, trim, location, or condition.</p>}
  </main>;
}
