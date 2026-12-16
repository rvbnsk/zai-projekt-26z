# Pomiary temperatury – dokumentacja projektu ZAI 26Z

Aplikacja zbiera wyniki pomiarów temperatury z czujników IoT (emulowanych generatorem) w wielu seriach
i prezentuje je na wykresie w funkcji czasu oraz w tabeli.

## 1. Adresy

- Aplikacja: https://zai-ui.onrender.com
- API: https://zai-api-p6uq.onrender.com (dokumentacja OpenAPI: https://zai-api-p6uq.onrender.com/docs)
- Repozytorium: https://github.com/rvbnsk/zai-projekt-26z

**Uwaga – darmowy plan Render dla API.** API usypia po 15 minutach bezczynności. Pierwsze żądanie po uśpieniu
trwa około 1 minuty; w tym czasie interfejs wyświetla komunikat o ładowaniu. Frontend (strona statyczna) nie usypia.

## 2. Konto administratora

- Login: `admin`

## 3. Technologie

| Część | Technologia | Uzasadnienie |
| --- | --- | --- |
| Backend | Python 3.11, FastAPI, SQLAlchemy 2.0, psycopg 3 | mało kodu, walidacja danych i dokumentacja OpenAPI z modeli Pydantic |
| Baza danych | PostgreSQL 16 | relacyjna, typ `TIMESTAMPTZ` dla znaczników czasu, instancja na Render |
| Frontend | React 19, Vite, Chart.js (react-chartjs-2) | SPA z komponentami; Chart.js obsługuje oś czasu, kształty punktów i style linii |
| Generator | Python 3 (tylko biblioteka standardowa) | działa bez instalowania zależności |
| Wdrożenie | Render (API i frontend na planie darmowym, baza na płatnym), plik `render.yaml` | API, strona statyczna z własnymi nagłówkami HTTP i baza w jednym miejscu |

Wygląd jest zdefiniowany w `frontend/src/index.css` (bez bibliotek komponentów); układ wykorzystuje Grid i Flexbox
oraz zapytania medialne dla szerokości 900 px i 600 px.

## 4. Uruchomienie lokalne

Wymagane: Python 3.11, Node.js 22, Docker (Docker Compose).

```bash
docker compose up -d                      # PostgreSQL 16 na porcie 5432 (użytkownik/hasło/baza: zai)
cd backend
python -m venv .venv
.venv/Scripts/activate                    # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                      # ustaw ADMIN_PASSWORD
uvicorn app.main:app --env-file .env --port 8000
```

Przy starcie API tworzy tabele skryptem `backend/schema.sql` i konto administratora o danych
`ADMIN_USERNAME` / `ADMIN_PASSWORD` z pliku `.env` (domyślnie `admin` / hasło ustawione w `.env`).

Frontend (drugi terminal):

```bash
cd frontend
npm install
npm run dev                               # http://localhost:5173, żądania /api trafiają do http://127.0.0.1:8000
```

Zmienne środowiskowe:

- `backend/.env`: `DATABASE_URL`, `ADMIN_USERNAME`, `ADMIN_PASSWORD`, `FRONTEND_ORIGIN` (adresy dopuszczone przez CORS),
- `frontend/.env`: `VITE_API_URL` – adres API dla zbudowanej aplikacji; lokalnie pusty.

### Testy automatyczne (rozszerzenie: testy w CI)

Własne testy backendu w `backend/tests/` (pytest) sprawdzają API zgodnie z kontraktem: logowanie i zmianę hasła,
operacje na seriach i czujnikach, przyjmowanie i filtrowanie wyników, walidację zakresu i formatu danych,
autoryzację (401 bez tokenu lub klucza czujnika, 405 przy próbie zmiany wyniku), nagłówki bezpieczeństwa i CORS,
brak haseł, skrótów i kluczy w odpowiedziach, strumień SSE oraz generator danych uruchamiany jako osobny proces.
Testy korzystają z osobnej bazy `zai_test`, tworzonej automatycznie, i przed każdym testem czyszczą jej tabele.

```bash
docker compose up -d
cd backend
pip install -r requirements-dev.txt
pytest
```

Workflow GitHub Actions `.github/workflows/ci.yml` uruchamia przy każdym pushu testy backendu (z PostgreSQL 16 jako
usługą) i build frontendu. Status: https://github.com/rvbnsk/zai-projekt-26z/actions/workflows/ci.yml

## 5. Generator danych

Skrypt `generator/generator.py` emuluje czujnik: wysyła wyniki przez `POST /api/measurements`
z kluczem czujnika w nagłówku `X-API-Key`. Klucz podaje się parametrem lub zmienną środowiskową.

```bash
# 48 wyników z przeszłości co godzinę (dane przykładowe), ostatni z bieżącym czasem
python generator/generator.py --api http://127.0.0.1:8000 --key <KLUCZ> --count 48 --interval 3600 --mode sine --min 18 --max 24

# bieżące wyniki co 10 s, do przerwania (Ctrl+C)
python generator/generator.py --api http://127.0.0.1:8000 --key <KLUCZ> --live --interval 10 --count 0

# rzeczywista temperatura w Warszawie: 48 pomiarów godzinowych z przeszłości, potem bieżąca co 15 min
python generator/generator.py --api http://127.0.0.1:8000 --key <KLUCZ> --mode weather --lat 52.23 --lon 21.01 --count 48 --interval 3600
python generator/generator.py --api http://127.0.0.1:8000 --key <KLUCZ> --mode weather --lat 52.23 --lon 21.01 --live --interval 900 --count 0
```

Tryb `weather` (rozszerzenie: generator pobierający rzeczywiste dane) pobiera temperaturę powietrza na wysokości 2 m
z publicznego API [Open-Meteo](https://open-meteo.com/), które nie wymaga klucza. Bez `--live` generator pobiera
pomiary godzinowe z ostatnich dni (najwyżej 92) i każdemu znacznikowi czasu przypisuje temperaturę z pełnej godziny,
w której wypada; z `--live` przy każdym wysłaniu pobiera bieżącą temperaturę, którą serwis aktualizuje co 15 minut.
Wyniki trafiają do aplikacji tak samo jak w pozostałych trybach, przez `POST /api/measurements`, więc temperatura
spoza przedziału serii zostanie odrzucona; seria na dane z zewnątrz potrzebuje szerokiego przedziału, np. od −30 do 40 °C.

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

Każdy wynik jest wypisywany jako `OK`, `REJECTED` (z kodem HTTP i powodem, np. wartość spoza przedziału serii)
albo `ERROR` (brak połączenia z API lub serwisem pogodowym). Kod wyjścia 1 oznacza, że żaden wynik nie został przyjęty.

## 6. Baza danych

Schemat jest tworzony skryptem `backend/schema.sql`. Diagram ERD (plik `docs/erd.mmd`):

```mermaid
erDiagram
    users ||--o{ sessions : "has"
    series ||--o{ sensors : "receives data from"
    series ||--o{ measurements : "groups"
    sensors |o--o{ measurements : "sent"

    users {
        SERIAL id PK
        VARCHAR(100) username UK "NOT NULL"
        VARCHAR(255) password_hash "NOT NULL, Argon2id"
    }
    sessions {
        SERIAL id PK
        INTEGER user_id FK "NOT NULL, ON DELETE CASCADE"
        CHAR(64) token_hash UK "NOT NULL, SHA-256"
        TIMESTAMPTZ expires_at "NOT NULL"
    }
    series {
        SERIAL id PK
        VARCHAR(100) name "NOT NULL"
        DOUBLE_PRECISION min_value "NOT NULL, CHECK min_value < max_value"
        DOUBLE_PRECISION max_value "NOT NULL"
        CHAR(7) color "NOT NULL"
        VARCHAR(50) icon
        VARCHAR(20) unit
    }
    sensors {
        SERIAL id PK
        VARCHAR(100) name "NOT NULL"
        INTEGER series_id FK "NOT NULL, ON DELETE CASCADE"
        CHAR(64) api_key_hash UK "NOT NULL, SHA-256"
        TIMESTAMPTZ created_at "NOT NULL"
    }
    measurements {
        BIGSERIAL id PK
        INTEGER series_id FK "NOT NULL, ON DELETE CASCADE"
        INTEGER sensor_id FK "ON DELETE SET NULL"
        DOUBLE_PRECISION value "NOT NULL"
        TIMESTAMPTZ timestamp "NOT NULL, indexed"
    }
```

Tabele:

- `users` – konta administratorów; hasło tylko jako skrót Argon2id.
- `sessions` – tokeny logowania (skrót SHA-256) z czasem ważności; wylogowanie usuwa wiersz.
- `series` – serie pomiarowe: nazwa, przedział min/max (ograniczenie `CHECK`), kolor, ikona punktu na wykresie, jednostka.
- `sensors` – zarejestrowane czujniki; każdy zapisuje wyniki do jednej serii, klucz API tylko jako skrót SHA-256.
- `measurements` – wyniki pomiarów: wartość i znacznik czasu ze strefą.

Relacje:

- seria ma wiele czujników i wiele wyników; usunięcie serii usuwa jej czujniki i wyniki (`ON DELETE CASCADE`),
- czujnik ma wiele wyników; wyrejestrowanie czujnika zostawia jego wyniki, a `sensor_id` przyjmuje `NULL` (`ON DELETE SET NULL`),
- użytkownik ma wiele sesji.

Indeksy `(series_id, timestamp)` i `(timestamp)` obsługują zapytania o wyniki w przedziale czasu, z filtrem serii i bez niego.

## 7. Bezpieczeństwo

Zrealizowane są wszystkie elementy T5: hasła jako skróty Argon2id (`backend/app/security.py`, `hash_password`),
zapytania wyłącznie przez ORM SQLAlchemy, tokeny z czasem ważności 1 h, autoryzacja operacji na serwerze
i klucze API czujników przechowywane jako skrót. Dodatkowo frontend jest serwowany z nagłówkiem
Content-Security-Policy (`render.yaml`), a API dopuszcza żądania CORS tylko z adresu frontendu.
Szczegółowo opisane są dwa elementy:

### 7.1. Autoryzacja wszystkich operacji modyfikujących na serwerze (T5.4)

**Co:** każda operacja zmieniająca serie, czujniki lub konto wymaga ważnego tokenu w nagłówku
`Authorization: Bearer …`. Bez tokenu, z tokenem wylogowanym lub po upływie godziny API zwraca 401.
Ukrycie przycisków w interfejsie dla niezalogowanego czytelnika jest tylko wygodą; o dostępie decyduje serwer.

**Gdzie w kodzie:**

- `backend/app/security.py`, funkcja `current_session` – szuka sesji po skrócie tokenu i sprawdza `expires_at`,
- `backend/app/routers/series.py` – `dependencies=[Depends(current_session)]` przy `POST`, `PUT` i `DELETE`,
- `backend/app/routers/sensors.py` – zależność `current_session` dla całego routera (także lista czujników),
- `backend/app/routers/auth.py` – wylogowanie i zmiana hasła.

API nie ma ścieżek do zmiany ani usuwania wyników pomiarów, więc wyników nie da się zmienić nawet z tokenem.

**Przed czym chroni:** przed zmianą konfiguracji przez osobę, która wysyła żądania bezpośrednio do API
(np. `curl`), z pominięciem interfejsu, oraz przed użyciem przechwyconego tokenu po wylogowaniu lub wygaśnięciu.

### 7.2. Klucze API czujników przechowywane jako skrót (T5.5)

**Co:** przy rejestracji czujnika serwer losuje klucz `secrets.token_hex(32)` (64 znaki szesnastkowe, 256 bitów),
zapisuje w bazie tylko jego skrót SHA-256 i zwraca klucz jeden raz, w odpowiedzi na `POST /api/sensors`.
Lista i odczyt czujnika nie zawierają klucza; interfejs pokazuje go tylko bezpośrednio po rejestracji.
Wynik przesłany przez czujnik jest przyjmowany po porównaniu skrótu klucza z nagłówka `X-API-Key` ze skrótem w bazie.
Wyrejestrowanie usuwa wiersz czujnika, więc jego klucz natychmiast przestaje działać.

**Gdzie w kodzie:**

- `backend/app/security.py`, funkcje `new_secret`, `sha256` i `current_sensor`,
- `backend/app/routers/sensors.py`, funkcja `register_sensor` – jedyne miejsce, które zwraca klucz,
- `backend/app/schemas.py`, model `SensorOut` – bez pola klucza,
- `backend/schema.sql`, kolumna `sensors.api_key_hash`,
- `frontend/src/components/SensorAdmin.jsx` – jednorazowe wyświetlenie klucza.

**Przed czym chroni:** wyciek bazy danych lub kopii zapasowej nie ujawnia kluczy, więc nie pozwala wysyłać
fałszywych wyników w imieniu czujników. Losowy klucz o długości 256 bitów nie może zostać odgadnięty,
a SHA-256 wystarcza, bo (inaczej niż hasło) klucz nie jest wybierany przez człowieka.

## 8. Rozszerzenia kontraktu API

Dodatkowa ścieżka (rozszerzenie: aktualizacja wykresu w czasie rzeczywistym):

- `GET /api/measurements/stream` – publiczny strumień Server-Sent Events (`text/event-stream`). Każdy nowo przyjęty
  wynik jest wysyłany jako zdarzenie `measurement` z danymi w tym samym formacie co `GET /api/measurements/{id}`;
  odrzucone wyniki nie trafiają do strumienia. Co 15 s serwer wysyła komentarz podtrzymujący połączenie.
  Interfejs nasłuchuje strumienia (`EventSource`) i dopisuje do wykresu i tabeli wyniki mieszczące się w wybranym
  przedziale czasu. Kanał działa w obrębie jednego procesu serwera (`backend/app/live.py`), tak jak API jest wdrożone.

Implementacja nie dodaje własnych pól; korzysta z opcjonalnych pól opisanych w kontrakcie:

- `icon` serii – nazwa kształtu punktu na wykresie (`circle`, `rect`, `triangle`, `rectRot`, `star`),
- `unit` serii – jednostka wyświetlana w tabeli i na wykresie (`°C`),
- `sensorId` wyniku – czujnik, który przesłał wynik (`null` po wyrejestrowaniu czujnika).

Dodatkowa reguła walidacji: wynik ze znacznikiem czasu późniejszym niż 5 minut od bieżącego czasu serwera
jest odrzucany kodem 422.

## 9. Deklaracja użycia narzędzi AI

Do realizacji projektu użyto asystenta Claude Code (Anthropic) do generowania kodu
backendu, frontendu i generatora danych, konfiguracji wdrożenia oraz projektu tej dokumentacji.
Wszystkie zmiany były przeglądane, uruchamiane i testowane przez autora (skrypt testów prowadzącego,
ręczne testy interfejsu, audyt Lighthouse).
