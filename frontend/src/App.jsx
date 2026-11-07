import { useEffect, useState } from 'react';
import { apiRequest } from './api.js';
import DataView from './components/DataView.jsx';

export default function App() {
  const [series, setSeries] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  async function loadSeries() {
    setLoading(true);
    setError('');
    try {
      setSeries(await apiRequest('GET', '/api/series'));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadSeries();
  }, []);

  return (
    <>
      <header className="app-header">
        <h1>Pomiary temperatury</h1>
      </header>

      <main className="app-main">
        {loading && <p role="status">Ładowanie serii… Pierwsze połączenie może potrwać do minuty (wybudzanie serwera).</p>}
        {error && (
          <p role="alert" className="error">
            {error} <button type="button" onClick={loadSeries}>Spróbuj ponownie</button>
          </p>
        )}
        {!loading && !error && <DataView series={series} />}
      </main>
    </>
  );
}
