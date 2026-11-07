import { useState } from 'react';
import { apiRequest } from '../api.js';
import { ICONS, pointStyle, seriesLabel } from '../format.js';
import TextField from './TextField.jsx';

const EMPTY_FORM = { name: '', minValue: '', maxValue: '', color: '#1f77b4', icon: 'circle', unit: '°C' };

function validate(form) {
  const errors = {};
  if (!form.name.trim()) errors.name = 'Podaj nazwę serii.';
  else if (form.name.trim().length > 100) errors.name = 'Nazwa może mieć najwyżej 100 znaków.';
  if (form.minValue === '' || Number.isNaN(Number(form.minValue))) errors.minValue = 'Podaj liczbę.';
  if (form.maxValue === '' || Number.isNaN(Number(form.maxValue))) errors.maxValue = 'Podaj liczbę.';
  if (!errors.minValue && !errors.maxValue && Number(form.minValue) >= Number(form.maxValue)) {
    errors.maxValue = 'Maksimum musi być większe od minimum.';
  }
  if (!/^#[0-9a-fA-F]{6}$/.test(form.color)) errors.color = 'Kolor musi mieć format #RRGGBB.';
  if (form.unit.trim().length > 20) errors.unit = 'Jednostka może mieć najwyżej 20 znaków.';
  return errors;
}

export default function SeriesAdmin({ series, onChanged }) {
  const [form, setForm] = useState(EMPTY_FORM);
  const [editingId, setEditingId] = useState(null);
  const [errors, setErrors] = useState({});
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [busy, setBusy] = useState(false);

  function updateField(field, value) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  function startEdit(s) {
    setEditingId(s.id);
    setForm({
      name: s.name, minValue: String(s.minValue), maxValue: String(s.maxValue),
      color: s.color, icon: pointStyle(s.icon), unit: s.unit || '',
    });
    setErrors({});
    setError('');
    setSuccess('');
    document.getElementById('series-name').focus();
  }

  function resetForm() {
    setEditingId(null);
    setForm(EMPTY_FORM);
    setErrors({});
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setSuccess('');
    const newErrors = validate(form);
    setErrors(newErrors);
    if (Object.keys(newErrors).length > 0) return;

    const body = {
      name: form.name.trim(),
      minValue: Number(form.minValue),
      maxValue: Number(form.maxValue),
      color: form.color,
      icon: form.icon,
      unit: form.unit.trim() || null,
    };
    setBusy(true);
    setError('');
    try {
      if (editingId === null) {
        await apiRequest('POST', '/api/series', body);
        setSuccess(`Dodano serię „${body.name}”.`);
      } else {
        await apiRequest('PUT', `/api/series/${editingId}`, body);
        setSuccess(`Zapisano zmiany serii „${body.name}”.`);
      }
      resetForm();
      onChanged();
    } catch (err) {
      setError(err.status === 409
        ? 'Nowy przedział wyklucza wyniki już zapisane w tej serii. Rozszerz przedział.'
        : err.message);
    } finally {
      setBusy(false);
    }
  }

  async function handleDelete(s) {
    if (!window.confirm(`Usunąć serię „${s.name}” razem ze wszystkimi jej wynikami i czujnikami?`)) return;
    setError('');
    setSuccess('');
    try {
      await apiRequest('DELETE', `/api/series/${s.id}`);
      if (editingId === s.id) resetForm();
      setSuccess(`Usunięto serię „${s.name}”.`);
      onChanged();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <section className="panel wide" aria-labelledby="series-title">
      <h2 id="series-title">Serie</h2>

      <ul className="list">
        {series.map((s) => (
          <li key={s.id}>
            <span>
              <span className="swatch" style={{ backgroundColor: s.color }} aria-hidden="true" />{' '}
              <strong>{seriesLabel(s)}</strong>{' '}
              <span className="muted">przedział {s.minValue} – {s.maxValue}</span>
            </span>
            <span className="buttons">
              <button type="button" className="secondary" onClick={() => startEdit(s)}
                aria-label={`Edytuj serię ${s.name}`}>Edytuj</button>
              <button type="button" className="danger" onClick={() => handleDelete(s)}
                aria-label={`Usuń serię ${s.name}`}>Usuń</button>
            </span>
          </li>
        ))}
        {series.length === 0 && <li>Brak serii.</li>}
      </ul>

      <h3>{editingId === null ? 'Nowa seria' : 'Edycja serii'}</h3>
      <form onSubmit={handleSubmit} noValidate>
        <TextField id="series-name" label="Nazwa" value={form.name} maxLength={100}
          onChange={(e) => updateField('name', e.target.value)} error={errors.name} />
        <div className="field-row">
          <TextField id="series-min" label="Minimum" type="number" step="any" value={form.minValue}
            onChange={(e) => updateField('minValue', e.target.value)} error={errors.minValue} />
          <TextField id="series-max" label="Maksimum" type="number" step="any" value={form.maxValue}
            onChange={(e) => updateField('maxValue', e.target.value)} error={errors.maxValue} />
          <TextField id="series-unit" label="Jednostka" value={form.unit} maxLength={20}
            onChange={(e) => updateField('unit', e.target.value)} error={errors.unit} />
        </div>
        <div className="field-row">
          <TextField id="series-color" label="Kolor" type="color" value={form.color}
            onChange={(e) => updateField('color', e.target.value)} error={errors.color} />
          <div className="field">
            <label htmlFor="series-icon">Kształt punktu</label>
            <select id="series-icon" value={form.icon} onChange={(e) => updateField('icon', e.target.value)}>
              {ICONS.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
            </select>
          </div>
        </div>
        {error && <p role="alert" className="error">{error}</p>}
        {success && <p role="status" className="success">{success}</p>}
        <div className="buttons">
          <button type="submit" disabled={busy}>
            {busy ? 'Zapisywanie…' : editingId === null ? 'Dodaj serię' : 'Zapisz zmiany'}
          </button>
          {editingId !== null && <button type="button" className="secondary" onClick={resetForm}>Anuluj edycję</button>}
        </div>
      </form>
    </section>
  );
}
