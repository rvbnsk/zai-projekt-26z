# zai-projekt-26z

[![CI](https://github.com/rvbnsk/zai-projekt-26z/actions/workflows/ci.yml/badge.svg)](https://github.com/rvbnsk/zai-projekt-26z/actions/workflows/ci.yml)

Aplikacja do zbierania i prezentacji pomiarów temperatury z czujników IoT (projekt ZAI 26Z).

- `backend/` – REST API w FastAPI (Python 3.11) z bazą PostgreSQL; schemat bazy w `backend/schema.sql`.
- `frontend/` – interfejs SPA w React (Vite) z wykresem Chart.js.
- `generator/` – emulator czujnika wysyłający wyniki do API.
- `docs/` – dokumentacja projektu i diagram ERD.

## Uruchomienie lokalne

Wymagane: Python 3.11, Node.js 22, Docker.

```bash
docker compose up -d                      # PostgreSQL 16 na porcie 5432
cd backend
python -m venv .venv
.venv/Scripts/activate                    # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                      # ustaw ADMIN_PASSWORD
uvicorn app.main:app --env-file .env --port 8000
```

Przy starcie aplikacja tworzy tabele (`schema.sql`) i konto administratora z `ADMIN_USERNAME`/`ADMIN_PASSWORD`.
Dokumentacja API: http://localhost:8000/docs

Frontend (w drugim terminalu):

```bash
cd frontend
npm install
npm run dev                               # http://localhost:5173, żądania /api są przekazywane do :8000
```

## Generator danych

Skrypt korzysta tylko z biblioteki standardowej Pythona.

```bash
python generator/generator.py --api http://127.0.0.1:8000 --key <KLUCZ_CZUJNIKA> --count 48 --interval 3600
python generator/generator.py --api http://127.0.0.1:8000 --key <KLUCZ_CZUJNIKA> --live --interval 10
python generator/generator.py --api http://127.0.0.1:8000 --key <KLUCZ_CZUJNIKA> --mode weather --lat 52.23 --lon 21.01 --count 48 --interval 3600
```

| Parametr | Opis | Domyślnie |
| --- | --- | --- |
| `--api` | adres API (lub zmienna `ZAI_API_URL`) | – |
| `--key` | klucz API czujnika (lub zmienna `ZAI_API_KEY`) | – |
| `--count` | liczba wyników; w trybie `--live` 0 = do przerwania | 24 |
| `--interval` | odstęp między wynikami w sekundach | 3600 |
| `--mode` | `random` (losowo z przedziału), `sine` (sinusoida) lub `weather` (rzeczywista temperatura z Open-Meteo) | `sine` |
| `--min`, `--max` | przedział generowanych wartości (`random`, `sine`) | 15, 25 |
| `--period` | liczba wyników na pełny okres sinusoidy | 24 |
| `--lat`, `--lon` | współrzędne miejsca dla trybu `weather`, np. 52.23 i 21.01 (Warszawa) | – |
| `--live` | wysyłanie bieżących wyników co `--interval` s zamiast wyników z przeszłości | – |

Bez `--live` generator wysyła `--count` wyników ze znacznikami czasu z przeszłości, ostatni z bieżącym czasem.
Tryb `weather` pobiera temperaturę powietrza z [Open-Meteo](https://open-meteo.com/) (bez klucza API): bez `--live`
pomiary godzinowe z przeszłości (do 92 dni), z `--live` bieżącą temperaturę (aktualizowaną co 15 minut).
Odrzucone wyniki są wypisywane jako `REJECTED` z powodem odrzucenia.

## Testy

Testy backendu (pytest) sprawdzają API, autoryzację, walidację, strumień SSE i generator danych na prawdziwej bazie
PostgreSQL. Korzystają z osobnej bazy `zai_test` (tworzonej automatycznie), więc nie zmieniają danych w bazie `zai`.

```bash
docker compose up -d
cd backend
pip install -r requirements-dev.txt
pytest
```

Inny serwer bazy można wskazać zmienną `TEST_DATABASE_URL`. Na GitHubie testy i build frontendu uruchamia przy
każdym pushu workflow `.github/workflows/ci.yml`.

## Wdrożenie

Aplikacja jest wdrażana na Render z pliku `render.yaml`: API `zai-api`, frontend jako strona statyczna `zai-ui`
(z nagłówkiem Content-Security-Policy) i baza PostgreSQL `zai-db` (plan płatny `0.1c-256mb`; API i frontend na planie darmowym). Zmienna `FRONTEND_ORIGIN` usługi `zai-api` musi zawierać
adres `zai-ui` (CORS), a `VITE_API_URL` strony `zai-ui` – adres `zai-api`.
Darmowy plan usypia API po 15 minutach bezczynności; pierwsze żądanie po uśpieniu trwa ok. 1 minuty.
