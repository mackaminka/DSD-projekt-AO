# ARCHITECTURE DECISIONS

Dokument zachytáva rozhodnutia, ktoré významne ovplyvňujú architektúru alebo spôsob práce.

## D001 – Jedna spoločná codebase
**Rozhodnutie:** Všetky uzly používajú rovnaký kód a rovnaký Docker image.

**Dôvod:** Zadanie požaduje rovnaký obraz aplikácie s odlišnou konfiguráciou `NODE_ID`.

**Dôsledok:** Rozdiely medzi uzlami riešime konfiguráciou, nie samostatnými verziami kódu.

## D002 – Samostatná databáza pre každý node
**Rozhodnutie:** NODE1, NODE2 a NODE3 majú vlastný PostgreSQL kontajner a volume.

**Dôvod:** Uzol má byť autonómny a pokračovať v lokálnej práci aj pri strate siete.

**Dôsledok:** Údaje musíme explicitne synchronizovať medzi databázami.

## D003 – Synchronizácia na aplikačnej vrstve
**Rozhodnutie:** Primárny návrh nebude postavený na PostgreSQL multi-master replikácii. Zmeny synchronizujeme ako aplikačné operácie cez REST.

**Dôvod:** Tento model prirodzene demonštruje offline režim, durable outbox, retry a idempotenciu.

**Dôsledok:** Implementujeme vlastnú evidenciu synchronizačných operácií a doručenia.

## D004 – UUID identifikátory
**Rozhodnutie:** Distribuované objekty a synchronizačné operácie používajú UUID.

**Dôvod:** Viac uzlov môže nezávisle vytvárať záznamy bez centrálneho generátora ID.

## D005 – Eventual consistency
**Rozhodnutie:** Počas sieťového výpadku môžu uzly dočasne obsahovať rozdielne verzie dát.

**Dôvod:** Offline práca vylučuje požiadavku na synchronné potvrdenie všetkých uzlov.

**Dôsledok:** Po obnovení spojenia musí synchronizácia uzly postupne zosúladiť.

## D006 – Spoločný main ako aktuálny tímový workflow
**Rozhodnutie:** Tím zatiaľ pracuje priamo cez jeden spoločný branch `main`.

**Dôvod:** Projekt tvoria dvaja študenti a cieľom je čo najjednoduchšie zdieľanie aktuálneho stavu aj s AI asistentmi.

**Dôsledok:** Pred každou prácou treba vykonať `git pull`, robiť malé logické commity a po každom kroku aktualizovať `PROJECT_STATE.md`. Ak začne súbežná práca spôsobovať konflikty, rozhodnutie prehodnotíme a zavedieme krátke feature branches.

## D007 – PROJECT_STATE ako spoločný kontext
**Rozhodnutie:** `PROJECT_STATE.md` je centrálny zdroj aktuálneho stavu, ďalšieho plánu, runbooku a handoff informácií.

**Dôvod:** Na projekte budú pracovať dvaja ľudia a viac AI asistentov. Všetci potrebujú rovnaký, verzovaný kontext.

**Dôsledok:** Každý dokončený krok musí aktualizovať PROJECT_STATE a PROJECT_LOG.
