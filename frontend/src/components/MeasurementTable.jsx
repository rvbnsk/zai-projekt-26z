import { formatTime, formatValue, seriesLabel } from '../format.js';

// One row per timestamp, one column per series.
function buildRows(measurements) {
  const rows = new Map();
  for (const m of measurements) {
    const time = Date.parse(m.timestamp);
    if (!rows.has(time)) rows.set(time, {});
    rows.get(time)[m.seriesId] = m.value;
  }
  return [...rows.entries()].sort((a, b) => b[0] - a[0]);
}

export default function MeasurementTable({ series, measurements, selectedTime, onSelect }) {
  const rows = buildRows(measurements);

  return (
    <div className="table-wrapper">
      <table>
        <caption>Wyniki pomiarów, od najnowszych</caption>
        <thead>
          <tr>
            <th scope="col">Czas</th>
            {series.map((s) => <th key={s.id} scope="col">{seriesLabel(s)}</th>)}
          </tr>
        </thead>
        <tbody>
          {rows.map(([time, values]) => (
            <tr key={time} className={time === selectedTime ? 'selected' : undefined} onClick={() => onSelect(time)}>
              <th scope="row">
                <button type="button" className="time-button" aria-pressed={time === selectedTime}
                  onClick={(event) => { event.stopPropagation(); onSelect(time); }}>
                  {formatTime(time)}
                </button>
              </th>
              {series.map((s) => (
                <td key={s.id}>{s.id in values ? formatValue(values[s.id]) : '–'}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
