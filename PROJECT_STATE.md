# PROJECT STATE – READ THIS FIRST

Tento súbor je **centrálny zdroj aktuálneho kontextu projektu** pre oboch členov tímu aj AI asistentov.

Pred prácou na projekte:
1. prečítaj tento súbor,
2. skontroluj `README.md`,
3. pri architektonickej zmene skontroluj `docs/DECISIONS.md`.

Po každom dokončenom kroku sa musí tento súbor aktualizovať.

---

## Aktuálna verzia

**2026-11-28: 0.6.3 kandidát na nasadenie.** V živom Swarme beží 0.6.2; deploy aj reštart NODE2 potvrdené tímom. Po ďalšom teste malo NODE2 päť aktívnych verzií 1 bez DELETE outboxu, kým NODE1 a NODE3 držali ich tombstones verzie 2. Pôvodné tombstones boli ručne vrátené cez replikačné API a všetky tri manifesty sa opäť zhodovali. Príčina staršieho stavu NODE2 zostáva nepotvrdená.

0.6.3 dopĺňa periodickú obnovu novších verzií zhodne potvrdených oboma ostatnými uzlami. Na VM ju ešte treba nasadiť a overiť. Pri upgrade použite [koordinovaný postup](docs/10-stabilization-0.6.2.md) so SHA image z `main`. NODE2 používa `branchdesk_node2-db-recovered-20261126`. Postup regresného testu je v [akceptačných testoch](docs/07-acceptance-tests.md#s8--obnova-po-návrate-staršieho-stavu).


**Historický stav 0.6.1 – nasadená a overená 25. 11.**

Aktualizované: **2026-11-25**

**Pred nasadením čítajte [08 – bezpečný upgrade](docs/08-upgrade-0.6.md).** Vyžaduje rovnaké dáta na troch uzloch, pending=0, zálohy, zastavenie zápisov, nový image z main; 0.6.0 bolo nasadené a overené 25.11.; 0.6.1 nasadený a overený vrátane reconnectu. Čítajte [09 – priama Tailscale komunikácia](docs/09-direct-tailscale.md).

## Overený multi-host stav – 2026-11-19

| Host | Tailscale IPv4 | Rola | Docker Engine |
|---|---|---|---|
| branchdesk-node1 | 100.109.121.125 | manager / Leader | 29.1.3 |
| branchdesk-node2 | 100.84.65.31 | worker | 29.1.3 |
| branchdesk-node3 | 100.99.126.103 | worker | 29.9.3 |

Tím poskytol výstupy: všetky tri hosty Ready/Active, všetkých šesť služieb 1/1 a health každého API status=ok, database=ok, database_backend=postgresql.
Po oprave NODE3 funguje jeho health cez vlastnú IP aj cez NODE1:8003.
NODE3 mal pôvodnú IP 100.124.189.102 nesprávne uloženú v overlay data path; po opätovnom worker joine s aktuálnou IP a obnovení labelu je aj ingress peer 100.99.126.103.
Starú IP nepoužívať pre nové príkazy. V 0.6.0 peer URL používajú service DNS; kandidát 0.6.1 prechádza na Tailscale IP a host porty.
Odlišné Docker verzie sú evidované ako reálne nasadené; samotný rozdiel verzií nebol preukázanou príčinou incidentu.

Adam potvrdil prístup k dashboardu z Windows po pripojení Windows klienta do spoločného tailnetu.
Ondrejov Windows prístup ešte nie je potvrdený; VM a Windows hostiteľ potrebujú samostatné Tailscale pripojenie.
Rozdielne účty sú možné v spoločnom tailnete pri povolenom prístupe.
Windows adamalen má aktuálne IP 100.118.189.63; nie je to Swarm uzol ani peer URL aplikácie.

### Bežné pokračovanie bez nového bootstrapu
Na NODE1 v Ubuntu:
```bash
cd ~/DSD-projekt-AO
git pull --ff-only
sudo docker node ls
sudo docker stack services branchdesk
curl --max-time 10 http://100.109.121.125:8001/health
curl --max-time 10 http://100.84.65.31:8002/health
curl --max-time 10 http://100.99.126.103:8003/health
```
Existujúci cluster netreba znovu inicializovať, pripájať ani vytvárať jeho siete.
Aktualizácia iba dokumentácie nevyžaduje nový deploy ani image pull.
Nové nasadenie používa koordinovaný scripts/deploy-swarm.sh po zálohách; samotná dokumentácia nevyžaduje deploy.
Git clone/gh auth a docker pull/docker login sú rôzne operácie; registry login aj pull/deploy vykonávať v rovnakom sudo kontexte.
Private GHCR vyžaduje účet s prístupom k balíku a PAT classic read:packages. Tokeny/heslá do dokumentácie nepatria.

### Čo ešte NIE JE manuálne potvrdené
- [ ] S1 CRUD replikácia zo všetkých uzlov
- [ ] S2 UI izolácia, lokálna práca a reconnect
- [x] S3 reálna izolácia replikačnej komunikácie (VPN down + blackhole) a lokálna práca
- [ ] S4 výpadok VM a retry po reštarte odosielateľa
- [ ] S5 perzistencia stanice aj outboxu po výmene DB kontajnera
- [ ] S6 idempotencia cez API
- [ ] runtime overenie súbežných konfliktov (implementované v 0.6)

Presný postup: [07 – Manuálne akceptačné testy](docs/07-acceptance-tests.md).
S0 deployment/health je potvrdený ľuďmi z výstupov v chate. AI vykonala kontrolu dokumentácie a kódu, nie runtime testy na VM.

## Aktuálny cieľ projektu

`BranchDesk` je pracovný názov aplikácie. Implementovaná demo doména je správa nabíjacích staníc pre semestrálny projekt z Distribuovaného spracovania dát.

Cieľom je vytvoriť tri autonómne uzly distribuovaného systému. Každý uzol bude mať:
- rovnakú aplikáciu,
- odlišné `NODE_ID`,
- vlastnú PostgreSQL databázu,
- vlastný persistentný volume,
- synchronizačný mechanizmus.

Offline práca, durable outbox, retry a idempotencia sú implementované. Automatické dobehnutie po izolácii bolo potvrdené v reálnom Swarme; ďalšie scenáre zostávajú otvorené.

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
- [x] conflict handling – implementované v kandidátovi 0.6, runtime neoverené
- [x] health/dashboard panel
- [x] NODE1 Ubuntu VM pripravená s Docker Engine
- [x] Docker Desktop pripravený na Windows notebooku
- [x] generic single-node Compose pre reálny multi-host deployment
- [x] Tailscale 1.104.7 nainštalovaný a prihlásený na NODE1/NODE2; peer listing overený
- [x] NODE3 v spoločnom tailnete; prenos na NODE1/NODE2 potvrdený Tailscale status a funkčný ingress
- [x] NODE2 Ubuntu klon spustený na Adamovom notebooku A; SSH a unikátna identita overené
- [x] NODE3 spustený na notebooku B; API a PostgreSQL health overené
- [x] reálna REST synchronizácia medzi tromi hostmi overená
- [x] dedikovaný `docker/docker-stack.yml` je finálny Swarm deployment (D016)
- [x] GitHub Actions workflow na publikovanie image do GHCR
- [x] centralizované logovanie – voliteľný collector na managerovi; inštalácia a test otvorené
- [x] CI: automatický Docker build/push workflow do GHCR
- [x] CD: koordinovaný deploy skript + manuálny workflow; runner a runtime test otvorené

Docker Compose teraz obsahuje 6 služieb: NODE1/NODE2/NODE3 a ku každému
samostatný PostgreSQL kontajner. Produkčný Docker runtime používa PostgreSQL.
SQLite ostáva iba ako jednoduchý fallback pri priamom lokálnom spustení bez
DATABASE_URL a ako izolovaný backend automatických testov.

Lokálna 6-service Compose konfigurácia je základná simulácia na jednom PC.
Reálny multi-host režim podľa zadania používa tri samostatné Ubuntu VM/Docker
hosty v jednom Docker Swarm clustri. NODE1 je existujúca Ubuntu VM a NODE2
je jej overený klon. NODE3 beží na druhom PC. Hosty sú prepojené cez Tailscale priamo vo VM a Swarm používa Tailscale adresy pre advertise/data traffic.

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

Adam lokálne potvrdil:

```text
16 passed, 1 warning
```

Warning je upstream `StarletteDeprecationWarning`; test suite je úspešný.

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

### Reálny multi-host Docker Swarm

Kanonický multi-host režim používa tri Ubuntu VM/Docker hosty:

```text
NODE1 = branchdesk-node1 (manager)
NODE2 = branchdesk-node2 (worker)
NODE3 = branchdesk-node3 (worker)
network = Tailscale vo VM
deployment = docker/docker-stack.yml
```

NODE2 a NODE3 môžu vzniknúť ako Hyper-V kópie existujúcej NODE1 VM cez
Export -> Import -> Copy the virtual machine (new unique ID). Po clone treba
zmeniť hostname a regenerovať guest identity/SSH host keys.

Docker Swarm používa Tailscale IP každej VM pre `--advertise-addr` a
`--data-path-addr`. Kompletný runbook je v
`docs/04-multi-host-deployment.md`.


---

## Predpokladaný ďalší postup práce

1. Existujúci trojuzlový cluster ponechať nasadený; bootstrap a registry pull už prešli.
2. Overiť Ondrejov Windows klient v spoločnom tailnete.
3. Vykonať S1–S6 podľa [akceptačného postupu](docs/07-acceptance-tests.md); ukladať výsledky a dôkazy.
4. Tlačidlo používať pre aplikačnú simuláciu, tailscale down/up pre reálny výpadok VPN. Nepoužívať swarm leave ako test.
5. Overiť perzistenciu pred opätovným zapnutím replikácie, aby prípadnú stratu dát nezakrylo doručenie od peerov.
6. Zaznamenať limitácie: conflict handling v 0.6 vyžaduje runtime overenie; jeden manager nemá HA; lokálne volumes nemigrujú medzi hostmi.
7. Aktualizovať PROJECT_STATE a PROJECT_LOG po skutočne vykonaných testoch a pripraviť obhajobu.

---

## Otvorené rozhodnutia – zatiaľ NEMENIŤ bez zápisu do DECISIONS

- presný model konfliktov medzi offline uzlami,
- Last Write Wins vs. logické hodiny / iný mechanizmus,
- presná štruktúra sync payloadu,
- finálna podoba dashboardu,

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

Po oprave Adam potvrdil, že 6-service PostgreSQL Compose runtime funguje.
Tento incident je uzavretý; poznámka ostáva ako vysvetlenie rozdielu PostgreSQL
18 oproti starším image verziám.


---

### Multi-host deployment readiness

Kanonická topológia podľa zadania:

```text
Notebook A
├── branchdesk-node1 VM (manager)
└── branchdesk-node2 VM (worker)

Notebook B
└── branchdesk-node3 VM (worker)
```

NODE1 a NODE2 Ubuntu VM + Docker Engine sú pripravené a človekom overené.
NODE2 je Hyper-V klon NODE1; NODE3 už beží na druhom PC. Tailscale aj Docker Swarm sú nasadené a aktuálne adresy sú v tabuľke vyššie.

Dashboard po deployi nezanikne. Swarm stack publikuje porty 8001/8002/8003 a
routing mesh umožní pristupovať k publikovaným portom cez ktorýkoľvek Swarm
node. Bežná administrácia VM prebieha cez SSH, nie cez Hyper-V konzolu.

`docker/docker-compose.node.yml` ostáva iba ako pomocný standalone/diagnostický
variant. Finálny multi-host deployment je `docker/docker-stack.yml`.


## 2026-11-25 – príprava rozšírení variantu 2
- Opravené mazanie v dashboarde: HTML dialog, event delegation, bez interpolácie názvu do JavaScriptu. Stav a chybové hlášky sú escapované.
- Swarm API služby majú Docker healthcheck kontrolujúci aj DB. Pri dlhšom výpadku DB môže Swarm API obnoviť; testovať offline scenár oddelene.
- GitHub Actions spúšťa testy aj pre PR; image publikuje iba main.
- Aktuálna Tailscale IP NODE3 podľa výpisu 2026-11-24: 100.99.126.103. Tri Ready, šesť služieb 1/1; NODE1 health a stations 200. Historické IP v starších záznamoch nie sú aktuálnym návodom.
- Zmeny pripravené na review, ešte nie nasadené ani runtime overené. Conflict handling, globálne ID, manifest, CD a centralizované logy zostávajú otvorené.


### Etapa 2 – distribuovaná identita, verzie a manifesty (2026-11-25)
Implementované v pracovnej vetve: station_versions + Alembic 0002, deterministické UUIDv5 podľa station_code, pôvod nových záznamov, logická verzia a tie-breaker (writer,event_id), tombstones, atomické metadata/outbox, validácia replikácie, /sync/manifest a /sync/manifests + UI. Pri starých záznamoch pôvod legacy (neznámy), verzia 0. Staré lokálne ID zostávajú. Zmeny vyžadujú koordinované nasadenie: pred migráciou všetky uzly connected, pending=0, rovnaké stanice, záloha všetkých DB, zastaviť všetky API; nepoužiť zmiešané verzie. Migrácia odmieta starý pending outbox, nič nemaže. Testy doplnené, výsledky CI zatiaľ neoverené. Centralizované logovanie a automatický deploy zostávajú ďalšou etapou.


### Etapa 3 – prevádzka a bezpečnosť (2026-11-25)
- Pripravený koordinovaný deploy skript so SHA tagom, read-only preflight, lokálny backup skript, GitHub workflow pre dôveryhodný self-hosted runner. Runner sa neregistroval; živý deploy nevykonaný.
- Voliteľný Swarm secrets override pre DB a sync token; existujúce heslá sa automaticky nerotujú, CRUD zostáva prístupný v dôveryhodnej sieti.
- Voliteľný centralizovaný journald collector šiestich služieb; bez garancie úplnosti po dlhom výpadku, pri reconnecte duplicity možné. Neinštalovaný.
- CI rozšírené o PostgreSQL a skutočný Chromium test tlačidla Delete, pridaný migration regression test a kontrola sync tokenu. Výsledky CI treba skontrolovať pred merge/deploy. Pozri docs/08-upgrade-0.6.md.


### Etapa 4
Multi-node integračný test troch HTTP procesov (nezávislé SQLite DB) kontroluje celý aplikačný partition/reconnect scenár, konflikty, checksum a mazanie. CI výsledky sledujte v PR #2. Fyzický Swarm a PostgreSQL volumes zostávajú na manuálne overenie. Deployment skript je kompatibilný so sudo checkoutom a odmieta starý image pred 0.6.


## 2026-11-25 – živé 0.6.0 a kandidát 0.6.1
Tím potvrdil deployment SHA 1fdb68e088343cbb30a8f9105373b2ecf8edb5b9, migráciu 4 pôvodných staníc, zhodné manifesty. Po testoch 6 staníc, pending=0, SHA-256 be377d6e3d61e73058e97c6b47a5c154b1432fc324b1dfcf3fb8e03cd82c990b. Reálny reconnect NODE2 odhalil asymetrický overlay timeout, napriek funkčnej Tailscale HTTP trase. Reštart Dockeru NODE2 obnovil stav. Kandidát 0.6.1 mení transport na priame Tailscale IP + host porty, ponecháva overlay pre DB. Nová konfigurácia a testy pripravené, fyzický reconnect treba overiť bez reštartu Dockeru. Návod docs/09-direct-tailscale.md. Žiadne nové migrácie.


## 2026-11-25 – výsledky živého testu 0.6.1
Nasadený image sha-aee5c3b4eb371b8b84a9913296cfb6140b3cfb1d; všetkých šesť služieb následne 1/1, PublishMode=host potvrdený na NODE2. Pri deploy NODE3 nabehol neskôr: HTTP manifest prešiel ešte pri 0/1 v manager výpise, neskôr 1/1. Záverečný deploy gate treba sprísniť aj o stav služieb; príčina oneskorenia nie je potvrdená. Pred a po upgrade 6 staníc, pending=0, hash be377d6e3d61e73058e97c6b47a5c154b1432fc324b1dfcf3fb8e03cd82c990b.

Po tailscale down na NODE2 stále fungovalo odchádzajúce HTTP z VM aj kontajnera na NODE1 a NODE3; opačný smer zlyhal. Tailscale status stopped, ip route get ukázal eth0 cez 172.20.224.1, src 172.20.232.203. Pravdepodobná cesta cez Hyper-V NAT a Windows Tailscale, neoverená na Windows. Samotné VPN down teda nestačí na úplnú izoláciu replikačnej komunikácie. Doplnené dočasné blackhole /32 trasy k obom peerom; lokálna API/DB zostala funkčná.

Na NODE2 cez LAN SSH/konzolu (LAN 172.20.232.203 platná v čase testu):
```bash
sudo tailscale down
sudo ip route add blackhole 100.109.121.125/32
sudo ip route add blackhole 100.99.126.103/32
```
Overiť nedostupnosť peer HTTP aj zvnútra API kontajnera; lokálny dashboard http://172.20.232.203:8002/dashboard. Zápisy na NODE1 a NODE2, outbox:
- NODE1 pending=2 pre NODE2 (OFFLINE-TEST-A, 90 pokusov; Vypadok node-2 C, 11 pokusov).
- NODE2 pending=2 pre NODE1 a NODE3 (vypadok 2 D, 9 pokusov).
- NODE3 pending=0.
Obnova na NODE2:
```bash
sudo ip route del blackhole 100.109.121.125/32
sudo ip route del blackhole 100.99.126.103/32
sudo tailscale up
```
Na NODE1: `python3 scripts/check-cluster.py --manifest --wait 240`. Najprv NODE1 11 staníc, NODE2 pending=2; potom 12 staníc na každom, pending=0, Cluster snapshot verified. Spoločný SHA-256: 645491c8153bcec03c625f202f0f50ddcac988af13cb1041e2ee473fd405e9bf. Bez manuálneho reštartu Dockeru po obnove. PASS pre reálnu izoláciu replikačného transportu a automatické dobehnutie; nie úplné odpojenie všetkých sieťových rozhraní. Dôkaz: výpisy tímu v chate. VM po testovaní vypnuté. Na ďalší deň overiť boot, 6 služieb, manifest, lokálne IP (DHCP). Zostáva explicitný test perzistencie/outbox po výmene DB, VM výpadku, central logging, idempotencie a konfliktov podľa scenárov; voliteľne secrets a CD runner. Aktuálne node1 LAN z minulosti 172.20.239.16 (neoverená), node3 LAN neznáma.
