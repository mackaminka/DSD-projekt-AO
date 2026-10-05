# DSD-projekt-AO

Semestrálny projekt z predmetu **Distribuované spracovanie dát**.

## Téma

**Variant 2: Kontajnerizovaný distribuovaný informačný systém**

Pracovná aplikačná doména je **BranchDesk** – jednoduchý distribuovaný systém servisných požiadaviek pre viacero pobočiek.

> **Pred začiatkom práce si prečítaj [PROJECT_STATE.md](PROJECT_STATE.md).**  
> Obsahuje aktuálny stav, checkboxy, spôsob spustenia, testovania, ďalší plán a handoff informácie pre ľudí aj AI asistentov.

## Aktuálne funguje

- FastAPI aplikácia,
- `GET /`,
- `GET /health`,
- identita uzla cez environment variable `NODE_ID`,
- automatické smoke testy,
- spustenie API v Docker Compose.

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

## Spustenie cez Docker Compose – Windows PowerShell

Spusti Docker Desktop, potom z koreňa repozitára:

```powershell
docker compose -f docker/docker-compose.yml up --build -d
```

API bude dostupné na `http://127.0.0.1:8000`; stav uzla overíš na
`http://127.0.0.1:8000/health`. Predvolené `NODE_ID` je `node1`. Zastavenie:

```powershell
docker compose -f docker/docker-compose.yml down
```

Toto zatiaľ spúšťa iba API. PostgreSQL a ďalšie uzly ešte nie sú zahrnuté.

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
