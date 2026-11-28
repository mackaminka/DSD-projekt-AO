# DSD-projekt-AO

Semestrálny projekt z predmetu **Distribuované spracovanie dát**.

## Téma

**Variant 2: Kontajnerizovaný distribuovaný informačný systém**

Projekt používa názov **BranchDesk**; aktuálna implementovaná demo doména je distribuovaná správa **nabíjacích staníc** na troch uzloch.

> **Pred začiatkom práce si prečítaj [PROJECT_STATE.md](PROJECT_STATE.md).**  
> Obsahuje aktuálny stav, checkboxy, spôsob spustenia, testovania, ďalší plán a handoff informácie pre ľudí aj AI asistentov.

## Aktuálny deployment – 2026-11-19

| Host | Tailscale IPv4 | Rola | Docker Engine |
|---|---|---|---|
| branchdesk-node1 | 100.109.121.125 | manager / Leader | 29.1.3 |
| branchdesk-node2 | 100.84.65.31 | worker | 29.1.3 |
| branchdesk-node3 | 100.99.126.103 | worker | 29.9.3 |

Tím poskytol výstupy: všetky tri hosty Ready/Active, všetkých šesť služieb 1/1 a health každého API status=ok, database=ok, database_backend=postgresql.
Po oprave NODE3 funguje jeho health cez vlastnú IP aj cez NODE1:8003.
NODE3 mal pôvodnú IP 100.124.189.102 nesprávne uloženú v overlay data path; po opätovnom worker joine s aktuálnou IP a obnovení labelu je aj ingress peer 100.99.126.103.
Starú IP nepoužívať pre nové príkazy. Interné NODE1_URL/NODE2_URL/NODE3_URL v stacku zostávajú service DNS názvy, nie Tailscale IP.
Odlišné Docker verzie sú evidované ako reálne nasadené; samotný rozdiel verzií nebol preukázanou príčinou incidentu.

Adam potvrdil prístup k dashboardu z Windows po pripojení Windows klienta do spoločného tailnetu.
Ondrejov Windows prístup ešte nie je potvrdený; VM a Windows hostiteľ potrebujú samostatné Tailscale pripojenie.
Rozdielne účty sú možné v spoločnom tailnete pri povolenom prístupe.
Windows adamalen má aktuálne IP 100.118.189.63; nie je to Swarm uzol ani peer URL aplikácie.


Postup testovania: [07 – akceptačné testy](docs/07-acceptance-tests.md).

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

Toto je aplikačná simulácia odpojenia replikácie; nejde o fyzické odpojenie siete ani opustenie Swarmu. Reálny VPN výpadok, pád VM a perzistenciu testujte osobitne podľa [akceptačných scenárov](docs/07-acceptance-tests.md). Prepínač izolácie sa po reštarte API resetuje na connected.

## Reálny multi-host režim

Finálny školský multi-host deployment používa tri Ubuntu VM v Docker Swarme:

```text
NODE1 = branchdesk-node1 VM (Swarm manager)
NODE2 = branchdesk-node2 VM (worker)
NODE3 = branchdesk-node3 VM (worker)
```

NODE2 a NODE3 môžu vzniknúť ako Hyper-V kópie existujúcej NODE1 VM. Pri importe
treba zvoliť **Copy the virtual machine (create a new unique ID)** a po prvom
boote klonu zmeniť hostname a regenerovať Linux/SSH identitu.

Sieť medzi VM je nasadená cez Tailscale priamo v Ubuntu VM. Docker Swarm
použije Tailscale IP pre `--advertise-addr` a `--data-path-addr`.

Finálny stack:

```text
docker/docker-stack.yml
```

Dashboard nezanikne. Stack publikuje NODE1/NODE2/NODE3 API porty a cez Swarm
routing mesh sú publikované porty dostupné na ktoromkoľvek Swarm node.

Kompletný postup je v
[docs/04-multi-host-deployment.md](docs/04-multi-host-deployment.md).

## Predbežný stack

- Python + FastAPI
- PostgreSQL
- SQLAlchemy
- Alembic
- REST synchronizácia + aplikačný outbox
- Docker + Docker Compose
- Docker Swarm + overlay network
- Tailscale sieť medzi Ubuntu VM
- Docker Compose pre lokálny development/diagnostiku
- GitHub Actions build/push do GHCR
- neskôr centralizované logovanie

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
- `docs/04-multi-host-deployment.md` – reálny multi-host Swarm + Tailscale
- `docs/05-vm-provisioning.md` – overený Hyper-V klon, čistá VM a postupný dvojuzlový Swarm
- `docs/PROJECT_LOG.md` – chronologická história
- `docs/DECISIONS.md` – architektonické rozhodnutia


## Kandidát 0.6 – dokončenie variantu 2
Distribuované UUIDv5, logické verzie, deterministické konflikty, tombstones, manifesty a SHA-256 porovnanie, opravené mazanie, API healthcheck, voliteľné Docker Secrets a centralizované logovanie. Nasadenie novej verzie je koordinované (staré pending=0, všetky DB zálohované, zastavené zápisy). Presný postup: [08 – upgrade 0.6](docs/08-upgrade-0.6.md). Príprava kódu nie je potvrdením živého nasadenia.


## 0.6.1 – priama Tailscale komunikácia
Swarm API porty sú v host mode; každý node má vlastný Tailscale endpoint (tabuľka hore). Overlay ostáva pre DB. Použite `python3 scripts/check-cluster.py --manifest` bez --ip. Upgrade a reconnect test: [09 – priama Tailscale komunikácia](docs/09-direct-tailscale.md). Lokálny Compose sa nemení.


### 0.6.2 – stabilizačný upgrade existujúceho Swarmu
Pred deploymentom po recovery čítajte [runbook 0.6.2](docs/10-stabilization-0.6.2.md). Používajte `scripts/deploy-swarm.sh`, ktorý zachová živé pomenované volumes a DB digest-y. Nepoužívajte starý priamy stack deploy na existujúcom clustri.

### 0.6.3 – zosúladenie po návrate starších dát
Pri prázdnych outboxoch periodická kontrola doplní uzlu novšiu verziu alebo tombstone, ak ju zhodne potvrdia oba dostupné peery. Nasadenie používa koordinovaný postup z runbooku 0.6.2 bez novej databázovej migrácie. Overenie je popísané v [scenári S8](docs/07-acceptance-tests.md#s8--obnova-po-návrate-staršieho-stavu).
