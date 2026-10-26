# PROJECT STATE – READ THIS FIRST

Tento súbor je **centrálny zdroj aktuálneho kontextu projektu** pre oboch členov tímu aj AI asistentov.

Pred prácou na projekte:
1. prečítaj tento súbor,
2. skontroluj `README.md`,
3. pri architektonickej zmene skontroluj `docs/DECISIONS.md`.

Po každom dokončenom kroku sa musí tento súbor aktualizovať.

---

## Aktuálna verzia

**0.1.0 – minimálna FastAPI aplikácia**

Aktualizované: **2026-10-26**

## Aktuálny cieľ projektu

BranchDesk je pracovná doména pre semestrálny projekt z Distribuovaného spracovania dát.

Cieľom je vytvoriť tri autonómne uzly distribuovaného systému. Každý uzol bude mať:
- rovnakú aplikáciu,
- odlišné `NODE_ID`,
- vlastnú PostgreSQL databázu,
- vlastný persistentný volume,
- synchronizačný mechanizmus.

Neskôr musí systém podporovať offline prácu, durable pending operácie, retry, idempotenciu a automatickú synchronizáciu po obnovení spojenia.

---

## Stav práce

### Etapa 0 – projekt a spoločný kontext

- [x] GitHub repository vytvorený
- [x] základná štruktúra repozitára
- [x] README
- [x] architektonický návrh
- [x] KNOW-HOW cheat-sheet
- [x] PROJECT_LOG
- [x] DECISIONS
- [x] spoločný kontext pre ľudí a AI – tento súbor
- [x] pravidlá pre AI asistentov v `AGENTS.md`

### Etapa 1 – minimálne API

- [x] Python package `app`
- [x] FastAPI aplikácia
- [x] `GET /`
- [x] `GET /health`
- [x] `NODE_ID` čítané z environment variable
- [x] automatické smoke testy
- [x] testy overené príkazom `python -m pytest -q`
- [x] lokálne spustenie potvrdené Adamom
- [ ] lokálne spustenie potvrdené druhým členom tímu
- [x] Docker image a Compose konfigurácia pre jedno API
- [x] Docker build a spustenie jedného API potvrdené Adamom

### Etapa 2 – databáza a tickety

- [ ] PostgreSQL
- [ ] SQLAlchemy
- [ ] Alembic migrácie
- [ ] model `Ticket`
- [ ] vytvorenie ticketu
- [ ] zoznam ticketov
- [ ] detail ticketu
- [ ] úprava ticketu
- [ ] základné DB testy

### Neskoršie etapy

- [x] Dockerizácia jedného API uzla (zatiaľ bez databázy)
- [x] tri oddelené persistentné SQLite volumes – po jednom na uzol
- [x] tri lokálne uzly cez Docker Compose, každý s vlastným SQLite DB volume
- [x] Compose konfigurácia peer URL pre node-to-node komunikáciu
- [ ] outbox
- [ ] sync worker
- [ ] retry
- [ ] idempotencia
- [ ] offline node + reconnect
- [ ] conflict handling
- [ ] health panel
- [ ] tri VM / Docker hosty – požiadavka pre plné hodnotenie
- [x] Docker Swarm stack override s Overlay network a placement constraints
- [ ] nasadenie a overenie Docker Swarm + overlay network na troch hostiteľoch
- [ ] centralizované logovanie
- [ ] CI/CD

PostgreSQL zostáva cieľom Etapy 2; súčasná aplikácia stále používa SQLite.
Compose preto perzistuje tri samostatné SQLite databázy a nepripája PostgreSQL.
Lokálne tri kontajnery sú iba základná simulácia. Plné multi-host overenie
vyžaduje tri VM alebo samostatné Docker hosty v jednom Swarm clustri.

---

## Čo je momentálne implementované

### `GET /`

Slúži iba ako jednoduché potvrdenie, že API beží.

Očakávaná odpoveď:

```json
{
  "service": "BranchDesk",
  "message": "BranchDesk API is running.",
  "docs": "/docs"
}
```

### `GET /health`

Vracia základný runtime stav uzla.

Pri lokálnom vývoji bez nastavenej premennej:

```json
{
  "status": "ok",
  "service": "branchdesk",
  "node_id": "local-dev"
}
```

Ak nastavíme napríklad:

```text
NODE_ID=node1
```

endpoint vráti `node1`.

Zatiaľ ide iba o **aplikačný health check**. Kontrola databázy pribudne po pridaní PostgreSQL.

### `GET /stations`

Vracia zoznam nabíjacích staníc z lokálnej SQLite databázy (`charging_stations`). Pri štarte aplikácie sa tabuľka automaticky vytvorí a naplní počiatočnými 2 stanicami:
- `OC Central Ultra` (CCS / Ultra-Fast, 150 kW, status: free)
- `Landererova Normal` (Type 2 / AC, 22 kW, status: charging)

### CRUD operácie staníc (`/stations`)

- `GET /stations` – zoznam všetkých staníc
- `GET /stations/{station_id}` – detail konkrétnej stanice (alebo 404)
- `POST /stations` – vytvorenie novej stanice (status 201)
- `PATCH /stations/{station_id}/status` – úprava stavu stanice (`free`, `charging`, `offline`, `reserved`)
- `DELETE /stations/{station_id}` – odstránenie stanice

### `GET /dashboard` a `GET /nodes/status`

- `GET /dashboard` – interaktívne používateľské webové rozhranie (GUI) na správu nabíjacích staníc, pridávanie nových staníc a monitorovanie stavu uzlov.
- `GET /nodes/status` – endpoint monitorujúci stav všetkých 3 uzlov a ich databáz.

### Outbox a Synchronizácia (`/sync`)

- `POST /sync/apply` – idempotentné prijatie a spracovanie replikačnej operácie z iného uzla (s kontrolou `applied_operations` pre vylúčenie duplicity).
- `POST /sync/flush` – manuálne alebo automatické odoslanie čakajúcich zmien z `sync_outbox` do online peer uzlov.
- `GET /sync/status` – štatistiky čakajúcich (`pending`), úspešne doručených (`delivered`) a prijatých (`applied`) operácií.

---

## Ako projekt spustiť – Windows PowerShell

Z koreňa repozitára:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
$env:NODE_ID="node1"
python -m uvicorn app.main:app --reload
```

API bude dostupné na:

```text
http://127.0.0.1:8000
```

Dashboard (GUI):

```text
http://127.0.0.1:8000/dashboard
```

Health:

```text
http://127.0.0.1:8000/health
```

Stanice:

```text
http://127.0.0.1:8000/stations
```

Automatická FastAPI dokumentácia:

```text
http://127.0.0.1:8000/docs
```

## Ako projekt spustiť – Linux/macOS

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
export NODE_ID=node1
python -m uvicorn app.main:app --reload
```

---

## Ako spustiť testy

```bash
python -m pytest -v
```

Aktuálne očakávanie:

```text
14 passed
```

Dňa 2026-10-05 boli testy (health check, CRUD testy staníc, dashboard HTML, cluster nodes status, durable outbox logging, idempotent sync apply a sync flush) úspešne spustené v pomocnom vývojovom prostredí.

---

## Aktuálna štruktúra relevantná pre runtime

```text
app/
├── __init__.py
├── db.py
├── main.py
├── api/
│   ├── __init__.py
│   └── health.py
├── models/
│   ├── __init__.py
│   ├── station.py
│   └── sync.py
├── services/
│   ├── __init__.py
│   └── sync.py
└── templates/
    └── dashboard.html

tests/
├── conftest.py
├── test_health.py
├── test_stations.py
└── test_sync.py

requirements.txt
.env.example
```

### Docker Compose – tri lokálne uzly

Z koreňa repozitára po spustení Docker Desktop:

```powershell
docker compose -f docker/docker-compose.yml up --build -d
```

NODE1 počúva na `http://127.0.0.1:8001`, NODE2 na
`http://127.0.0.1:8002` a NODE3 na `http://127.0.0.1:8003`. Každý má
samostatný volume s SQLite súborom `stations.db`; zastavenie zachová dáta:

```powershell
docker compose -f docker/docker-compose.yml down
```

`docker compose down -v` databázové volumes odstráni.

### Overené 2026-10-26 na Adamovom PC (jedno API)

- Docker image sa úspešne postavil cez `build --no-cache`.
- Compose kontajner bol v stave `Up`.
- `GET /` vrátil BranchDesk odpoveď.
- `GET /health` vrátil `status=ok`, `service=branchdesk`, `node_id=node1`.
- `GET /docs` vrátil HTTP `200 OK` a Swagger HTML.

### Docker Swarm – Overlay network

Overlay sieť a Swarm placement konfigurácia sú v
`docker/docker-compose.swarm.yml`. Priprav cluster, označ hosty štítkom
`branchdesk-node=node1|node2|node3`, vytvor overlay sieť, nastav
`BRANCHDESK_IMAGE` na image v registri dostupnom všetkým hostom a nasaď:

```powershell
docker stack deploy -c docker/docker-compose.yml -c docker/docker-compose.swarm.yml branchdesk
```

Compose/Swarm YAML validácia je potrebná ešte pred nasadením. Samotný multi-host
beh a prežitie výpadku hostiteľa zatiaľ neboli človekom ani nástrojom
overené. SQLite volumes sú lokálne pre hostiteľa; placement constraints
zabraňujú presunu databázy na iný host, ale neposkytujú zálohovanie.

Overenie v AI nástrojovom prostredí: `docker compose config --quiet` aj zlúčený
`docker stack config` prešli; `python -m pytest -q` skončilo výsledkom
`14 passed, 1 warning`. Kontajnery ani multi-host Swarm stack neboli spustené.
Spustenie na počítačoch členov tímu zatiaľ nie je potvrdené.

---

## Predpokladaný ďalší postup práce

Najbližší väčší krok je **Etapa 2 – PostgreSQL databáza a CRUD ticketov**.

Keďže Docker Compose už reálne funguje, databázu budeme pridávať priamo do Compose namiesto dočasného samostatného lokálneho PostgreSQL.

Predbežný postup:

1. doplniť SQLAlchemy, PostgreSQL driver a konfiguračnú vrstvu,
2. pridať PostgreSQL service do Compose,
3. pridať persistentný DB volume,
4. vytvoriť DB engine/session,
5. navrhnúť minimálny model `Ticket`,
6. zaviesť Alembic,
7. vytvoriť prvú migráciu,
8. pridať REST CRUD endpointy,
9. doplniť DB a API testy,
10. overiť persistence cez reštart kontajnerov,
11. aktualizovať PROJECT_STATE, PROJECT_LOG a KNOW-HOW.

Až po stabilnom lokálnom CRUD nahradíme súčasné SQLite úložiská plánovanou
PostgreSQL integráciou a jej migráciami.

---

## Otvorené rozhodnutia – zatiaľ NEMENIŤ bez zápisu do DECISIONS

- presný model konfliktov medzi offline uzlami,
- Last Write Wins vs. logické hodiny / iný mechanizmus,
- presná štruktúra sync payloadu,
- finálna podoba dashboardu,
- spôsob multi-host nasadenia.

---

## Spôsob spolupráce

Tím zatiaľ používa **jeden hlavný branch `main`**.

Pred začiatkom práce:

```bash
git switch main
git pull
```

Po logickom kroku:

```bash
git add .
git commit -m "feat: stručný popis"
git push
```

Ak Git odmietne push preto, že sa `main` medzičasom zmenil:

```bash
git pull --rebase
```

následne vyriešiť prípadné konflikty, znova spustiť testy a až potom pushnúť.

---

## Povinný handoff po každom kroku

Každý človek alebo AI asistent, ktorý dokončí logický krok, má:

- [ ] aktualizovať checkboxy v tomto súbore,
- [ ] zapísať aktuálny spôsob spustenia,
- [ ] uviesť, čo bolo reálne otestované,
- [ ] aktualizovať sekciu „Predpokladaný ďalší postup práce“,
- [ ] pridať záznam do `docs/PROJECT_LOG.md`,
- [ ] pri novom pojme doplniť `docs/02-know-how.md`,
- [ ] pri architektonickom rozhodnutí doplniť `docs/DECISIONS.md`.

Takto má ďalší človek alebo AI pokračovať z repozitára bez potreby poznať predchádzajúci chat.
