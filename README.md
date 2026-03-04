# Address Book API

A RESTful address book service built with FastAPI, SQLAlchemy, and SQLite. Includes a lightweight browser UI so you can manage addresses without touching the terminal.

---

## What it does

- **CRUD** — create, read, update (partial), and delete addresses
- **Coordinates** — every address stores latitude and longitude
- **Proximity search** — find all addresses within X kilometres of any point
- **Browser UI** — no Swagger required, just open http://localhost:8000
- **Validation** — bad inputs are rejected at the API boundary
- **Logging** — meaningful log lines throughout, not just a config block

---

## Project layout

```
address_book/
├── app/
│   ├── api/v1/
│   │   └── addresses.py      # Route handlers (thin, no business logic)
│   ├── core/
│   │   ├── config.py         # Settings loaded from .env
│   │   └── logging.py        # Logging setup
│   ├── db/
│   │   └── session.py        # Engine, session factory, get_db dependency
│   ├── models/
│   │   └── address.py        # SQLAlchemy ORM model
│   ├── schemas/
│   │   └── address.py        # Pydantic request / response models
│   └── services/
│       └── address_service.py  # All business logic lives here
├── ui/
│   └── index.html            # Single-file browser UI
├── tests/
│   └── test_addresses.py     # pytest test suite
├── main.py                   # App factory and entry point
├── requirements.txt
├── .env.example
├── Dockerfile
└── docker-compose.yml
```

---

## Running locally (Windows)

**Step 1 — clone and enter the project**
```cmd
cd address_book
```

**Step 2 — create a virtual environment**
```cmd
python -m venv .venv
.venv\Scripts\activate
```

**Step 3 — install dependencies**
```cmd
pip install -r requirements.txt
```

**Step 4 — set up environment variables**
```cmd
copy .env.example .env
```
The defaults work out of the box — no edits needed for local development.

**Step 5 — start the server**
```cmd
uvicorn main:app --reload
```

The app is now running at **http://localhost:8000**

| URL | What's there |
|-----|-------------|
| http://localhost:8000 | Browser UI |
| http://localhost:8000/docs | Swagger / OpenAPI |
| http://localhost:8000/redoc | ReDoc |
| http://localhost:8000/health | Health check |

---

## Running locally (macOS / Linux)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn main:app --reload
```

---

## Running with Docker

```bash
docker compose up --build
```

---

## Running tests

```bash
pytest tests/ -v
```

Tests use an in-memory SQLite database so there's nothing to set up and nothing left behind.

---

## API reference

All endpoints live under `/api/v1/addresses`.

### Create an address
```
POST /api/v1/addresses/
```
```json
{
  "street": "1600 Amphitheatre Parkway",
  "city": "Mountain View",
  "state": "California",
  "country": "United States",
  "postal_code": "94043",
  "latitude": 37.4224,
  "longitude": -122.0840
}
```
`postal_code` is optional. All other fields are required.

---

### List addresses
```
GET /api/v1/addresses/?skip=0&limit=100
```

---

### Get one address
```
GET /api/v1/addresses/{id}
```

---

### Update an address
```
PATCH /api/v1/addresses/{id}
```
Send only the fields you want to change — everything else stays the same.

---

### Delete an address
```
DELETE /api/v1/addresses/{id}
```
Returns `204 No Content` on success.

---

### Proximity search
```
GET /api/v1/addresses/nearby/search?latitude=37.42&longitude=-122.08&distance_km=10
```

| Parameter | Type | Description |
|-----------|------|-------------|
| `latitude` | float | Origin point latitude (-90 to 90) |
| `longitude` | float | Origin point longitude (-180 to 180) |
| `distance_km` | float | Search radius in kilometres (must be > 0) |

Returns all addresses within `distance_km` of the given coordinates. Distance is calculated using `geopy`'s geodesic algorithm, which accounts for the Earth's ellipsoidal shape.

---

## Configuration

Stored in `.env` (copy from `.env.example`):

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `sqlite:///./address_book.db` | SQLAlchemy connection string |
| `APP_ENV` | `development` | Environment label |
| `LOG_LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING`, or `ERROR` |

---

## Design notes

**Why geopy instead of a manual formula?**  
The Haversine formula treats the Earth as a perfect sphere. `geopy.distance.geodesic` uses the WGS-84 ellipsoid, which is more accurate — and it's a well-tested library rather than math copied from Stack Overflow.

**Why PATCH instead of PUT for updates?**  
PUT replaces the entire resource and requires the caller to send every field. PATCH is better for "just update the city" type of requests, which is the typical use case for an address editor.

**Why no Alembic migrations?**  
`Base.metadata.create_all()` is sufficient for a single-developer project with no production data to protect. A real deployment would add Alembic so schema changes can be applied safely without dropping tables.

