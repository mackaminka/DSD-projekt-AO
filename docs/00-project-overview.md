# 00 – Prehľad projektu

## Zadanie

Projekt rieši variant **Kontajnerizovaný distribuovaný informačný systém**.

Systém bude pozostávať minimálne z troch samostatných uzlov. Každý uzol bude mať vlastnú aplikáciu, vlastnú databázu a vlastné persistentné úložisko. Všetky uzly použijú rovnaký aplikačný image a budú sa rozlišovať konfiguráciou `NODE_ID`.

## Pracovná doména – BranchDesk

BranchDesk je jednoduchý systém na evidenciu servisných požiadaviek medzi viacerými pobočkami.

Ticket môže obsahovať:
- UUID,
- názov,
- popis,
- prioritu,
- stav,
- pobočku pôvodu,
- čas vytvorenia,
- čas poslednej zmeny.

Doména má zostať zámerne jednoduchá. Hlavným predmetom projektu nie je helpdesk, ale distribuované spracovanie dát.

## Prečo je doména vhodná

Na ticketoch sa dá prirodzene demonštrovať:
- lokálny zápis,
- replikácia a synchronizácia,
- výpadok uzla,
- offline práca,
- opätovné pripojenie,
- retry,
- idempotencia,
- konfliktné zmeny,
- eventual consistency.

## Typický scenár

1. NODE1 vytvorí ticket.
2. Ticket sa uloží do lokálnej DB NODE1.
3. Zmena sa zapíše ako synchronizačná operácia.
4. Worker odošle operáciu NODE2 a NODE3.
5. Cieľové uzly operáciu aplikujú vo svojich DB.
6. Ak je NODE3 offline, doručenie zostane uložené ako pending.
7. Po obnovení spojenia worker operáciu odošle znova.
8. Idempotencia zabezpečí, že opakované prijatie tej istej operácie nevytvorí duplikát.

## Roadmapa

0. Git, Docker, dokumentácia a workflow.
1. Základná FastAPI aplikácia.
2. PostgreSQL a CRUD ticketov.
3. Dockerizácia jedného uzla.
4. Tri uzly lokálne cez Compose.
5. NODE_ID a node-to-node komunikácia.
6. Outbox a evidencia synchronizačných operácií.
7. Automatická synchronizácia workerom.
8. Retry a idempotencia.
9. Offline uzol a reconnect.
10. Riešenie konfliktov.
11. Health checks a dashboard.
12. Tri VM / Docker hosty.
13. Docker Swarm a overlay network.
14. Centralizované logovanie.
15. CI/CD.
