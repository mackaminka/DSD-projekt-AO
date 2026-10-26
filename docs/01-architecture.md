# 01 – Architektúra

## Základný model

Každý uzol je samostatná inštancia systému.

```text
NODE1                    NODE2                    NODE3
┌──────────────┐        ┌──────────────┐        ┌──────────────┐
│ API / Web    │        │ API / Web    │        │ API / Web    │
├──────────────┤        ├──────────────┤        ├──────────────┤
│ Sync worker  │        │ Sync worker  │        │ Sync worker  │
├──────────────┤        ├──────────────┤        ├──────────────┤
│ PostgreSQL   │        │ PostgreSQL   │        │ PostgreSQL   │
└──────┬───────┘        └──────┬───────┘        └──────┬───────┘
       │                       │                       │
   volume-1                volume-2                volume-3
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

Predbežne volíme synchronizáciu na aplikačnej vrstve namiesto databázovej multi-master replikácie.

Pri business zmene:
1. aplikácia zmení lokálne dáta,
2. v rovnakej DB transakcii vytvorí synchronizačnú operáciu,
3. worker nájde neodoslané operácie,
4. odošle ich ostatným uzlom,
5. cieľový uzol operáciu aplikuje.

## Outbox

Predbežná tabuľka:

```text
sync_operations
- operation_id UUID
- origin_node
- entity_type
- entity_id
- operation_type
- payload
- created_at
```

Doručenie jednotlivým peerom:

```text
operation_delivery
- operation_id
- target_node
- status
- attempt_count
- last_attempt
```

## Idempotencia

Prijímajúci uzol si eviduje už aplikované operácie:

```text
applied_operations
- operation_id
- applied_at
```

Ak rovnaká operácia príde opakovane, nevykoná sa druhýkrát.

## Konzistencia

Použijeme model **eventual consistency**. Počas výpadku môžu mať uzly dočasne rozdielne dáta. Po obnovení komunikácie ich synchronizačný mechanizmus postupne zosúladí.

## Deployment

### Základná simulácia
Tri uzly možno spustiť na jednom počítači cez Docker Compose. Toto overuje
samostatnú konfiguráciu uzlov, ich API a per-node úložiská, ale neoveruje
komunikáciu medzi rôznymi Docker hostiteľmi.

### Nasadenie pre plné hodnotenie
Uzly NODE1, NODE2 a NODE3 musia bežať na troch virtuálnych strojoch alebo
samostatných Docker hostiteľoch. Hosty sa pridajú do jedného Docker Swarm
clustra; Swarm overlay network umožní kontajnerom komunikovať naprieč týmito
hostiteľmi. `docker/docker-compose.swarm.yml` definuje overlay sieť a
placement constraints, ktoré priraďujú každý uzol na jeho hostiteľa.

Multi-host nasadenie a komunikácia cez overlay sieť sú samostatným krokom
overenia a nesmú sa považovať za splnené iba úspešnou lokálnou Compose simuláciou.

### Aktuálna databáza
Aplikácia momentálne používa SQLite. Každý uzol má preto vlastný SQLite súbor
v persistentnom volume; PostgreSQL z diagramu cieľovej architektúry zatiaľ nie
je implementované.
