# 01 – Architektúra

## Základný model

Každý uzol je samostatná inštancia systému.

```text
NODE1                         NODE2                         NODE3
┌──────────────┐             ┌──────────────┐             ┌──────────────┐
│ node1 API    │◄── REST ───►│ node2 API    │◄── REST ───►│ node3 API    │
│ + sync worker│             │ + sync worker│             │ + sync worker│
└──────┬───────┘             └──────┬───────┘             └──────┬───────┘
       │ DATABASE_URL                │ DATABASE_URL                │ DATABASE_URL
       ▼                             ▼                             ▼
┌──────────────┐             ┌──────────────┐             ┌──────────────┐
│ node1-db     │             │ node2-db     │             │ node3-db     │
│ PostgreSQL   │             │ PostgreSQL   │             │ PostgreSQL   │
└──────┬───────┘             └──────┬───────┘             └──────┬───────┘
       ▼                             ▼                             ▼
 node1-db-data                  node2-db-data                  node3-db-data
```

Každý uzol:
- dokáže zapisovať lokálne,
- používa vlastnú databázu,
- nespolieha sa na spoločnú centrálnu DB,
- synchronizuje operácie s ostatnými uzlami.

## Rovnaký image, rozdielna konfigurácia

Všetky API kontajnery budú vytvorené z rovnakého Docker image. Rozdiel medzi uzlami bude napríklad:

```env
NODE_ID=node1
```

alebo:

```env
NODE_ID=node2
```

## Aplikačná synchronizácia

Uzly replikujú zmeny na aplikačnej vrstve cez REST. Každý má vlastný PostgreSQL.

Pri business zmene:
1. aplikácia zmení lokálne dáta,
2. v rovnakej DB transakcii vytvorí synchronizačnú operáciu,
3. worker nájde neodoslané operácie,
4. odošle ich ostatným uzlom,
5. cieľový uzol operáciu aplikuje.

## Outbox

Aktuálna implementácia používa tabuľku `sync_outbox`. Pre každý peer vznikne
samostatný durable záznam:

```text
sync_outbox
- operation_id
- origin_node
- target_node
- entity_type
- entity_code
- operation_type
- payload
- status
- created_at
- attempt_count
- last_error
```

Business zmena a príslušné outbox záznamy sa commitujú v jednej transakcii.

## Idempotencia

Prijímajúci uzol si eviduje už aplikované operácie:

```text
applied_operations
- operation_id
- applied_at
```

Ak rovnaká operácia príde opakovane, nevykoná sa druhýkrát.

## Konzistencia

BranchDesk používa **eventual consistency**. Počas výpadku uzly ukladajú zmeny lokálne, po návrate spojenia ich doručia z outboxu. `station_code` určuje globálne UUIDv5. Logickú verziu dopĺňajú `writer` a `event_id` pri rozhodovaní medzi súbežnými zmenami. Mazanie si ponechá tombstone. Manifest porovnáva verzie, globálne ID, údaje a tombstones cez SHA-256.

Od 0.6.3 môže uzol obnoviť novšiu verziu alebo tombstone, keď sa na nich zhodnú oba dostupné peery a všetky outboxy sú prázdne. Detaily sú v [D022](DECISIONS.md#d022--obnova-verzií-potvrdených-oboma-ostatnými-uzlami).

## Deployment

### Základná simulácia
Tri uzly možno spustiť na jednom počítači cez Docker Compose. Toto overuje
samostatnú konfiguráciu uzlov, ich API a per-node úložiská, ale neoveruje
komunikáciu medzi rôznymi Docker hostiteľmi.

### Nasadenie pre plné hodnotenie
Uzly NODE1, NODE2 a NODE3 musia bežať na troch virtuálnych strojoch alebo
samostatných Docker hostiteľoch. Všetky hosty patria do jedného Docker Swarm klastra. `docker/docker-stack.yml` definuje placement, overlay, DB volumes a host porty. Swarm publikuje API porty v režime `host`. Každý dashboard otvor cez adresu vlastnej VM. Peer REST ide priamo cez Tailscale a overlay spája každé API s jeho PostgreSQL.

### Aktuálna databáza
Docker Compose používa tri samostatné PostgreSQL kontajnery a tri samostatné
persistentné volumes. Databázový prístup je abstrahovaný cez SQLAlchemy.
SQLite ostáva iba ako fallback pri priamom vývoji bez `DATABASE_URL` a ako
izolovaný backend automatických testov.
