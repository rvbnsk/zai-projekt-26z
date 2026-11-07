import { useState } from 'react';
import { apiRequest } from '../api.js';
import TextField from './TextField.jsx';

export default function PasswordForm() {
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [repeatPassword, setRepeatPassword] = useState('');
  const [errors, setErrors] = useState({});
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [busy, setBusy] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setSuccess('');
    const newErrors = {};
    if (!currentPassword) newErrors.current = 'Podaj bieżące hasło.';
    if (newPassword.length < 8) newErrors.new = 'Nowe hasło musi mieć co najmniej 8 znaków.';
    if (repeatPassword !== newPassword) newErrors.repeat = 'Hasła nie są takie same.';
    setErrors(newErrors);
    if (Object.keys(newErrors).length > 0) return;

    setBusy(true);
    setError('');
    try {
      await apiRequest('PUT', '/api/auth/password', { currentPassword, newPassword });
      setCurrentPassword('');
      setNewPassword('');
      setRepeatPassword('');
      setSuccess('Hasło zostało zmienione.');
    } catch (err) {
      setError(err.status === 403 ? 'Bieżące hasło jest niepoprawne.' : err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="panel" aria-labelledby="password-title">
      <h2 id="password-title">Zmiana hasła</h2>
      <form onSubmit={handleSubmit} noValidate>
        <TextField id="current-password" label="Bieżące hasło" type="password" autoComplete="current-password"
          value={currentPassword} onChange={(e) => setCurrentPassword(e.target.value)} error={errors.current} />
        <TextField id="new-password" label="Nowe hasło (min. 8 znaków)" type="password" autoComplete="new-password"
          value={newPassword} onChange={(e) => setNewPassword(e.target.value)} error={errors.new} />
        <TextField id="repeat-password" label="Powtórz nowe hasło" type="password" autoComplete="new-password"
          value={repeatPassword} onChange={(e) => setRepeatPassword(e.target.value)} error={errors.repeat} />
        {error && <p role="alert" className="error">{error}</p>}
        {success && <p role="status" className="success">{success}</p>}
        <button type="submit" disabled={busy}>{busy ? 'Zapisywanie…' : 'Zmień hasło'}</button>
      </form>
    </section>
  );
}
