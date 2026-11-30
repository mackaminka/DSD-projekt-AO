# Postup tvorby BranchDesku

BranchDesk je distribuovaná evidencia nabíjacích staníc pre Variant 2. Tri Ubuntu VM prevádzkujú rovnaký aplikačný image a po jednom PostgreSQL s pomenovaným volume. Nasledujú etapy od lokálneho prototypu po obnovu replík.

| Etapa | Čo sme vytvorili | Ako výsledok overiť alebo zdokumentovať |
|---|---|---|
| Lokálny prototyp | FastAPI, `NODE_ID`, `/health`, CRUD a dashboard. SQLite pre vývoj a izolované testy. | Swagger alebo dashboard s identitou uzla a testovacou stanicou. |
| Samostatné databázy | PostgreSQL, SQLAlchemy, Alembic, Compose s tromi API a tromi DB. Každá DB má vlastný volume. | `docker compose ps`, migrácie a konfigurácia volumes. |
| Replikácia | Lokálny zápis aj outbox v jednej transakcii, doručovanie cez REST, retry a evidencia prijatých operácií. | Zápis na jednom uzle a zhodná stanica na oboch peeroch. Pri izolácii ukázať pending a po návrate jeho vyprázdnenie. |
| Multi-host prevádzka | Tri Ubuntu VM v Hyper-V, Tailscale, Swarm placement, GHCR a samostatný host port na každej VM. Overlay spája API s jeho DB. | `docker node ls`, stav šiestich služieb a tri `/health` požiadavky. |
| Verzie a integrita | UUIDv5 odvodené zo `station_code`, logická verzia, deterministické poradie konfliktov, tombstones, SHA-256 manifest. | Jeden kód a jeho globálne ID, verzia, príznak deleted a tri hashe. |
| Stabilizácia 0.6.2 | Koordinovaný deploy s kontrolou named volumes a digestov, DB readiness a recovery postup. | Úspešný deploy, mount NODE2 a kontrola pred a po korektnom reštarte. |
| Obnova replík 0.6.3 | Periodické porovnanie manifestov obnoví novšiu verziu zhodne potvrdenú oboma dostupnými peermi pri prázdnych outboxoch. | Automatický test S8. Pri bežnom demo ukázať izolované zmazanie a výsledné zhodné manifesty. |

## Obhajoba a dôkazy

1. Spustite uzly A, B a C. Vytvorte na A testovaciu stanicu a overte replikáciu.
2. Izolujte B, potom vytvorte rôzne údaje na A a B. Na B skúste manuálnu synchronizáciu. Zaznamenajte, ktoré operácie čakajú a ktoré údaje sú zatiaľ iba lokálne.
3. Obnovte spojenie a sledujte, ako outboxy klesnú na nulu. Opakujte synchronizáciu a spočítajte výskyty testovacích kódov.
4. Porovnajte globálne ID, verzie, tombstones a hash. Korektne reštartujte B a overte zachovanie údajov.
5. K výsledku priložte screenshoty zdravého klastra, izolácie a pending, zhodných manifestov po reconnecte a stavu po reštarte.

## Doložené výsledky a hranice

Na 0.6.1 tím doložil izoláciu replikačného transportu a automatický návrat. Na 0.6.2 doložil nasadenie, zdravý klaster po reštarte NODE2 a manuálne obnovenie piatich tombstones. Na 0.6.3 je doložený úspešný CI a publikovaný image. Tím 30. 11. hlási funkčnú prevádzku. Skutočný digest nasadeného image a nový manuálny protokol sa zapisujú po kontrole VM.

Swarm má jediného managera. DB volumes sú viazané na konkrétne hosty. Obnova 0.6.3 potrebuje zhodné novšie dáta na oboch peeroch. Collector logov a manuálne spúšťaný deploy workflow sú v repozitári. Ich živé overenie zatiaľ nie je doložené.

Ďalšie podklady sú [stav projektu](../PROJECT_STATE.md), [architektúra](01-architecture.md), [akceptačné testy](07-acceptance-tests.md) a [koordinovaný deploy](10-stabilization-0.6.2.md).
