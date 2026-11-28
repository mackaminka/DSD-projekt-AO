# 02 – KNOW-HOW cheat-sheet

Tento dokument sa priebežne dopĺňa. Je určený ako rýchla pomôcka k pojmom použitým v projekte.

## Distribuovaný systém
Systém zložený z viacerých samostatných procesov alebo počítačov, ktoré komunikujú cez sieť a spolu tvoria jeden logický systém.

V projekte: NODE1, NODE2 a NODE3.

## Node / uzol
Samostatná inštancia systému. V BranchDesk jeden uzol reprezentuje jednu pobočku a má vlastné API, DB, worker a persistentné úložisko.

## Docker
Platforma na balenie a spúšťanie aplikácií v kontajneroch. Pomáha zabezpečiť, že rovnaká aplikácia sa spustí rovnakým spôsobom na rôznych hostiteľoch.

## Docker image
Nemenná šablóna obsahujúca aplikáciu a jej runtime/dependencies. Z jedného image môžeme vytvoriť viac kontajnerov.

## Docker container
Bežiaca inštancia Docker image.

Mentálny model: `image -> container`, podobne ako `trieda -> objekt`.

## Docker Compose
Nástroj na deklaratívne definovanie a spúšťanie viacerých kontajnerov z konfigurácie, typicky `compose.yaml`.

```bash
docker compose up
```

## Persistent volume
Úložisko, ktorého životný cyklus nie je viazaný na konkrétny kontajner.
Aktuálne má každý PostgreSQL kontajner vlastný pomenovaný volume
(`node1-db-data`, `node2-db-data`, `node3-db-data`). API kontajner teda
môžeme vytvoriť znova bez straty databázových dát.

## REST API
Rozhranie pre komunikáciu cez HTTP.

Príklady:
```text
GET /tickets
POST /tickets
GET /health
POST /internal/sync
```

## Worker
Proces vykonávajúci úlohy mimo priameho requestu používateľa. Sync worker bude hľadať pending operácie, posielať ich peerom a opakovať neúspešné pokusy.

## Replikácia
Prenášanie alebo kopírovanie dát či zmien medzi uzlami.

## Synchronizácia
Proces zosúlaďovania uzlov. Okrem samotného prenosu rieši napríklad retry, poradie, stav doručenia a konflikty.

## Outbox pattern
Business zmena a informácia o potrebe odoslať túto zmenu sa zapíšu do jednej DB transakcie.

```text
BEGIN
  INSERT ticket
  INSERT sync_operation
COMMIT
```

Ak aplikácia po commite spadne, informácia o synchronizácii sa nestratí.

## Retry
Opakovanie operácie po dočasnom zlyhaní. NODE3 offline -> doručenie zlyhá -> operácia zostane pending -> worker ju skúsi neskôr znova.

## Idempotencia
Vlastnosť operácie, pri ktorej jej opakované vykonanie nespôsobí ďalšiu zmenu po prvom úspešnom vykonaní.

V projekte bude mať každá synchronizačná operácia globálne unikátne `operation_id`.

## UUID
Globálne unikátny identifikátor. Hodí sa pre distribuovaný systém, pretože viac uzlov môže nezávisle vytvárať záznamy bez centrálneho generátora čísel.

## Eventual consistency
Model, pri ktorom nemusia mať všetky uzly okamžite rovnaké dáta. Ak prestanú prichádzať zmeny a uzly môžu komunikovať, systém sa postupne zosúladí.

## Health check
Kontrola, či služba funguje. Napríklad `GET /health` môže informovať o stave API, DB a synchronizácie.

## Docker Swarm
Orchestrácia Docker služieb na viacerých Docker hostiteľoch. Swarm tvorí cluster uzlov s rolami manager a worker.

## Overlay network
Virtuálna Docker sieť umožňujúca komunikáciu služieb alebo kontajnerov medzi viacerými Docker hostiteľmi, typicky v Swarm clustri.

## Git
Distribuovaný version control system. Sleduje históriu zmien projektu.

## GitHub
Služba hostujúca Git repozitáre a poskytujúca Pull Requesty, Issues, Actions a code review.

## Commit
Uložený bod histórie projektu.

Odporúčaný štýl:
```text
feat: add ticket endpoint
fix: prevent duplicate sync
docs: explain Docker volumes
test: add synchronization test
```

## Branch
Samostatná vetva vývoja, napríklad `feature/ticket-api`.

## Pull Request
Návrh na spojenie zmien z jednej branche do druhej. Umožňuje review pred merge do `main`.

## Merge conflict
Situácia, keď Git nevie automaticky spojiť dve zmeny toho istého miesta. Konflikt musí vyriešiť človek.

## PostgreSQL
Relačný databázový systém. Každý node bude mať vlastnú PostgreSQL databázu.

## SQLAlchemy
SQLAlchemy je databázová toolkit/ORM vrstva pre Python. V aktuálnej verzii ju
používame hlavne cez SQLAlchemy Core: poskytuje `Engine`, connection management,
transakcie, metadata tabuliek a bezpečné parametrizované SQL.

Výhoda pre projekt: rovnaká aplikačná vrstva vie pracovať s PostgreSQL v Dockeri
aj SQLite v testoch.

## Engine
SQLAlchemy `Engine` reprezentuje nakonfigurovaný prístup k databáze a spravuje
connection pool. Nevytvára jednu trvalo otvorenú connection; aplikácia si z neho
otvára connections podľa potreby.

## Psycopg
Psycopg 3 je PostgreSQL driver medzi SQLAlchemy/Pythonom a PostgreSQL serverom.
V projekte používame balík `psycopg[binary]`, aby Docker image nepotreboval
lokálne kompilovať PostgreSQL client knižnice.

## Alembic
Nástroj na databázové migrácie pre SQLAlchemy. Migrácia opisuje zmenu schémy DB.

## CI/CD
**CI – Continuous Integration:** automatické testovanie a kontrola zmien.

**CD – Continuous Delivery/Deployment:** automatizované pripravenie alebo nasadenie novej verzie.

---

# Pojmy pridané pri Etape 1

## Python virtual environment – venv

Izolované Python prostredie pre jeden projekt.

Keď vytvoríme:

```bash
python -m venv .venv
```

vznikne lokálne prostredie, do ktorého inštalujeme knižnice projektu. Tie sa tým nemiešajú s balíkmi ostatných Python projektov alebo systémovým Pythonom.

Adresár `.venv` necommitujeme do Gitu.

## Dependency

Externá knižnica, od ktorej aplikácia závisí.

BranchDesk momentálne používa napríklad:
- FastAPI,
- Uvicorn,
- HTTPX,
- pytest.

Ich požadované verzie sú zapísané v `requirements.txt`.

## pip

Python package installer.

```bash
pip install -r requirements.txt
```

prečíta zoznam dependencies a nainštaluje ich do aktívneho Python prostredia.

## FastAPI

Python framework na tvorbu webových API.

V projekte objekt:

```python
app = FastAPI(...)
```

reprezentuje našu webovú aplikáciu a registrujeme doň jednotlivé endpointy.

## Endpoint

Konkrétna kombinácia HTTP metódy a URL cesty, ktorú API obsluhuje.

Napríklad:

```text
GET /health
```

znamená: ak klient pošle HTTP GET request na cestu `/health`, FastAPI zavolá našu príslušnú Python funkciu.

## HTTP request a response

**Request** je požiadavka klienta na server.

Príklad:
```text
GET /health
```

**Response** je odpoveď servera, napríklad HTTP status `200 OK` a JSON telo.

## JSON

Textový formát na prenos štruktúrovaných dát.

Náš health endpoint vracia napríklad:

```json
{
  "status": "ok",
  "service": "branchdesk",
  "node_id": "node1"
}
```

## ASGI

**Asynchronous Server Gateway Interface** je štandardné rozhranie medzi Python webovou aplikáciou a webovým serverom.

FastAPI je ASGI aplikácia. Samotný FastAPI objekt neotvára TCP port; na jeho spustenie používame ASGI server, v našom prípade Uvicorn.

## Uvicorn

ASGI server, ktorý reálne spustí FastAPI aplikáciu a začne počúvať HTTP požiadavky.

```bash
python -m uvicorn app.main:app --reload
```

Význam `app.main:app`:
- `app.main` = Python modul `app/main.py`,
- posledné `app` = premenná `app = FastAPI(...)` v tomto module.

`--reload` počas vývoja automaticky reštartuje server po zmene zdrojového kódu.

## APIRouter

FastAPI objekt slúžiaci na rozdelenie endpointov do viacerých súborov.

Namiesto toho, aby všetky endpointy boli v `main.py`, môžeme mať napríklad:
- `api/health.py`,
- neskôr `api/tickets.py`,
- neskôr `api/sync.py`.

Router sa potom pripojí do hlavnej aplikácie.

## Environment variable

Hodnota dodaná procesu zvonka namiesto napevno zapísanej v kóde.

V projekte:

```text
NODE_ID=node1
```

Rovnaký kód tak môže na rôznych uzloch fungovať s rôznou identitou.

## Swagger UI / OpenAPI

FastAPI automaticky generuje popis API podľa definovaných endpointov.

Po spustení aplikácie je interaktívne rozhranie dostupné na:

```text
http://127.0.0.1:8000/docs
```

Endpointy sa z neho dajú aj priamo skúšať.

## pytest

Testovací framework pre Python.

Súbory `tests/test_*.py` obsahujú automatické testy, ktoré overujú očakávané správanie aplikácie.

## Smoke test

Jednoduchý test základnej funkčnosti.

Naše prvé testy neriešia celú business logiku. Overujú iba to, že:
- API sa dá načítať,
- základný endpoint odpovie,
- health endpoint vráti očakávanú štruktúru.

## Prečo používame python -m pytest

Príkaz:

```bash
python -m pytest
```

spustí pytest ako Python modul cez rovnaký interpreter, ktorý používame pre projekt.

Je to zároveň robustnejšie z pohľadu import path. Pri overovaní Etapy 1 standalone príkaz `pytest` v jednom prostredí nevedel importovať package `app`, zatiaľ čo `python -m pytest` fungoval korektne.

## Implementácia Outbox patternu v projekte

Keď uzol vykoná zmenu (vytvorenie stanice, zmena stavu, zmazanie), okrem lokálnej tabuľky `charging_stations` zapíše pre každý susedný uzol záznam do tabuľky `sync_outbox` so statusom `pending` a unikátnym UUID (`operation_id`).

Výhoda:
- Ak je cieľový uzol vypnutý alebo sieť odpojená, zmena sa nestratí, ale zostáva bezpečne v databáze.
- Sync worker na pozadí periodicky skúša odoslať `pending` operácie. Hneď po reconnecte sa uzly automaticky zosúladia.

## Implementácia Idempotencie v projekte

Prijímajúci uzol si pri endpointu `POST /sync/apply` eviduje každé spracované `operation_id` v tabuľke `applied_operations`.
Ak v dôsledku sieťového retry príde tá istá operácia viackrát, cieľový uzol ju nevykoná znova, iba vráti `already_applied`. Tým sa predchádza nechceným duplikátom alebo nekonzistenciám.


---

# Pojmy pridané pri PostgreSQL etape

## DB kontajner vs. API kontajner

Každý logický uzol projektu sa skladá z dvoch kontajnerov:

```text
NODE1:
  node1     = FastAPI aplikácia
  node1-db  = PostgreSQL databáza
```

To isté platí pre NODE2 a NODE3. API komunikuje so svojou DB cez internú Docker
sieť; databázový port nemusíme publikovať na hostiteľský počítač.

## DATABASE_URL

Connection string, ktorý hovorí SQLAlchemy, akú databázu a driver použiť.

Príklad:

```text
postgresql+psycopg://branchdesk:heslo@node1-db:5432/branchdesk
```

Časti:
- `postgresql` – databázový backend,
- `psycopg` – Python driver,
- `branchdesk:heslo` – používateľ a heslo,
- `node1-db` – DNS názov DB služby v Docker sieti,
- `5432` – PostgreSQL port,
- `branchdesk` – názov databázy.

## Docker healthcheck

DB kontajner môže byť spustený, ale PostgreSQL server ešte nemusí byť pripravený
prijímať connections. Preto DB služby používajú `pg_isready`.

Lokálny Docker Compose používa:

```yaml
depends_on:
  node1-db:
    condition: service_healthy
```

API sa teda spustí až po úspešnom DB healthchecku. Aplikácia má navyše vlastný
startup retry, pretože pri Docker Swarm nasadení sa na Compose startup order
nespoliehame.

## Atomický outbox

Predtým sa business zmena a outbox zapisovali dvomi samostatnými commitmi.
To vytváralo riziko:

```text
1. station UPDATE commit OK
2. aplikácia spadne
3. outbox INSERT sa nestane
=> ostatné uzly sa o zmene nikdy nedozvedia
```

Aktuálne sa obe operácie robia v jednej transakcii:

```text
BEGIN
  UPDATE/INSERT/DELETE charging_stations
  INSERT sync_outbox pre peerov
COMMIT
```

Buď sa uloží všetko, alebo nič.

## Prečo testy stále používajú SQLite

Automatické unit/integration testy nemusia štartovať externý PostgreSQL server.
`tests/conftest.py` nastaví dočasné SQLite `DATABASE_URL`, pričom používa tú
istú SQLAlchemy databázovú vrstvu a rovnaké endpointy.

Reálny PostgreSQL runtime sa overuje samostatným Docker Compose smoke testom.


## PostgreSQL 18 a zmena PGDATA

Oficiálny Docker image PostgreSQL zmenil od verzie 18 dátový layout.

Pre PostgreSQL 18:
- `PGDATA=/var/lib/postgresql/18/docker`,
- Docker volume sa má mountovať na `/var/lib/postgresql`.

Starší bežný mount:

```yaml
- db-data:/var/lib/postgresql/data
```

je určený pre PostgreSQL 17 a staršie a pri image `postgres:18-alpine` môže
spôsobiť zlyhanie inicializácie.

Aktuálna konfigurácia BranchDesk preto používa:

```yaml
- node1-db-data:/var/lib/postgresql
```

rovnako pre NODE2 a NODE3.


## Network partition vs. pád aplikácie vs. pád DB

Sú to tri rozdielne typy poruchy:

### 1. Sieťová izolácia uzla – hlavný offline scenár
API aj PostgreSQL bežia, ale uzol nekomunikuje s peer uzlami.

```text
NODE3 user -> NODE3 API -> NODE3 PostgreSQL   OK
                    X
              NODE1 / NODE2
```

Toto je scenár požadovaný zadaním: lokálna práca pokračuje a sync operácie
čakajú v outboxe. Dashboard ho simuluje tlačidlom **Izolovať uzol**.

### 2. Pád API kontajnera
PostgreSQL zostáva spustený, ale web/API uzla nefunguje.

```powershell
docker compose -f docker/docker-compose.yml stop node3
docker compose -f docker/docker-compose.yml start node3
```

Toto testuje crash aplikačnej služby. Lokálny používateľ počas pádu API
pracovať nemôže.

### 3. Pád PostgreSQL
API kontajner môže bežať, ale jeho databáza je nedostupná.

```powershell
docker compose -f docker/docker-compose.yml stop node3-db
docker compose -f docker/docker-compose.yml start node3-db
```

Toto testuje DB dependency a degraded health, nie offline-first schopnosť.

### Celý uzol
Ak chceš simulovať úplnú stratu hostiteľa:

```powershell
docker compose -f docker/docker-compose.yml stop node3 node3-db
docker compose -f docker/docker-compose.yml start node3-db node3
```

## Prečo dashboard fyzicky nezastavuje Docker kontajner

Aby web aplikácia mohla sama volať Docker Engine, museli by sme jej sprístupniť
Docker socket alebo vytvoriť osobitný control-plane service. To dáva aplikácii
veľmi silné oprávnenia nad hostiteľom a pre semestrálny demo projekt je to
zbytočné.

Navyše ak by NODE3 skutočne zastavil vlastný API kontajner, jeho dashboard by
okamžite prestal existovať a tlačidlo „Zapnúť“ by už nemalo kde bežať.

Preto UI tlačidlo simuluje sieťovú partition na aplikačnej vrstve. Skutočné
container crash scenáre sa testujú Docker príkazmi osobitne.

## Alembic migrácie

Alembic je verzovací systém pre databázovú schému.

Aktuálna revision:

```text
20261027_0001
```

Pri štarte Docker API sa vykoná:

```bash
alembic upgrade head
```

Až potom sa spustí Uvicorn. Budúca zmena schémy sa má realizovať novou migration
revision, aby všetky tri PostgreSQL databázy prešli rovnakým postupom.


## Swarm lab: izolácia, VPN a klientsky prístup (2026-11-19)

- UI Izolovať uzol je aplikačný fault injection, nie zmena firewallu ani členstva v Swarme. Lokálny CRUD/DB a health zostávajú dostupné; inbound/outbound sync je blokovaný. Stav je iba v pamäti API, po reštarte connected.
- tailscale down na NODE3 preruší reálny transport používaný control plane aj overlay. Predtým pripraviť konzolu VM a miestny LAN SSH tunel. Návrat: tailscale up, nie nový swarm join.
- swarm leave/drain/node rm sú administratívne zásahy; nepoužívať ich na demo offline práce.
- Worker s výpadkom ostáva registrovaný a môže byť Down; lokálne úlohy môžu ďalej bežať. Po návrate siete má obnoviť komunikáciu.
- Každá VM aj klientsky Windows sú samostatné Tailscale zariadenia. Účet sa môže líšiť; rozhodujú spoločný tailnet a pravidlá prístupu. Pomlčka v status nie je sama osebe chyba, active označuje komunikáciu.
- Aktuálny NODE3 je 100.75.172.119. Status.Addr môže ukazovať správnu control adresu, hoci overlay Peers ešte obsahujú starú data-path adresu. Tento konkrétny incident bol opravený novým worker joinom so správnou advertise/data IP a obnovením labelu.
- Staršie Compose stop/start príklady vyššie sú iba pre lokálny Compose; pri Swarm acceptance používajte presne dokument 07.
- Samotné zobrazenie dát po reconnecte nie je dôkazom perzistencie: stratu môže zakryť replikácia. Overte DB ešte pred spustením API a prežitie pending outboxu.
- Aktuálny model má jeden manager, lokálne DB volumes a placement constraints. Neposkytuje HA riadenia ani automatickú migráciu DB dát na iný host.

Presné príkazy a očakávané výsledky: [07 – manuálne testy](07-acceptance-tests.md).


## Distribuované ID, logické hodiny a integrita
UUIDv5 je deterministické UUID: rovnaký station_code vytvorí rovnaký global_id aj na inom uzle. Logická verzia sa pri lokálnej zmene zvýši; pri konflikte sa porovná (version, writer, event_id), nie čas na PC. Tombstone drží verziu DELETE aj po fyzickom odstránení stanice. Stará operácia sa potvrdí ako stale_ignored a neprepíše novší stav. Manifest zoradí záznamy podľa kódu a vypočíta SHA-256 z kanonického JSON vrátane verzií a tombstones. Rovnaký hash je dôkaz rovnakého snímku, nie garantovaný transakčný snapshot celého clustra.


## Bezpečný upgrade a centralizované logovanie
CI testuje SQLite aj PostgreSQL, Chromium overuje Delete UI. CD workflow používa dôveryhodného self-hosted runnera na Swarm manageri a explicitné potvrdenie záloh. Docker Secrets poskytujú súbory v /run/secrets; POSTGRES_PASSWORD_FILE neotáča heslo existujúcej DB. Sync token sa posiela len peer API v hlavičke X-BranchDesk-Sync. Collector spája logy šiestich služieb do managerovho journald, pri výpadkoch nebráni lokálnemu chodu; opakovaný zber môže duplikovať riadky.


## Host publish vs ingress
Swarm ingress routing mesh umožňuje port služby na ľubovoľnom hostiteľovi. Host publish sprístupní port iba na hostiteľovi, kde beží task. Pri jednom pevne umiestnenom API na VM je priama Tailscale HTTP trasa vhodná pre replikačné spojenia. Overlay ostáva pre interné DB spojenie; priamy peer transport nezaručuje dostupnosť lokálnej DB pri každom výpadku.

## Zosúladenie replík (anti-entropy)
Outbox odosiela zapísané operácie. Keď sa databáza vráti do staršieho stavu aj s prázdnym outboxom, periodické porovnanie manifestov môže obnoviť novšiu verziu, ktorú zhodne držia oba ostatné uzly. Funguje aj pre tombstone a zachováva pôvodné identifikátory udalosti. Obnova potrebuje dostupné dáta na peeroch, preto zálohy zostávajú dôležité.
