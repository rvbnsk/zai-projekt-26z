import { useEffect, useState } from 'react';
import { apiRequest } from '../api.js';
import { formatTime } from '../format.js';
import TextField from './TextField.jsx';

export default function SensorAdmin({ series }) {
  const [sensors, setSensors] = useState([]);
  const [loading, setLoading] = useState(true);
  const [name, setName] = useState('');
  const [seriesId, setSeriesId] = useState('');
  const [errors, setErrors] = useState({});
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [newKey, setNewKey] = useState(null);
  const [busy, setBusy] = useState(false);

  async function loadSensors() {
    try {
      setSensors(await apiRequest('GET', '/api/sensors'));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  // Deleting a series also removes its sensors, so reload when series change.
  useEffect(() => {
    loadSensors();
  }, [series]);

  function seriesName(id) {
    const found = series.find((s) => s.id === id);
    return found ? found.name : '?';
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setSuccess('');
    const newErrors = {};
    if (!name.trim()) newErrors.name = 'Podaj nazwę czujnika.';
    if (!seriesId) newErrors.seriesId = 'Wybierz serię.';
    setErrors(newErrors);
    if (Object.keys(newErrors).length > 0) return;

    setBusy(true);
    setError('');
    try {
      const sensor = await apiRequest('POST', '/api/sensors', { name: name.trim(), seriesId: Number(seriesId) });
      setNewKey({ name: sensor.name, apiKey: sensor.apiKey });
      setName('');
      setSeriesId('');
      loadSensors();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function handleDelete(sensor) {
    if (!window.confirm(`Wyrejestrować czujnik „${sensor.name}”? Jego klucz przestanie działać, zebrane wyniki zostaną.`)) return;
    setError('');
    setSuccess('');
    try {
      await apiRequest('DELETE', `/api/sensors/${sensor.id}`);
      setSuccess(`Wyrejestrowano czujnik „${sensor.name}”.`);
      loadSensors();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <section className="panel" aria-labelledby="sensors-title">
      <h2 id="sensors-title">Czujniki</h2>

      {loading && <p role="status">Ładowanie czujników…</p>}
      <ul className="list">
        {sensors.map((sensor) => (
          <li key={sensor.id}>
            <span>
              <strong>{sensor.name}</strong>{' '}
              <span className="muted">seria {seriesName(sensor.seriesId)}, od {formatTime(Date.parse(sensor.createdAt))}</span>
            </span>
            <button type="button" className="danger" onClick={() => handleDelete(sensor)}
              aria-label={`Wyrejestruj czujnik ${sensor.name}`}>Wyrejestruj</button>
          </li>
        ))}
        {!loading && sensors.length === 0 && <li>Brak zarejestrowanych czujników.</li>}
      </ul>

      {newKey && (
        <div role="status" className="new-key">
          <p>Klucz API czujnika „{newKey.name}”. Zapisz go teraz – nie zostanie wyświetlony ponownie:</p>
          <p className="api-key">{newKey.apiKey}</p>
          <div className="buttons">
            <button type="button" className="secondary" onClick={() => navigator.clipboard.writeText(newKey.apiKey)}>
              Kopiuj klucz
            </button>
            <button type="button" className="secondary" onClick={() => setNewKey(null)}>Zamknij</button>
          </div>
        </div>
      )}

      <h3>Rejestracja czujnika</h3>
      <form onSubmit={handleSubmit} noValidate>
        <TextField id="sensor-name" label="Nazwa czujnika" value={name} maxLength={100}
          onChange={(e) => setName(e.target.value)} error={errors.name} />
        <div className="field">
          <label htmlFor="sensor-series">Seria</label>
          <select id="sensor-series" value={seriesId} onChange={(e) => setSeriesId(e.target.value)}
            aria-invalid={errors.seriesId ? 'true' : undefined}
            aria-describedby={errors.seriesId ? 'sensor-series-error' : undefined}>
            <option value="">– wybierz –</option>
            {series.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
          </select>
          {errors.seriesId && <p id="sensor-series-error" className="field-error">{errors.seriesId}</p>}
        </div>
        {error && <p role="alert" className="error">{error}</p>}
        {success && <p role="status" className="success">{success}</p>}
        <button type="submit" disabled={busy}>{busy ? 'Rejestrowanie…' : 'Zarejestruj czujnik'}</button>
      </form>
    </section>
  );
}
