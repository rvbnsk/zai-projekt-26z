import { useState } from 'react';
import { apiRequest, setToken } from '../api.js';
import TextField from './TextField.jsx';

export default function LoginForm({ onLogin, notice }) {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [errors, setErrors] = useState({});
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    const newErrors = {};
    if (!username.trim()) newErrors.username = 'Podaj nazwę użytkownika.';
    if (!password) newErrors.password = 'Podaj hasło.';
    setErrors(newErrors);
    if (Object.keys(newErrors).length > 0) return;

    setBusy(true);
    setError('');
    try {
      const data = await apiRequest('POST', '/api/auth/login', { username: username.trim(), password });
      setToken(data.accessToken);
      onLogin();
    } catch (err) {
      setError(err.status === 401 ? 'Niepoprawna nazwa użytkownika lub hasło.' : err.message);
      setBusy(false);
    }
  }

  return (
    <section className="panel login" aria-labelledby="login-title">
      <h2 id="login-title">Logowanie administratora</h2>
      {notice && <p role="status">{notice}</p>}
      <form onSubmit={handleSubmit} noValidate>
        <TextField id="username" label="Nazwa użytkownika" autoComplete="username" value={username}
          onChange={(e) => setUsername(e.target.value)} error={errors.username} />
        <TextField id="password" label="Hasło" type="password" autoComplete="current-password" value={password}
          onChange={(e) => setPassword(e.target.value)} error={errors.password} />
        {error && <p role="alert" className="error">{error}</p>}
        <button type="submit" disabled={busy}>{busy ? 'Logowanie…' : 'Zaloguj'}</button>
      </form>
    </section>
  );
}
