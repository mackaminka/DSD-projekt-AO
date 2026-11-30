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

### Aktuálne obmedzenia
- Compose spúšťa iba API; PostgreSQL, persistentná DB a ďalšie uzly nie sú súčasťou konfigurácie.

---

## 2026-10-05 – SQLite databáza a nabíjacie stanice v app/main.py

### Urobené
- upravený `app/main.py` s pripojením na SQLite databázu cez štandardný modul `sqlite3`,
- pri štarte aplikácie (FastAPI `lifespan`) sa vytvorí tabuľka `charging_stations` (stĺpce `id`, `station_code`, `connector_type`, `status`, `max_power_kw`),
- automatické vloženie 2 staníc pri prázdnej tabuľke:
  - `OC Central Ultra` (`CCS / Ultra-Fast`, `free`, `150`),
  - `Landererova Normal` (`Type 2 / AC`, `charging`, `22`),
- pridaný endpoint `GET /stations`, ktorý vracia zoznam staníc ako JSON,
- zachované existujúce endpointy `GET /` a `GET /health`,
- vyriešené priame spúšťanie pridaním koreňa projektu do `sys.path` a `if __name__ == "__main__"`,
- pridané pravidlá do `.gitignore` pre `*.db` a `*.sqlite3`,
- pridaný test `tests/test_stations.py`.

### Overenie
- Testy spustené príkazom:
  ```bash
  python -m pytest -q
  ```
- Výsledok v AI nástrojovom prostredí: `3 passed` (overené automatickými testami, zatiaľ neoverené manuálne človekom v UI).

---

## 2026-10-05 – Kompletné CRUD operácie pre nabíjacie stanice

### Urobené
- vytvorený modelový súbor `app/models/station.py` s Pydantic schémami (`StationBase`, `StationCreate`, `StationStatusUpdate`, `StationResponse`),
- implementované kompletné CRUD REST endpointy v `app/main.py`:
  - `GET /stations` – zoznam všetkých staníc,
  - `GET /stations/{station_id}` – detail stanice s 404 ošetrením,
  - `POST /stations` – vytvorenie novej stanice (status 201),
  - `PATCH /stations/{station_id}/status` – zmena stavu stanice (napr. `free` -> `charging`),
  - `DELETE /stations/{station_id}` – zmazanie stanice s 404 ošetrením,
- rozšírené testy v `tests/test_stations.py` pokrývajúce všetky CRUD operácie vrátane 404 chybových stavov.

### Overenie
- Testy spustené príkazom:
  ```bash
  python -m pytest -v
  ```
- Výsledok v AI nástrojovom prostredí: `7 passed` (overené automatizovaným testovacím balíkom).

---

## 2026-10-05 – Vytvorenie Dashboardu s GUI a stavovým riadkom klastra

### Urobené
- vytvorená moderná webová šablóna `app/templates/dashboard.html`:
  - responzívne, moderné UI s tmavým motívom (dark mode),
  - interaktívny formulár na rýchle pridávanie nových staníc vrátane predvolieb konektorov a výkonu,
  - dynamický zoznam staníc so štítkami stavu (`free`, `charging`, `offline`, `reserved`),
  - tlačidlá na okamžitú zmenu stavu stanice a vymazanie stanice,
  - stavový riadok klastra zobrazujúci stav všetkých 3 uzlov a ich databáz so svetelnou indikáciou (zelená/červená) a automatickým obnovovaním každých 6 sekúnd,
- pridané endpointy v `app/main.py`:
  - `GET /dashboard` (HTMLResponse) – servovanie webového rozhrania,
  - `GET /nodes/status` – overenie lokálnej databázy a pingovanie ostatných uzlov klastra cez `httpx`,
- pridané testy pre `/dashboard` a `/nodes/status` v `tests/test_stations.py`.

### Overenie
- Testy spustené príkazom:
  ```bash
  python -m pytest -v
  ```
- Výsledok v AI nástrojovom prostredí: `9 passed`.

---

## 2026-10-05 – Implementácia Outbox patternu, Idempotentnej replikácie a Sync Workera

### Urobené
- vytvorený modul `app/db.py` s centrálnym pripojením a tabuľkami:
  - `charging_stations` – doménová tabuľka staníc,
  - `sync_outbox` – trvalé ukladanie neodoslaných replikačných operácií (`operation_id` UUID, `target_node`, `payload`, `status='pending'`),
  - `applied_operations` – evidencia spracovaných UUID pre garantovanú idempotenciu,
- vytvorený modul `app/services/sync.py`:
  - `record_outbox_operation` – automatický zápis zmien pre všetky peer uzly,
  - `apply_incoming_sync` – idempotentné spracovanie prichádzajúcich replikačných balíčkov (preskočenie duplikátov bez chyby),
  - `flush_outbox` – odosielanie pending operácií s pre-flight health kontrolou peer uzlov (okamžitá detekcia offline uzlov bez zbytočného timeoutovania),
  - `get_sync_status` – štatistika čakajúcich, doručených a aplikovaných zmien,
- napojenie v `app/main.py`:
  - pri vytvorení, zmene stavu alebo zmazaní stanice sa operácia automaticky zaeviduje do `sync_outbox` a spustí okamžitý flush na pozadí,
  - pridaný asynchrónny background worker v `lifespan` periodicky spúšťajúci flush každých 5 sekúnd,
  - pridané REST endpointy: `POST /sync/apply`, `POST /sync/flush`, `GET /sync/status`,
- aktualizácia [app/templates/dashboard.html](file:///c:/Users/PC/Desktop/DSD-projekt-AO/app/templates/dashboard.html):
  - zobrazenie počítadla čakajúcich Outbox operácií, doručených operácií a aplikovaných operácií,
  - tlačidlo "🔄 Vynútiť synchronizáciu",
  - upozornenie pri výpadku peer uzla s garanciou automatického doručenia po reconnecte,
- vytvorený komplexný testovací súbor [tests/test_sync.py](file:///c:/Users/PC/Desktop/DSD-projekt-AO/tests/test_sync.py) overujúci Outbox zápis, idempotenciu (duplicitné volania) a flush.

### Overenie
- Testy spustené príkazom:
  ```bash
  python -m pytest -v
  ```
- Výsledok v AI nástrojovom prostredí: `14 passed`.

---

## 2026-10-05 – Compose pre tri uzly a Swarm Overlay konfigurácia

### Urobené
- `docker/docker-compose.yml` teraz spúšťa tri API služby s `NODE_ID=node1|node2|node3`,
  vlastnými SQLite databázovými cestami a tromi nezávislými pomenovanými volumes,
- nastavené interné peer URL cez Compose DNS a publikované porty `8001`, `8002`,
  `8003`,
- pridaný `docker/docker-compose.swarm.yml` s externou Overlay sieťou a placement
  constraints, ktoré držia každý uzol na hostiteľovi s jeho lokálnym volume,
- aktualizovaný README a development setup s lokálnymi aj Swarm príkazmi a
  upozornením, že PostgreSQL integrácia zostáva budúcou etapou.

### Overenie
- `docker compose -f docker/docker-compose.yml config --quiet` prešlo.
- `docker stack config -c docker/docker-compose.yml -c docker/docker-compose.swarm.yml`
  prešlo a zobrazilo tri služby, tri volumes a externú Overlay sieť.
- Testy spustené príkazom `python -m pytest -q`: `14 passed`, 1 upstream
  Starlette deprecation warning.
- Kontajnery neboli spustené; reálne multi-host nasadenie nebolo vykonané ani
  človekom potvrdené.

### Obmedzenia
- Aktuálna aplikácia používa SQLite, nie PostgreSQL.
- Swarm volumes sú lokálne na hostiteľovi; konfigurácia pinne služby, ale
  nezabezpečuje zálohovanie ani automatickú migráciu dát pri strate hostiteľa.

### Upresnenie požiadavky hodnotenia
- Lokálne tri kontajnery sú základná simulácia na vývoj a smoke testy.
- Plné multi-host overenie vyžaduje tri VM alebo Docker hostiteľov a nasadenie
  do jedného Docker Swarm clustra; overlay sieť musí byť overená medzi hostmi.
- Aktualizovaná architektúra, README, setup návod a PROJECT_STATE, aby táto
  požiadavka nebola zamieňaná s lokálnou Compose validáciou.


---

## 2026-10-27 – PostgreSQL + SQLAlchemy pre tri uzly

### Urobené
- databázová vrstva `app/db.py` bola prerobená zo SQLite-specific `sqlite3`
  na SQLAlchemy Core,
- produkčný Docker runtime používa `DATABASE_URL` s Psycopg 3 a PostgreSQL,
- zachovaný SQLite fallback pre jednoduchý direct-dev režim a testy,
- `docker/docker-compose.yml` teraz obsahuje 6 služieb:
  - `node1` + `node1-db`,
  - `node2` + `node2-db`,
  - `node3` + `node3-db`,
- každý PostgreSQL kontajner používa vlastný pomenovaný persistentný volume,
- DB služby majú `pg_isready` healthcheck a API služby v lokálnom Compose
  čakajú na `service_healthy`,
- Swarm placement constraints boli rozšírené aj na DB služby, aby API a jeho
  PostgreSQL ostali na rovnakom označenom hostiteľovi,
- `GET /health` teraz vracia aj `database` a `database_backend`,
- sync SQL bol prerobený na parametrizované SQLAlchemy queries kompatibilné s
  PostgreSQL aj SQLite,
- business CREATE/PATCH/DELETE a zápis do `sync_outbox` sa vykonávajú v jednej
  DB transakcii,
- dokumentácia bola zosúladená so skutočnou doménou nabíjacích staníc.

### Overenie v AI nástrojovom prostredí
- zmenená databázová/API/sync logika bola spustená na izolovanom SQLite
  testovacom backende,
- výsledok: `14 passed`,
- Compose YAML bol syntakticky načítaný a obsahuje 6 služieb + 3 volumes.

### Zatiaľ neoverené človekom
- reálny PostgreSQL Docker Compose runtime po tejto zmene,
- `database_backend=postgresql` na všetkých troch `/health`,
- zachovanie PostgreSQL dát po `docker compose down` / `up`,
- reálna replikácia NODE1 -> NODE2/NODE3 na PostgreSQL,
- offline NODE3 -> pending outbox -> reconnect.

### Ďalší krok
1. Adam vykoná PostgreSQL Compose smoke test podľa `PROJECT_STATE.md`.
2. Po úspešnom runtime overení pridať Alembic a prvú verzovanú migráciu.
3. Potom manuálne overiť offline/reconnect scenár.


---

## 2026-10-27 – PostgreSQL 18 volume mount fix

### Problém
Pri prvom reálnom štarte novej 6-service Compose konfigurácie sa
`node1-db` a `node2-db` ukončili s exit code 1 a závislé API služby sa
nespustili.

### Príčina
Oficiálny image `postgres:18-alpine` používa od PostgreSQL 18 nový dátový
layout:
- `PGDATA=/var/lib/postgresql/18/docker`,
- persistentný volume má byť mountnutý na `/var/lib/postgresql`.

Compose ešte používal historickú cestu `/var/lib/postgresql/data`.

### Oprava
Všetky tri PostgreSQL služby boli upravené na:

```yaml
volumes:
  - nodeX-db-data:/var/lib/postgresql
```

### Ďalšie overenie
Keďže volumes vznikli iba počas neúspešného prvého štartu a neobsahujú
produkčné dáta, pred novým pokusom ich možno jednorazovo odstrániť cez
`docker compose ... down -v` a následne Compose znova vytvoriť.


---

## 2026-10-27 – Node themes, fault injection a Alembic

### Potvrdené človekom
- po PostgreSQL 18 volume-path oprave sa 6-service Compose konfigurácia úspešne
  spustila na Adamovom PC,
- PostgreSQL runtime je teda považovaný za potvrdený; persistence po down/up
  ešte zostáva samostatný checkpoint.

### UI vychytávky
- dashboard používa jemné farebné témy podľa aktuálneho `NODE_ID`:
  - NODE1 oranžová,
  - NODE2 modrá,
  - NODE3 zelená,
- aktuálny uzol má farebne zladený badge a zvýraznenie,
- stavový panel rozlišuje `Online`, `Izolovaný`, `Offline`.

### Simulácia sieťového výpadku
- pridaný `app/simulation.py` s procesovým fault-injection stavom,
- pridané endpointy:
  - `GET /simulation/status`,
  - `POST /simulation/isolation`,
- dashboard má tlačidlo **Izolovať uzol / Pripojiť uzol**,
- pri izolácii:
  - lokálne API a DB fungujú,
  - outbound worker neodosiela,
  - inbound `/sync/apply` vracia 503,
  - lokálne CRUD zmeny vytvárajú pending outbox,
- po reconnecte sa okamžite spustí flush.

### Alembic
- pridaný Alembic 1.20.x,
- pridaný `alembic.ini` a `migrations/`,
- initial revision: `20261027_0001`,
- baseline revision je kompatibilná aj s existujúcou DB, kde tabuľky vznikli
  starším `metadata.create_all()`,
- Dockerfile pred štartom Uvicornu vykonáva `alembic upgrade head`,
- pridaný automatický test baseline migrácie.

### Testy
- existujúci suite bol rozšírený o:
  - simulated isolation/reconnect test,
  - dashboard theme/control assertions,
  - Alembic migration test.
- spolu je teraz definovaných 16 testov.
- úplný beh 16 testov ešte nebol po tomto commite spustený v nástrojovom
  prostredí; treba ho potvrdiť lokálne cez `python -m pytest -q`.

### Ďalší krok
- rebuild Compose,
- potvrdiť Alembic revision na všetkých troch uzloch,
- manuálne demonštrovať NODE3 isolation -> local change -> pending outbox ->
  reconnect -> convergence,
- potvrdiť persistence po `docker compose down/up`,
- potom navrhnúť conflict handling pre súbežné offline zmeny.


---

## 2026-10-27 – Multi-host deployment príprava

### Urobené
- pridaný samostatný `docker/docker-stack.yml` určený výhradne pre Docker Swarm,
- stack obsahuje 6 služieb:
  - `node1` + `node1-db`,
  - `node2` + `node2-db`,
  - `node3` + `node3-db`,
- API aj DB každého logického uzla sú placement constraintom pripnuté na host
  s labelom `branchdesk-node=node1|node2|node3`,
- stack používa externú overlay sieť `branchdesk-overlay`,
- aplikácia používa spoločný registry image
  `ghcr.io/mackaminka/dsd-projekt-ao:latest`,
- odstránený starý `docker/docker-compose.swarm.yml`, aby neexistovali dva
  konkurenčné Swarm postupy,
- pridaný detailný runbook `docs/04-multi-host-deployment.md`,
- pridaný GitHub Actions workflow, ktorý:
  1. nainštaluje dependencies,
  2. spustí `python -m pytest -q`,
  3. pri úspechu buildne Docker image,
  4. pushne `:latest` a immutable `sha-<commit>` tag do GHCR.

### Architektonický význam
Lokálny `docker-compose.yml` ostáva development simulácia na jednom PC.
`docker-stack.yml` je kanonická konfigurácia pre reálne tri Docker hosty.

### Zatiaľ neoverené
- úspešný GitHub Actions publish run,
- dostupnosť/povolenia GHCR package,
- tri reálne Docker hosty v jednom Swarme,
- overlay komunikácia medzi rôznymi hostmi,
- reálny multi-host stack deploy.

### Ďalší checkpoint
Pripraviť tri Linux VM/Docker hosty, joinúť ich do Swarmu, pridať labels,
vytvoriť overlay network a prvýkrát deploynúť `docker/docker-stack.yml`.


---

## 2026-10-27 – Test isolation fix

### Symptóm
Lokálny test suite skončil výsledkom `15 passed, 1 failed`.
Zlyhal `test_outbox_records_operations_on_station_creation`, pretože po
vytvorení stanice bol `pending_count=0`.

### Príčina
Testy používali default peer URL `127.0.0.1:8002` a `127.0.0.1:8003`.
Keď na developer PC zároveň bežal reálny Docker Compose cluster, FastAPI
background task `flush_outbox()` počas testu úspešne doručil testovacie
operácie do živých NODE2/NODE3. Outbox riadky teda existovali, ale ich stav bol
okamžite `delivered`, nie `pending`.

### Oprava
- `tests/conftest.py` teraz explicitne nastavuje izolované peer URL na
  nepoužívané localhost porty 65531-65533,
- test suite už nemôže omylom komunikovať so živým Compose clusterom,
- outbox test overuje počet durable outbox riadkov
  `pending + delivered`, pretože samotné zaznamenanie outbox operácie je iná
  vlastnosť než stav jej doručenia.

### Python prostredie
Na Windows bol starý `.venv` vytvorený cez Python 3.15, kde inštalácia
`uvicorn[standard]` narazila na build PyYAML bez dostupného wheelu/MSVC.
Globálny Python 3.14 dependencies nainštaloval úspešne. Pre lokálny venv preto
možno použiť explicitne `py -3.14 -m venv .venv`; Docker a CI naďalej
používajú Python 3.12.

### Ďalšie overenie
Po `git pull` vytvoriť čistý Python 3.14 venv, nainštalovať requirements a
spustiť `python -m pytest -q`. Očakávanie: `16 passed`.


---

## 2026-10-27 – Lokálny checkpoint potvrdený a Hamachi plán

### Adamom potvrdené
- čistý Python 3.14 virtualenv,
- úspešná inštalácia všetkých requirements,
- `python -m pytest -q` -> `16 passed, 1 warning`,
- Docker Compose build pre tri API + tri PostgreSQL služby úspešný,
- `node1-db`, `node2-db`, `node3-db` = healthy,
- Alembic na NODE1/NODE2/NODE3 = `20261027_0001 (head)`.

### Neškodná chyba
Príkazy s `<NODE1-NAME>` zlyhali v PowerShelli, pretože išlo iba o placeholder.
Reálne node names získame až po `docker swarm init/join` cez
`docker node ls`.

### Multi-host sieť
- dva notebooky sú už pripojené do rovnakej Hamachi siete,
- pre predvídateľné Swarm sieťovanie budeme používať tri samostatné Linux VM,
- Hamachi/VPN bude priamo v každej VM,
- Docker Swarm `--advertise-addr` aj `--data-path-addr` budú Hamachi IP VM,
- pridaný `docs/05-hamachi-swarm-lab.md`.

### Najbližší checkpoint
Pripraviť tri Linux VM/Docker Engines a overiť VM-to-VM konektivitu cez Hamachi
pred inicializáciou Swarmu.


---

## 2026-11-05 – Multi-host plán zjednodušený na Docker Desktop + Tailscale

### Overený problém so Swarmom na Docker Desktop
Na Windows notebooku bol Docker Desktop v Linux container režime a Swarm bol
`inactive`. Pokus inicializovať Swarm cez Windows Hamachi IP skončil chybou:

```text
must specify a listening address because the address to advertise is not
recognized as a system address
```

Windows Hamachi IP teda nie je systémovou adresou interného Docker Engine v
Docker Desktop.

### Nové rozhodnutie
Pre školský multi-host lab sa nebudú vytvárať ďalšie klasické VM ani WSL2 iba
kvôli Swarmu.

Kanonická topológia:
- NODE1 = existujúca Ubuntu Hyper-V VM + Docker Engine,
- NODE2 = Windows notebook A + Docker Desktop,
- NODE3 = Windows notebook B + Docker Desktop,
- sieť medzi hostmi = Tailscale,
- deployment = samostatný Docker Compose na každom hoste.

BranchDesk už vykonáva replikáciu cez REST + durable outbox, takže spoločná
Swarm overlay sieť nie je nutná pre distribuované správanie aplikácie.

### Repo zmeny
- pridaný `docker/docker-compose.node.yml`,
- pridaný `docker/node.env.example`,
- `docker/node.env` pridaný do .gitignore,
- `docs/04-multi-host-deployment.md` prepísaný na Compose + Tailscale runbook,
- odstránený Hamachi Swarm runbook,
- odstránený dočasný WSL2 Swarm runbook,
- Swarm stack zostáva iba ako voliteľný experimentálny variant.

### Najbližší checkpoint
Nainštalovať Tailscale na NODE1 VM a oba Windows notebooky, získať tri
Tailscale IP adresy, overiť vzájomnú konektivitu a spustiť prvý independent
Compose node na každom hoste.


---

## 2026-11-05 – Návrat na 3 VM + Docker Swarm

### Upresnenie požiadavky
Po opätovnom prečítaní zadania bolo potvrdené, že finálny multi-host variant
má používať samostatné VM a Docker Swarm.

### Praktické rozhodnutie
- NODE1 = existujúca Ubuntu VM,
- NODE2 = Hyper-V kópia NODE1,
- NODE3 = Hyper-V kópia NODE1,
- NODE1 bude Swarm manager,
- NODE2/NODE3 workers,
- VM sieť = Tailscale priamo v Ubuntu,
- finálny deployment = `docker/docker-stack.yml`.

### Golden image
Existujúca NODE1 sa použije ako golden image. Hyper-V export/import sa pri
NODE2/NODE3 vykoná voľbou **Copy the virtual machine**, ktorá vytvorí nový VM
ID. Po prvom boote klonu treba zmeniť Linux hostname a regenerovať machine-id
a SSH host keys.

### UI a administrácia
Hyper-V konzola nie je primárny pracovný interface. VM sa bežne spravujú cez
SSH z Windows PowerShellu. BranchDesk dashboardy ostávajú webové a po Swarm
deployi sú dostupné cez publikované porty 8001/8002/8003. Swarm routing mesh
umožňuje pristupovať k publikovanému portu cez ľubovoľný Swarm node.

### Najbližší checkpoint
Vypnúť/exportovať NODE1, vytvoriť NODE2/NODE3 ako kópie, zmeniť ich identity,
nainštalovať Tailscale na všetky tri VM a overiť tri unikátne IP pred
`docker swarm init`.


## 2026-11-15 – Hamachi odstránené, export a NODE2 klon overené

Adam vykonal a poskytol výstupy: purge logmein-hamachi; ham0 zmizlo.
NODE1 mal iba ukončený hello-world a žiadne volumes, Swarm inactive.
Vypnutý NODE1 exportovaný do Documents/BranchDesk-backups/20261115-160010.
Import Copy/new ID zlyhal pre rovnaký VHDX v spoločnom priečinku; vyriešené
samostatným priečinkom Virtual Hard Disks/branchdesk-node2 bez prepisu originálu.
Klon prvýkrát bootoval bez siete; hostname/hosts, machine-id a SSH host keys
boli zmenené. Po pripojení Default Switch funguje SSH; človek potvrdil
odlišné machine-id, MAC aj SSH odtlačky, oba Swarmy inactive.
Nedokončená New Virtual Machine bola odstránená; odstránenie jej VHDX nepotvrdené.

Doplnený docs/05-vm-provisioning.md (klonovanie, čistá inštalácia,
SSH, dvojuzlový bootstrap), opravená topológia a neúplný pôvodný reset identity
v runbooku 04. NODE3 pripraví kamarát na inom PC (pravdepodobne VirtualBox).
Tailscale/Swarm/deploy zatiaľ neboli vykonané ani runtime testované AI.
Zmena je iba dokumentačná; aplikačné testy neboli opakované.
Ďalší krok: Tailscale na NODE1/NODE2, sieťový checkpoint, init/join a overlay test.


## 2026-11-15 – Tailscale NODE1/NODE2 potvrdený, príprava spoločného nasadenia

Adam poskytol úplné logy: Tailscale 1.104.7 nainštalovaný cez oficiálny Ubuntu
resolute apt repozitár, obidve prihlásenia Success. NODE1 100.109.121.125,
NODE2 100.84.65.31; oba tailscale status zobrazujú oboch peerov.
To potvrdzuje registráciu, nie ešte aktívny ping/Swarm porty alebo overlay.
Prihlasovacie URL ani tokeny sa neukladajú do Gitu.

Podľa preferencie používateľa odkladáme init/join na spoločné stretnutie;
pridaný docs/06-swarm-session-checklist.md: príprava kamaráta, registry pull,
repo checkout, presné init/join príkazy pre známe IP a acceptance checkpointy.
Existujúci stack skontrolovaný čítaním: 6 služieb, placement constraints,
3 lokálne volumes a externá overlay; konfigurácia nemenena.
Runtime príkazy/checklist neboli vykonané AI, aplikačné testy neboli opakované.


## 2026-11-19 – Trojuzlový Swarm nasadený, opravená data-path IP NODE3

### Tímom doložené výstupmi
- NODE1 100.109.121.125, NODE2 100.84.65.31, NODE3 100.75.172.119.
- NODE1 Leader, všetky tri Ready/Active; Docker 29.1.3 / 29.1.3 / 29.9.3.
- Registry autentizácia a deploy prešli; šesť služieb 1/1.
- Health NODE1/NODE2/NODE3: status ok, PostgreSQL ok, connected.
- NODE3 health po oprave dostupný cez vlastnú IP aj NODE1:8003.
- Dashboard na Adamovom Windows funguje po pripojení Windows do tailnetu; Ondrejov Windows ešte nepotvrdený.

### Incident a oprava
NODE3 bol pôvodne evidovaný ako 100.124.189.102. Následný Tailscale status aj Swarm Status.Addr ukázali novú 100.75.172.119, no ingress Peers na NODE3 stále publikovali starú IP; NODE1 videl iba dvoch peers.
Lokálne API/DB NODE3 boli zdravé, ale publikovaný port nefungoval.
Po odpojení a opätovnom joine workera so správnou advertise/data IP a obnovení branchdesk-node=node3 sa objavil tretí ingress peer a oba health testy prešli.
Nevyvodzujeme, že príčinou boli rozdielne Docker verzie.

### Dokumentácia a ďalšie testy
Aktualizovaný PROJECT_STATE, README, prehľad, runbook 04, checklist 06 a know-how.
Pridaný docs/07-acceptance-tests.md: S0 health; S1 CRUD; S2 UI izolácia; S3 reálne VPN down/up s miestnym prístupom; S4 VM výpadok + trvácny outbox; S5 DB volume bez maskovania replikáciou; S6 idempotencia; S7 otvorené konflikty.
Tlačidlo je aplikačná simulácia, nie fyzická partition. Na bežný test výpadku nepoužívať swarm leave/drain.
Nové scenáre ešte neboli vykonané ani potvrdené tímom. AI skontrolovala postup oproti implementácii a odkazy/konzistentnosť dokumentácie; runtime testy ani pytest neopakovala (iba dokumentačné zmeny).
Žiadne tokeny, prihlasovacie URL ani nové credentials neboli zapísané.


## 2026-11-25 – Variant 2, etapa 1
- Oprava Delete UI pre apostrofy a prehliadače blokujúce confirm().
- API Docker healthcheck v Swarm stacku; PR testy bez publikácie image.
- Aktualizácia aktuálnej IP NODE3 na 100.99.126.103 v návodoch. Runtime overenie po nasadení ešte neprebehlo.


## 2026-11-25 – Variant 2, etapa 2
- Distribuovaná identita UUIDv5, pôvod, logické verzie, deterministický výber víťaznej operácie, tombstones a manifest SHA-256 vrátane metadát.
- Doplnené regresné testy konfliktov, starých UPSERT po DELETE, idempotencie a kontroly cieľového uzla. Runtime/CI výsledky zatiaľ nepotvrdené.


## 2026-11-25 – Variant 2, etapa 3
- Bezpečný koordinovaný deployment s read-only preflight a lokálnym backup skriptom; opt-in GitHub Actions deploy na self-hosted manager runner.
- Voliteľný secrets overlay a autentifikácia inbound sync tokenom; centralizovaný Swarm log collector do journald.
- Pridaný PostgreSQL CI job, Chromium UI regresný test, migračný test a test tokenu. Deploy, secrets provisioning, runner, collector a fyzické akceptačné testy zostávajú na tíme.


### Etapa 4 – kontrola release a multi-node regresia
- Opravený git safe.directory pri sudo deploy a odmietnutie image pred 0.6; overenie identity peer health.
- Doplnený automatizovaný test troch samostatných HTTP procesov: CREATE, izolácia, lokálne zápisy, bezpečný flush, reconnect, konflikt, checksum, DELETE a tombstones. Test používa nezávislé SQLite databázy; nenahrádza reálny PostgreSQL Swarm test.


## 2026-11-25 – 0.6.1 transport
0.6.0 nasadené na troch VM, 6 staníc a zhodný manifest po obnove NODE2. Pripravená priama REST komunikácia cez Tailscale, host publish, konfigurovateľné adresy, kontrolný/deploy skript a regresné testy. Kandidát zatiaľ nenasadený; bez migrácií.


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


## 2026-11-26 – PostgreSQL recovery a kandidát 0.6.2
Reálny incident, obnovenie node2 do nového pomenovaného volume, všetky tri manifesty zhodné. Podrobný postup, výsledky a limity: [10 – stabilizácia](10-stabilization-0.6.2.md). 0.6.2 mení restart policy, startup readiness a deploy guardy; cold-start ešte neoverený.

## 2026-11-28 – Overenie 0.6.2 a kandidát 0.6.3
Tím nasadil 0.6.2 a overil reštart NODE2. Pri ďalšom teste našiel päť pôvodných zmazaní NODE2 na oboch peeroch, kým NODE2 mal ich aktívne verzie bez zodpovedajúcich operácií v outboxe. Skutočný DB mount smeroval na obnovený volume. Po zálohe a obnovení pôvodných tombstones cez API sa všetky tri manifesty zhodovali.

0.6.3 pridáva periodické zosúladenie potvrdených verzií a zreteľne označuje lokálnu integritu na dashboarde. Regresné pokrytie zahŕňa návrat staršieho snapshotu NODE2 s prázdnym outboxom a kontrolu, že staršie verzie od oboch peerov neprepíšu novšiu lokálnu verziu.

## 2026-11-30 – Aktualizácia prevádzkových postupov

Tím hlási funkčný klaster. Verzia 0.6.3 je publikovaná z commitu `da87830a3c8d389859cc69f1bda0c84b8fee5a9e`. Publikačný workflow prešiel vrátane PostgreSQL, Chromium a regresného testu návratu staršieho snapshotu. Presný stav živého image a nový protokol S1 až S8 doplníme podľa výpisov z VM.

Zjednotené odkazy na host porty, kontrola existujúceho Swarmu, bootstrap, postup izolácie NODE2 a [chronológia implementácie](11-development-process.md).
