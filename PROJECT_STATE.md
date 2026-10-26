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
- [ ] persistentný DB volume
- [ ] tri lokálne uzly
- [ ] node-to-node komunikácia
- [ ] outbox
- [ ] sync worker
- [ ] retry
- [ ] idempotencia
- [ ] offline node + reconnect
- [ ] conflict handling
- [ ] health panel
- [ ] tri VM / Docker hosty
- [ ] Docker Swarm + overlay network
- [ ] centralizované logovanie
- [ ] CI/CD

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

API:
- `http://127.0.0.1:8000`
- health: `http://127.0.0.1:8000/health`
- Swagger: `http://127.0.0.1:8000/docs`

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
python -m pytest -q
```

Aktuálne očakávanie:

```text
2 passed
```

Dňa 2026-09-29 boli oba testy úspešne spustené v pomocnom vývojovom prostredí.

---

## Docker Compose – jedno API

Z koreňa repozitára po spustení Docker Desktop:

```powershell
docker compose -f docker/docker-compose.yml up --build -d
```

Overenie:

```powershell
docker compose -f docker/docker-compose.yml ps
Invoke-RestMethod http://127.0.0.1:8000/
Invoke-RestMethod http://127.0.0.1:8000/health
Invoke-WebRequest http://127.0.0.1:8000/docs -UseBasicParsing
```

Zastavenie:

```powershell
docker compose -f docker/docker-compose.yml down
```

### Overené 2026-10-26 na Adamovom PC

- Docker image sa úspešne postavil cez `build --no-cache`.
- Compose kontajner `docker-branchdesk-1` bol v stave `Up`.
- port mapping bol `8000:8000`.
- `GET /` vrátil BranchDesk odpoveď.
- `GET /health` vrátil `status=ok`, `service=branchdesk`, `node_id=node1`.
- `GET /docs` vrátil HTTP `200 OK` a Swagger HTML.
- Uvicorn log potvrdil všetky tri requesty ako `200 OK`.

Compose stále spúšťa iba API; PostgreSQL ani ďalšie uzly zatiaľ nie sú zahrnuté.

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

Po stabilnom jednom uzle s DB prejdeme na tri lokálne uzly.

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
