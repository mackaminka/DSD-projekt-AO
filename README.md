# DSD-projekt-AO

Semestrálny projekt z predmetu **Distribuované spracovanie dát**.

## Téma

**Variant 2: Kontajnerizovaný distribuovaný informačný systém**

Cieľom je vytvoriť distribuovaný IS pozostávajúci minimálne z troch autonómnych uzlov. Každý uzol bude mať vlastnú databázu, persistentné úložisko a rovnakú aplikáciu spustenú z rovnakého Docker image. Uzly sa budú odlišovať konfiguráciou `NODE_ID`.

Ako pracovnú aplikačnú doménu používame **BranchDesk** – jednoduchý distribuovaný systém servisných požiadaviek (ticketov) pre viacero pobočiek.

## Hlavné ciele

Základ:
- tri samostatné uzly,
- vlastná databáza pre každý uzol,
- online synchronizácia dát,
- zachovanie údajov po reštarte kontajnera,
- jednoduchý stavový panel uzlov.

Rozšírenie:
- odpojenie jedného uzla od siete,
- lokálne pokračovanie práce,
- trvalé uloženie neodoslaných operácií,
- automatická synchronizácia po pripojení,
- idempotentné opakovanie operácií,
- health checks,
- centralizované logovanie,
- automatizované nasadenie.

## Predbežný stack

- **Backend:** Python + FastAPI
- **Databáza:** PostgreSQL
- **ORM:** SQLAlchemy
- **Migrácie:** Alembic
- **Synchronizácia:** REST + aplikačný outbox
- **Kontajnery:** Docker
- **Lokálne nasadenie:** Docker Compose
- **Multi-host:** Docker Swarm + overlay network
- **Monitoring:** health endpoint + jednoduchý dashboard
- **Logovanie:** Grafana / Loki / Alloy (rozšírenie)
- **CI/CD:** GitHub Actions (rozšírenie)

## Štruktúra repozitára

```text
DSD-projekt-AO/
├── app/
│   ├── api/
│   ├── models/
│   ├── services/
│   └── worker/
├── config/
├── docker/
├── docs/
│   ├── 00-project-overview.md
│   ├── 01-architecture.md
│   ├── 02-know-how.md
│   ├── 03-development-setup.md
│   ├── PROJECT_LOG.md
│   └── DECISIONS.md
├── monitoring/
├── tests/
├── .env.example
├── .gitignore
└── README.md
```

## Vývojový workflow

Používame jeden spoločný repozitár a krátke feature branches:

```text
main
 └── feature/nazov-ulohy
       ↓
     Pull Request
       ↓
      main
```

Typický postup:

```bash
git switch main
git pull
git switch -c feature/ticket-api

# práca...

git add .
git commit -m "feat: add ticket creation endpoint"
git push -u origin feature/ticket-api
```

## Dokumentácia

- `docs/00-project-overview.md` – ciele a rozsah projektu
- `docs/01-architecture.md` – architektúra systému
- `docs/02-know-how.md` – priebežne dopĺňaný cheat-sheet
- `docs/03-development-setup.md` – príprava prostredia a Git workflow
- `docs/PROJECT_LOG.md` – chronologický záznam práce
- `docs/DECISIONS.md` – významné architektonické rozhodnutia

## Aktuálny stav

**Etapa 0 – príprava repozitára, vývojového prostredia a architektúry.**
