# DSD-projekt-AO

Semestrálny projekt z predmetu **Distribuované spracovanie dát**.

## Téma

**Variant 2: Kontajnerizovaný distribuovaný informačný systém**

Projekt používa názov **BranchDesk**; aktuálna implementovaná demo doména je distribuovaná správa **nabíjacích staníc** na troch uzloch.

> **Pred začiatkom práce si prečítaj [PROJECT_STATE.md](PROJECT_STATE.md).**  
> Obsahuje aktuálny stav, checkboxy, spôsob spustenia, testovania, ďalší plán a handoff informácie pre ľudí aj AI asistentov.

## Aktuálne funguje

- FastAPI aplikácia,
- `GET /`,
- `GET /health`,
- identita uzla cez environment variable `NODE_ID`,
- automatické smoke testy,
- spustenie troch API uzlov v Docker Compose,
- samostatný PostgreSQL kontajner a persistentný volume pre každý uzol,
- SQLAlchemy databázová vrstva,
- durable outbox + idempotentná synchronizácia,
- farebné rozlíšenie NODE1/NODE2/NODE3 v dashboarde,
- demo tlačidlo na sieťovú izoláciu/reconnect uzla,
- Alembic verzovanie databázovej schémy.

## Rýchle lokálne spustenie – Windows PowerShell

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
$env:NODE_ID="node1"
python -m uvicorn app.main:app --reload
```

Potom:
- API: `http://127.0.0.1:8000`
- health: `http://127.0.0.1:8000/health`
- Swagger UI: `http://127.0.0.1:8000/docs`

Testy:

```bash
python -m pytest -q
```

## Spustenie troch uzlov cez Docker Compose – Windows PowerShell

Spusti Docker Desktop, potom z koreňa repozitára:

```powershell
docker compose -f docker/docker-compose.yml up --build -d
```

Uzly budú dostupné na:

- NODE1: `http://127.0.0.1:8001`
- NODE2: `http://127.0.0.1:8002`
- NODE3: `http://127.0.0.1:8003`

Compose spúšťa spolu 6 služieb:

```text
node1 -> node1-db (PostgreSQL)
node2 -> node2-db (PostgreSQL)
node3 -> node3-db (PostgreSQL)
```

Každá DB má vlastný pomenovaný Docker volume. Zastavenie bez odstránenia
volumes:

```powershell
docker compose -f docker/docker-compose.yml down
```

Produkčný Docker runtime používa PostgreSQL cez SQLAlchemy + Psycopg 3.
SQLite ostáva iba ako fallback pri priamom lokálnom spustení bez
`DATABASE_URL` a ako izolovaný backend testov. `docker compose down -v`
odstráni PostgreSQL volumes aj ich dáta.

Táto konfigurácia je základná simulácia troch uzlov na jednom počítači.
Overuje viacero inštancií aplikácie, ale nie multi-host sieťovanie; sama osebe
nepredstavuje plnohodnotné nasadenie pre hodnotenie.

## Demo sieťového výpadku

Otvor dashboard ľubovoľného uzla a klikni **Izolovať uzol**.

- NODE1 má oranžový akcent,
- NODE2 modrý,
- NODE3 zelený.

Izolácia nechá lokálny API + PostgreSQL bežať, ale pozastaví replikáciu. Vytvor
počas izolácie novú stanicu; ostatné uzly ju zatiaľ neuvidia a outbox ukáže
pending operácie. Po kliknutí **Pripojiť uzol** sa pending zmeny automaticky
odošlú.

Toto je preferovaný scenár pre požiadavku „odpojenie uzla, lokálna práca
pokračuje“.

## Docker Swarm a Overlay sieť

Pre požadované multi-host nasadenie na troch VM alebo Docker hostiteľoch je
pripravený override
`docker/docker-compose.swarm.yml`. Na troch Swarm uzloch nastav štítky
`branchdesk-node=node1`, `branchdesk-node=node2` a `branchdesk-node=node3`,
aby každý uzol služby ostal na vlastnom hostiteľovi so svojím lokálnym
persistentným volume. Docker Swarm overlay network umožní kontajnerom
komunikovať naprieč hostiteľmi. Vytvor sieť a publikuj rovnaký image do
registra, ktorý je dostupný všetkým Swarm uzlom:

```powershell
docker network create --driver overlay --attachable branchdesk-overlay
$env:BRANCHDESK_IMAGE="ghcr.io/OWNER/branchdesk:latest"
docker build -f docker/Dockerfile -t $env:BRANCHDESK_IMAGE .
docker push $env:BRANCHDESK_IMAGE
docker stack deploy -c docker/docker-compose.yml -c docker/docker-compose.swarm.yml branchdesk
```

`OWNER` nahraď účtom alebo organizáciou v registri. Návod na inicializáciu
Swarmu a označenie uzlov je v
[docs/03-development-setup.md](docs/03-development-setup.md). Swarm konfigurácia
ani multi-host persistencia zatiaľ neboli overené na reálnom klastri.

## Predbežný stack

- Python + FastAPI
- PostgreSQL
- SQLAlchemy
- Alembic
- REST synchronizácia + aplikačný outbox
- Docker + Docker Compose
- neskôr Docker Swarm + overlay network
- neskôr centralizované logovanie a CI/CD

## Spolupráca

Aktuálne používame jeden spoločný branch **`main`**.

Pred prácou:

```bash
git switch main
git pull
```

Po dokončení logického kroku:

```bash
git add .
git commit -m "feat: stručný popis"
git push
```

Ak sa `main` medzičasom zmenil, najprv zosynchronizovať zmeny a až potom pushovať.

## Dokumentácia

- `PROJECT_STATE.md` – **aktuálny zdroj pravdy; čítať ako prvý**
- `AGENTS.md` – pravidlá pre AI asistentov
- `docs/00-project-overview.md` – cieľ a roadmapa
- `docs/01-architecture.md` – architektúra
- `docs/02-know-how.md` – technický cheat-sheet
- `docs/03-development-setup.md` – lokálny setup
- `docs/PROJECT_LOG.md` – chronologická história
- `docs/DECISIONS.md` – architektonické rozhodnutia
