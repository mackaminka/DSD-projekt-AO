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
Testy boli spustené:

```bash
python -m pytest -q
```

Výsledok:

```text
2 passed
```

Pri skúške sa ukázalo, že standalone `pytest` v použitom prostredí nemal koreň projektu v import path a skončil na `ModuleNotFoundError: app`. Štandardný projektový príkaz preto bude `python -m pytest`.

### Aktuálne obmedzenia
- databáza ešte nie je implementovaná,
- health check zatiaľ nekontroluje DB,
- lokálne spustenie ešte nie je potvrdené na počítačoch oboch členov tímu.

### Ďalší krok
Etapa 2: PostgreSQL + SQLAlchemy + Alembic + minimálny model a CRUD ticketov.

---

## 2026-10-05 – Docker Compose pre jedno API

### Urobené
- pridaný `docker/Dockerfile` pre aktuálnu FastAPI aplikáciu,
- pridaný `docker/docker-compose.yml` s build kontextom koreňa repozitára,
- Compose predvolene nastavuje `NODE_ID=node1` a publikuje port `8000`,
- doplnené Windows PowerShell run/stop príkazy do README a development setupu.

### Overenie
- `docker compose -f docker/docker-compose.yml config --quiet` prešlo.
- Build a spustenie cez `up --build -d` nebolo možné overiť, pretože Docker Desktop engine nebežal.
- Testy aplikácie neboli spustené; v terminálovom Pythone nebol dostupný modul `pytest`.

### Aktuálne obmedzenia
- Compose spúšťa iba API; PostgreSQL, persistentná DB a ďalšie uzly nie sú súčasťou konfigurácie.
