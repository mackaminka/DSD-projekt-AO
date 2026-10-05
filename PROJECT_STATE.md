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

Aktualizované: **2026-09-29**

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
- [ ] lokálne spustenie potvrdené Adamom
- [ ] lokálne spustenie potvrdené druhým členom tímu
- [x] Docker image a Compose konfigurácia pre jedno API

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

API bude dostupné na:

```text
http://127.0.0.1:8000
```

Health:

```text
http://127.0.0.1:8000/health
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

Z koreňa repozitára:

```bash
python -m pytest -q
```

Aktuálne očakávanie:

```text
2 passed
```

Dňa 2026-09-29 boli oba testy úspešne spustené v pomocnom vývojovom prostredí.

Dôležité: používame `python -m pytest`, nie iba `pytest`, aby bol koreň projektu spoľahlivo v Python import path aj v prostrediach, kde standalone `pytest` príkaz nastaví cestu inak.

---

## Aktuálna štruktúra relevantná pre runtime

```text
app/
├── __init__.py
├── main.py
└── api/
    ├── __init__.py
    └── health.py

tests/
└── test_health.py

requirements.txt
.env.example
```

### Docker Compose – jedno API

Z koreňa repozitára po spustení Docker Desktop:

```powershell
docker compose -f docker/docker-compose.yml up --build -d
```

API bude na `http://127.0.0.1:8000`; predvolený `NODE_ID` je `node1`.
Zastavenie:

```powershell
docker compose -f docker/docker-compose.yml down
```

Compose zatiaľ nespúšťa PostgreSQL ani ďalšie uzly.

Overenie v AI nástrojovom prostredí: `docker compose config --quiet` prešlo.
Build a spustenie kontajnera sa nepodarilo overiť, pretože Docker Desktop engine
nebežal. Testy aplikácie neboli spustené; použitý terminálový Python nemal
dostupný modul `pytest`. Spustenie na počítačoch členov tímu zatiaľ nie je
potvrdené.

---

## Predpokladaný ďalší postup práce

Najbližší väčší krok je **Etapa 2 – lokálna PostgreSQL databáza a CRUD ticketov**.
Dockerizované jedno API je pripravené, no zatiaľ neobsahuje databázu.

Predbežný postup:

1. doplniť SQLAlchemy a PostgreSQL driver,
2. zaviesť centrálnu konfiguráciu aplikácie,
3. vytvoriť DB session/engine,
4. navrhnúť minimálny model `Ticket`,
5. zaviesť Alembic,
6. vytvoriť prvú migráciu,
7. pridať REST endpointy pre tickety,
8. doplniť testy,
9. aktualizovať tento súbor, PROJECT_LOG a KNOW-HOW.

Až po stabilnom lokálnom CRUD pôjdeme na Dockerizáciu databázy a aplikácie.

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

Pri paralelnej práci sa odporúča dohodnúť, kto práve mení ktoré súbory. Branches môžeme zaviesť neskôr, ak začne byť súbežná práca problematická.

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
