export const API_URL = import.meta.env.VITE_API_URL || '';
const TOKEN_KEY = 'zai-token';

export const SESSION_EXPIRED_EVENT = 'zai-session-expired';

const MESSAGES = {
  400: 'Niepoprawne dane żądania.',
  401: 'Sesja wygasła lub brak uprawnień. Zaloguj się ponownie.',
  403: 'Odmowa dostępu.',
  404: 'Nie znaleziono zasobu (mógł zostać usunięty).',
  409: 'Zmiana jest sprzeczna z zapisanymi danymi.',
  422: 'Dane nie spełniają reguł walidacji.',
};

export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

export function getToken() {
  return sessionStorage.getItem(TOKEN_KEY);
}

export function setToken(token) {
  if (token) sessionStorage.setItem(TOKEN_KEY, token);
  else sessionStorage.removeItem(TOKEN_KEY);
}

export async function apiRequest(method, path, body) {
  const token = getToken();
  const headers = { Accept: 'application/json' };
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) headers['Content-Type'] = 'application/json';

  let response;
  try {
    response = await fetch(API_URL + path, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, 'Brak połączenia z serwerem. Sprawdź połączenie i spróbuj ponownie.');
  }

  if (response.ok) {
    return response.status === 204 ? null : response.json();
  }
  if (response.status === 401 && token) {
    setToken(null);
    window.dispatchEvent(new Event(SESSION_EXPIRED_EVENT));
  }
  const message = MESSAGES[response.status] || `Błąd serwera (${response.status}). Spróbuj ponownie później.`;
  throw new ApiError(response.status, message);
}
