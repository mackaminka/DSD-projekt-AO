# 00 – Prehľad projektu

## Zadanie

Projekt rieši variant **Kontajnerizovaný distribuovaný informačný systém**.

Systém pozostáva minimálne z troch samostatných uzlov. Každý uzol má vlastnú
aplikáciu, vlastný databázový kontajner a vlastné persistentné úložisko.
Všetky API uzly používajú rovnaký aplikačný image a rozlišujú sa konfiguráciou
`NODE_ID`.

## Implementovaná doména – nabíjacie stanice

Aplikácia aktuálne eviduje nabíjacie stanice. Stanica obsahuje:
- lokálne DB `id`,
- unikátny `station_code`,
- typ konektora,
- stav (`free`, `charging`, `offline`, `reserved`),
- maximálny výkon v kW.

Doména je zámerne jednoduchá. Hlavným predmetom projektu je distribuované
spracovanie dát, nie komplexný informačný systém nabíjacej siete.

## Typický distribuovaný scenár

1. NODE1 vytvorí alebo zmení stanicu.
2. Business zmena a outbox operácie sa zapíšu v jednej DB transakcii.
3. Background worker odošle operácie NODE2 a NODE3.
4. Cieľové uzly operáciu aplikujú a `operation_id` zapíšu do
   `applied_operations`.
5. Ak je NODE3 offline, jeho outbox operácia ostane `pending`.
6. Worker ju opakovane skúša doručiť.
7. Po reconnecte NODE3 operáciu prijme.
8. Duplicitný retry je bezpečný vďaka idempotencii.

## Aktuálna lokálna architektúra

```text
node1 API  -> node1-db PostgreSQL -> node1-db-data
node2 API  -> node2-db PostgreSQL -> node2-db-data
node3 API  -> node3-db PostgreSQL -> node3-db-data
       \________ REST synchronizácia ________/
```

## Roadmapa

- [x] Git, dokumentácia a spoločný workflow
- [x] FastAPI aplikácia
- [x] CRUD nabíjacích staníc
- [x] dashboard a health panel
- [x] tri lokálne API uzly
- [x] aplikačný outbox
- [x] background sync worker
- [x] retry a idempotencia
- [x] SQLAlchemy databázová vrstva
- [x] PostgreSQL DB kontajner pre každý uzol
- [ ] manuálne overenie PostgreSQL Compose runtime/persistence
- [x] Alembic migrácie
- [ ] manuálne offline/reconnect testy
- [ ] konflikt handling
- [x] generic single-node Compose pripravený pre reálny multi-host deployment
- [x] CI test + GHCR image publish workflow
- [x] NODE1 Ubuntu VM + Docker Engine pripravený
- [x] NODE2 Ubuntu VM + Docker Swarm worker v Tailscale
- [x] NODE3 Ubuntu VM + Docker Swarm worker v spoločnom tailnete
- [ ] reálna multi-host REST synchronizácia overená
- [x] Swarm stack je kanonické finálne nasadenie: 3 hosty Ready, 6 služieb 1/1, health overený
- [ ] centralizované logovanie
- [ ] automatický CD deploy

## Stav nasadenia 2026-11-19

NODE1 100.109.121.125 (manager), NODE2 100.84.65.31 a NODE3 100.75.172.119 (workers). Nasadenie a health potvrdené tímom; reálna REST replikácia, offline/reconnect a perzistencia ešte čakajú na akceptačné testy. Postup: [07 – manuálne testy](07-acceptance-tests.md). UI tlačidlo simuluje blokovanie replikácie, reálne VPN odpojenie sa testuje osobitne.
