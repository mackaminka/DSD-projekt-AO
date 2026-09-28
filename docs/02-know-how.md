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
Úložisko, ktorého životný cyklus nie je viazaný na konkrétny kontajner. Použijeme ho pre PostgreSQL, aby dáta prežili reštart alebo opätovné vytvorenie DB kontajnera.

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

## ORM
Object-Relational Mapping. Umožňuje mapovať databázové tabuľky na objekty v Pythone. Plánujeme SQLAlchemy.

## Alembic
Nástroj na databázové migrácie pre SQLAlchemy. Migrácia opisuje zmenu schémy DB.

## CI/CD
**CI – Continuous Integration:** automatické testovanie a kontrola zmien.

**CD – Continuous Delivery/Deployment:** automatizované pripravenie alebo nasadenie novej verzie.
