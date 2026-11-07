import { useEffect, useState } from 'react';
import { apiRequest } from '../api.js';
import { formatTime } from '../format.js';
import MeasurementChart from './MeasurementChart.jsx';
import MeasurementTable from './MeasurementTable.jsx';

function toIso(localValue) {
  return localValue ? new Date(localValue).toISOString() : '';
}

export default function DataView({ series }) {
  const [from, setFrom] = useState('');
  const [to, setTo] = useState('');
  const [visibleIds, setVisibleIds] = useState(series.map((s) => s.id));
  const [measurements, setMeasurements] = useState([]);
  const [selectedTime, setSelectedTime] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [rangeError, setRangeError] = useState('');

  async function loadMeasurements(fromValue, toValue) {
    setLoading(true);
    setError('');
    const params = new URLSearchParams({ sort: '-timestamp', limit: '10000' });
    if (fromValue) params.set('from', toIso(fromValue));
    if (toValue) params.set('to', toIso(toValue));
    try {
      const newestFirst = await apiRequest('GET', `/api/measurements?${params}`);
      setMeasurements(newestFirst.reverse());
      setSelectedTime(null);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadMeasurements('', '');
  }, []);

  function handleSubmit(event) {
    event.preventDefault();
    if (from && to && new Date(from) > new Date(to)) {
      setRangeError('Początek przedziału musi być wcześniejszy niż jego koniec.');
      return;
    }
    setRangeError('');
    loadMeasurements(from, to);
  }

  function toggleSeries(id) {
    setVisibleIds((ids) => (ids.includes(id) ? ids.filter((x) => x !== id) : [...ids, id]));
  }

  const visibleSeries = series.filter((s) => visibleIds.includes(s.id));
  const visibleMeasurements = measurements.filter((m) => visibleIds.includes(m.seriesId));

  return (
    <div className="data-view">
      <form className="filters panel" onSubmit={handleSubmit} aria-labelledby="filters-title">
        <h2 id="filters-title">Filtry</h2>
        <div className="field">
          <label htmlFor="from">Od</label>
          <input id="from" type="datetime-local" value={from} onChange={(e) => setFrom(e.target.value)}
            aria-describedby={rangeError ? 'range-error' : undefined} />
        </div>
        <div className="field">
          <label htmlFor="to">Do</label>
          <input id="to" type="datetime-local" value={to} onChange={(e) => setTo(e.target.value)} />
        </div>
        {rangeError && <p id="range-error" role="alert" className="error">{rangeError}</p>}
        <button type="submit">Pokaż</button>

        <fieldset>
          <legend>Serie na wykresie</legend>
          {series.map((s) => (
            <label key={s.id} className="checkbox">
              <input type="checkbox" checked={visibleIds.includes(s.id)} onChange={() => toggleSeries(s.id)} />
              <span className="swatch" style={{ backgroundColor: s.color }} aria-hidden="true" />
              {s.name}
            </label>
          ))}
        </fieldset>
      </form>

      <section className="results" aria-labelledby="results-title">
        <div className="results-header">
          <h2 id="results-title">Wyniki pomiarów</h2>
          <button type="button" onClick={() => window.print()}>Drukuj</button>
        </div>
        <p className="range-summary">
          Zakres: {from ? formatTime(new Date(from)) : 'od początku'} – {to ? formatTime(new Date(to)) : 'do teraz'};
          serie: {visibleSeries.map((s) => s.name).join(', ') || 'brak'}
        </p>

        {loading && <p role="status">Ładowanie wyników…</p>}
        {error && (
          <p role="alert" className="error">
            {error} <button type="button" onClick={() => loadMeasurements(from, to)}>Spróbuj ponownie</button>
          </p>
        )}
        {!loading && !error && visibleMeasurements.length === 0 && <p>Brak wyników dla wybranych filtrów.</p>}
        {!loading && !error && visibleMeasurements.length > 0 && (
          <>
            <MeasurementChart series={visibleSeries} measurements={visibleMeasurements} selectedTime={selectedTime} />
            <MeasurementTable series={visibleSeries} measurements={visibleMeasurements}
              selectedTime={selectedTime} onSelect={setSelectedTime} />
          </>
        )}
      </section>
    </div>
  );
}
