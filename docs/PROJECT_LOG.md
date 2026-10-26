# PROJECT LOG

Chronologický záznam práce na projekte.

Zapisujeme:
- čo sme robili,
- čo sme sa naučili,
- aké problémy vznikli,
- ako sme ich vyriešili.

## 2026-09-28 – Inicializácia projektu

### Urobené
- vytvorený spoločný GitHub repository `DSD-projekt-AO`,
- zvolená pracovná doména BranchDesk,
- navrhnutá počiatočná adresárová štruktúra,
- vytvorený README,
- vytvorená dokumentácia architektúry,
- vytvorený know-how cheat-sheet,
- definovaný Git workflow.

### Predbežný stack
- Python,
- FastAPI,
- PostgreSQL,
- SQLAlchemy,
- Alembic,
- Docker,
- Docker Compose.

---

## 2026-09-29 – Etapa 1: minimálne FastAPI API a spoločný handoff

### Urobené
- inicializačný PR bol squash-merge-nutý do `main`,
- tímový workflow bol zjednodušený na spoločný `main`,
- vytvorený `PROJECT_STATE.md` ako centrálny aktuálny kontext,
- vytvorený `AGENTS.md` pre pravidlá práce AI asistentov,
- pridaný `requirements.txt`,
- vytvorená FastAPI aplikácia v `app/main.py`,
- vytvorený `GET /`,
- vytvorený `GET /health`,
- `/health` číta `NODE_ID` z environment variable,
- pridané automatické smoke testy,
- rozšírený KNOW-HOW o Python/FastAPI pojmy.

### Overenie
`python -m pytest -q` -> `2 passed`.

---

## 2026-10-05 – Docker Compose pre jedno API

### Urobené
- pridaný `docker/Dockerfile`,
- pridaný `docker/docker-compose.yml`,
- Compose predvolene nastavuje `NODE_ID=node1`,
- port `8000` je publikovaný na hosta.

### Pôvodné overenie
- Compose konfigurácia prešla validačným príkazom.
- Build a runtime vtedy neboli potvrdené na reálnom PC.

---

## 2026-10-26 – Docker runtime potvrdený na Adamovom PC

### Overené
- čistý `docker compose ... build --no-cache` prešiel,
- kontajner `docker-branchdesk-1` sa spustil a bol v stave `Up`,
- Uvicorn úspešne počúva na `0.0.0.0:8000`,
- `GET /` -> `200 OK`,
- `GET /health` -> `200 OK`, `node_id=node1`,
- `GET /docs` -> `200 OK` a Swagger UI HTML,
- Git working tree bol čistý a `main` bol synchronizovaný s `origin/main`.

### Poznámka k diagnostike
Pôvodný one-liner na výpis `app.routes` zlyhal na `AttributeError: '_IncludedRouter' object has no attribute 'path'`. Toto nie je chyba aplikácie; v kolekcii routes sa nachádza interný objekt bez atribútu `path`. Samotné `app.docs_url` bolo `/docs` a endpoint bol následne potvrdený HTTP 200.

### Ďalší krok
Pridať PostgreSQL priamo do Docker Compose, persistentný volume, SQLAlchemy/Alembic a prvý model `Ticket`.
