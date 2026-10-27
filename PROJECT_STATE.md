# PROJECT STATE – READ THIS FIRST

Tento súbor je **centrálny zdroj aktuálneho kontextu projektu** pre oboch členov tímu aj AI asistentov.

Pred prácou na projekte:
1. prečítaj tento súbor,
2. skontroluj `README.md`,
3. pri architektonickej zmene skontroluj `docs/DECISIONS.md`.

Po každom dokončenom kroku sa musí tento súbor aktualizovať.

---

## Aktuálna verzia

**0.3.0 – PostgreSQL + Alembic + simulácia sieťovej izolácie**

Aktualizované: **2026-10-27**

## Aktuálny cieľ projektu

`BranchDesk` je pracovný názov aplikácie. Implementovaná demo doména je správa nabíjacích staníc pre semestrálny projekt z Distribuovaného spracovania dát.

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

### Etapa 2 – databáza a nabíjacie stanice

- [x] PostgreSQL ako produkčný Docker backend
- [x] samostatný PostgreSQL kontajner pre NODE1, NODE2 a NODE3
- [x] samostatný persistentný PostgreSQL volume pre každý uzol
- [x] SQLAlchemy databázová vrstva
- [x] Psycopg 3 PostgreSQL driver
- [x] CRUD model/doména nabíjacích staníc
- [x] CRUD endpointy nabíjacích staníc
- [x] DB health informácia v `GET /health`
- [x] automatické testy na izolovanom SQLite backende
- [x] Alembic migrácie
- [x] PostgreSQL Compose runtime potvrdený Adamom
- [ ] persistence PostgreSQL dát potvrdená po `docker compose down/up`

### Neskoršie etapy

- [x] Dockerizácia jedného API uzla (zatiaľ bez databázy)
- [x] tri oddelené persistentné PostgreSQL volumes – po jednom na uzol
- [x] tri lokálne API uzly cez Docker Compose
- [x] tri samostatné PostgreSQL DB kontajnery cez Docker Compose
- [x] Compose konfigurácia peer URL pre node-to-node komunikáciu
- [x] durable outbox
- [x] background sync worker
- [x] retry pending operácií
- [x] idempotentné prijatie operácií
- [x] UI/API mechanizmus simulovanej sieťovej izolácie uzla
- [ ] offline node + reconnect manuálne overené na reálnom Compose
- [ ] conflict handling
- [x] health/dashboard panel
- [ ] tri VM / Docker hosty – požiadavka pre plné hodnotenie
- [x] Docker Swarm stack override s Overlay network a placement constraints
- [ ] nasadenie a overenie Docker Swarm + overlay network na troch hostiteľoch
- [ ] centralizované logovanie
- [ ] CI/CD

Docker Compose teraz obsahuje 6 služieb: NODE1/NODE2/NODE3 a ku každému
samostatný PostgreSQL kontajner. Produkčný Docker runtime používa PostgreSQL.
SQLite ostáva iba ako jednoduchý fallback pri priamom lokálnom spustení bez
DATABASE_URL a ako izolovaný backend automatických testov.

Lokálna Compose konfigurácia je základná simulácia. Plné multi-host overenie
stále vyžaduje tri VM alebo samostatné Docker hosty v jednom Swarm clustri.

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

`/health` teraz kontroluje aj databázu a vracia `database` a
`database_backend` (napr. `postgresql` alebo `sqlite`).

### `GET /stations`

Vracia zoznam nabíjacích staníc z lokálnej databázy uzla (`charging_stations`).
V Docker Compose je databázou PostgreSQL; pri priamom vývoji bez
`DATABASE_URL` sa použije SQLite fallback. Pri štarte aplikácie sa tabuľka automaticky vytvorí a naplní počiatočnými 2 stanicami:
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


### Simulácia výpadku / network partition

Dashboard každého uzla má tlačidlo **Izolovať uzol / Pripojiť uzol**.

Simulovaná izolácia:
- nechá API a lokálny PostgreSQL bežať,
- dovolí lokálny CRUD,
- zastaví outbound sync worker,
- odmietne inbound `POST /sync/apply`,
- nechá nové operácie v durable outboxe ako `pending`,
- po reconnecte okamžite skúsi pending operácie odoslať.

Endpointy:
- `GET /simulation/status`
- `POST /simulation/isolation` s JSON `{"enabled": true|false}`

Toto je odporúčaný demo scenár pre požiadavku „uzol je odpojený, ale lokálna
práca pokračuje“. Tvrdý stop API alebo PostgreSQL testuje iný typ poruchy.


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

Aktuálne je definovaných **16 testov** vrátane simulovanej izolácie a Alembic
baseline migrácie.

Posledný úplný automatický beh pred týmito dvoma novými testami bol
`14 passed`. Po `git pull` treba lokálne spustiť:

```bash
python -m pytest -q
```

a potvrdiť výsledok `16 passed`.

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
`http://127.0.0.1:8002` a NODE3 na `http://127.0.0.1:8003`.

Compose spúšťa 6 služieb:

```text
node1     -> node1-db (PostgreSQL)
node2     -> node2-db (PostgreSQL)
node3     -> node3-db (PostgreSQL)
```

Každý PostgreSQL kontajner má vlastný pomenovaný volume; `down` dáta zachová:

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
beh a prežitie výpadku hostiteľa zatiaľ neboli človekom overené. PostgreSQL
volumes sú lokálne pre hostiteľa; placement constraints držia API a jeho DB na
rovnakom označenom Swarm hoste, ale neposkytujú zálohovanie.

Overenie v AI nástrojovom prostredí: `docker compose config --quiet` aj zlúčený
`docker stack config` prešli; `python -m pytest -q` skončilo výsledkom
`14 passed, 1 warning`. Kontajnery ani multi-host Swarm stack neboli spustené.
Spustenie na počítačoch členov tímu zatiaľ nie je potvrdené.

---

## Predpokladaný ďalší postup práce

PostgreSQL runtime je potvrdený Adamom a Alembic baseline je implementovaný.

Najbližšie overenie:

1. `git pull`,
2. rebuild cez `docker compose -f docker/docker-compose.yml up --build -d`,
3. `python -m pytest -q` -> očakávané `16 passed`,
4. na každom uzle overiť `alembic current` a revision `20261027_0001`,
5. na NODE3 kliknúť **Izolovať uzol**,
6. počas izolácie vytvoriť lokálnu stanicu na NODE3,
7. overiť, že NODE1/NODE2 ju ešte nemajú a NODE3 má pending outbox,
8. kliknúť **Pripojiť uzol** a overiť automatické doručenie,
9. následne overiť persistence cez `docker compose down` / `up -d`,
10. potom riešiť konflikt dvoch offline zmien toho istého `station_code`.

Automatické testy ostávajú na izolovanom SQLite backende; reálny PostgreSQL,
Docker networking a reconnect scenár sa overujú samostatným Compose smoke testom.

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


---

### Known issue fixed: PostgreSQL 18 volume path

Pri prvom PostgreSQL Compose štarte na Adamovom PC padli DB služby, pretože
`postgres:18-alpine` už nepoužíva historický volume mount
`/var/lib/postgresql/data`.

Opravené v `main`:
- PostgreSQL 18 volume mount je teraz `/var/lib/postgresql`,
- `PGDATA` si image spravuje na `/var/lib/postgresql/18/docker`.

Keďže neúspešný prvý štart vytvoril iba nové prázdne/nepoužiteľné volumes,
pred ďalším pokusom na Adamovom PC vykonať:

```powershell
git pull
docker compose -f docker/docker-compose.yml down -v
docker compose -f docker/docker-compose.yml up --build -d
docker compose -f docker/docker-compose.yml ps
```

Očakávanie:
- `node1-db`, `node2-db`, `node3-db` = `healthy`,
- `node1`, `node2`, `node3` = `Up`.

Až po tomto overení označiť PostgreSQL Compose runtime ako potvrdený človekom.
