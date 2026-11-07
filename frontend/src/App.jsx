import { useEffect, useState } from 'react';
import { apiRequest, getToken, SESSION_EXPIRED_EVENT, setToken } from './api.js';
import AdminView from './components/AdminView.jsx';
import DataView from './components/DataView.jsx';
import LoginForm from './components/LoginForm.jsx';

export default function App() {
  const [series, setSeries] = useState(null);
  const [error, setError] = useState('');
  const [loggedIn, setLoggedIn] = useState(Boolean(getToken()));
  const [view, setView] = useState('data');
  const [loginNotice, setLoginNotice] = useState('');

  async function loadSeries() {
    setError('');
    try {
      setSeries(await apiRequest('GET', '/api/series'));
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => {
    loadSeries();
    function handleExpired() {
      setLoggedIn(false);
      setView('login');
      setLoginNotice('Sesja wygasła. Zaloguj się ponownie.');
    }
    window.addEventListener(SESSION_EXPIRED_EVENT, handleExpired);
    return () => window.removeEventListener(SESSION_EXPIRED_EVENT, handleExpired);
  }, []);

  function handleLogin() {
    setLoggedIn(true);
    setLoginNotice('');
    setView('admin');
  }

  async function handleLogout() {
    try {
      await apiRequest('POST', '/api/auth/logout');
    } catch {
      // The token is dropped locally even if the server could not be reached.
    }
    setToken(null);
    setLoggedIn(false);
    setView('data');
  }

  function navButton(target, label) {
    return (
      <button type="button" aria-current={view === target ? 'page' : undefined} onClick={() => setView(target)}>
        {label}
      </button>
    );
  }

  return (
    <>
      <header className="app-header">
        <h1>Pomiary temperatury</h1>
        <nav className="app-nav" aria-label="Główna nawigacja">
          {navButton('data', 'Dane')}
          {loggedIn && navButton('admin', 'Administracja')}
          {loggedIn
            ? <button type="button" onClick={handleLogout}>Wyloguj</button>
            : navButton('login', 'Zaloguj')}
        </nav>
      </header>

      <main className="app-main">
        {series === null && !error && (
          <p role="status">Ładowanie serii… Pierwsze połączenie może potrwać do minuty (wybudzanie serwera).</p>
        )}
        {error && (
          <p role="alert" className="error">
            {error} <button type="button" onClick={loadSeries}>Spróbuj ponownie</button>
          </p>
        )}
        {series !== null && view === 'data' && <DataView series={series} />}
        {series !== null && view === 'admin' && loggedIn && <AdminView series={series} onSeriesChanged={loadSeries} />}
        {view === 'login' && !loggedIn && <LoginForm onLogin={handleLogin} notice={loginNotice} />}
      </main>
    </>
  );
}
