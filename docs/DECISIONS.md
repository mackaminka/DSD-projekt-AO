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


## D008 – PostgreSQL v Dockeri, SQLite iba pre testy/fallback
**Rozhodnutie:** Každý produkčný Docker uzol používa vlastný PostgreSQL kontajner.
Aplikácia pristupuje k DB cez SQLAlchemy. SQLite zostáva iba ako jednoduchý
fallback pre priame lokálne spustenie a ako izolovaný backend automatických testov.

**Dôvod:** Zadanie explicitne požaduje databázový kontajner pri každom uzle.
SQLAlchemy umožňuje zachovať rovnakú aplikačnú logiku pre PostgreSQL aj ľahké
SQLite testy.

**Dôsledok:** Compose obsahuje šesť služieb: tri API + tri PostgreSQL DB.
Každá DB má vlastný persistentný volume a API dostáva vlastné `DATABASE_URL`.

## D009 – Business zmena a outbox v jednej transakcii
**Rozhodnutie:** Pri lokálnom CREATE/UPDATE/DELETE sa business zmena a príslušné
`sync_outbox` záznamy zapisujú cez rovnaké DB connection a commit.

**Dôvod:** Outbox pattern má garantovať, že business zmena nemôže byť potvrdená
bez trvalého záznamu, že sa má synchronizovať.

**Dôsledok:** Ak transakcia zlyhá, neuloží sa ani doménová zmena, ani outbox.
Po úspešnom commite je operácia bezpečne pripravená na retry.


## D010 – Aktuálna demo doména sú nabíjacie stanice
**Rozhodnutie:** Distribuované správanie demonštrujeme na entite nabíjacej
stanice (`charging_stations`), nie na pôvodne navrhnutých helpdesk ticketoch.

**Dôvod:** Reálny implementovaný CRUD, dashboard, sync payload aj testy už
pracujú so stanicami. Dokumentácia musí opisovať skutočný systém, aby ďalší
člen tímu alebo AI nezačal paralelne implementovať inú doménu.

**Dôsledok:** Názov projektu BranchDesk zatiaľ nemeníme, ale všetka ďalšia
business funkcionalita má nadväzovať na nabíjacie stanice, pokiaľ tím výslovne
nerozhodne inak.


## D011 – Výpadok pre demo simulujeme ako sieťovú izoláciu
**Rozhodnutie:** Primárny offline scenár sa simuluje aplikačným fault-injection
prepínačom. API a PostgreSQL ostanú dostupné lokálne, ale inbound/outbound
replikácia sa pozastaví.

**Dôvod:** Zadanie požaduje, aby uzol počas odpojenia od siete pokračoval v
lokálnej práci. Zastavenie API alebo DB by túto vlastnosť nedemonštrovalo.

**Dôsledok:** Dashboard má tlačidlo Izolovať/Pripojiť uzol. Skutočné Docker
stop scenáre sa používajú osobitne na test pádu aplikácie alebo databázy.
Docker socket sa úmyselne nemountuje do aplikácie iba kvôli demo tlačidlu.

## D012 – Alembic je kanonický mechanizmus verzií DB schémy
**Rozhodnutie:** Docker API pred štartom vykoná `alembic upgrade head`.
Prvá revision `20261027_0001` je baseline-safe aj pre DB, ktoré už obsahujú
tabuľky vytvorené starším `metadata.create_all()`.

**Dôvod:** Schéma distribuovaných DB musí byť reprodukovateľná a verzovaná.

**Dôsledok:** Budúce zmeny tabuliek sa majú robiť novou Alembic revision,
nie ručnými ALTER príkazmi ani iba zmenou SQLAlchemy metadata.


## D013 – Oddelený Compose a Swarm stack
**Rozhodnutie:** Lokálny development používa `docker/docker-compose.yml`.
Reálne multi-host nasadenie používa samostatný `docker/docker-stack.yml`.

**Dôvod:** Docker Compose a Docker Swarm majú odlišné deployment správanie.
Swarm `docker stack deploy` nestavia `build:` image na worker hostoch a
nepotrebuje Compose startup dependency logiku. Samostatný stack súbor je
prehľadnejší než vrstvenie lokálneho Compose override súborom.

**Dôsledok:** `docker/docker-compose.swarm.yml` bol odstránený. Multi-host
zmeny sa robia v `docker/docker-stack.yml`.

## D014 – Spoločný aplikačný image distribuujeme cez GHCR
**Rozhodnutie:** Kanonický multi-host image je
`ghcr.io/mackaminka/dsd-projekt-ao:latest`, publikovaný GitHub Actions
workflowom.

**Dôvod:** V Swarme musí rovnaký image vedieť stiahnuť každý worker. Registry
odstraňuje potrebu manuálne buildovať rovnaký image na troch strojoch.

**Dôsledok:** Push relevantných aplikačných súborov do `main` spúšťa image
build/push. Pri private GHCR package treba registry autentizáciu a deploy
s `--with-registry-auth`.


## D015 – Reálny multi-host lab používa nezávislý Compose + Tailscale
**Rozhodnutie:** Kanonický školský multi-host deployment používa tri autonómne
Docker hosty bez spoločného Docker Swarmu:
- NODE1 = existujúca Ubuntu Hyper-V VM + Docker Engine,
- NODE2 = Windows notebook A + Docker Desktop,
- NODE3 = Windows notebook B + Docker Desktop.

Každý host spúšťa iba svoj API + PostgreSQL pár cez
`docker/docker-compose.node.yml`. Hosty sa navzájom prepájajú cez Tailscale a
peer URL smerujú na stabilné Tailscale IP adresy hostiteľov.

**Dôvod:** BranchDesk už rieši distribúciu na aplikačnej vrstve cez REST,
durable outbox, retry a idempotenciu. Swarm nie je nutný pre replikáciu.
Reálny pokus použiť Windows Hamachi IP ako Docker Desktop Swarm
`--advertise-addr`/`--data-path-addr` zlyhal, pretože táto Windows IP nie je
systémovou adresou interného Docker Engine. Vytvárať ďalšie Linux VM alebo
WSL2 iba kvôli Swarmu by zbytočne komplikovalo školský lab.

**Dôsledok:** `docker/docker-stack.yml` ostáva ako voliteľný experimentálny
deployment variant, nie ako kanonická cesta. `docs/04-multi-host-deployment.md`
opisuje Compose + Tailscale setup. Staré Hamachi/WSL Swarm runbooky boli
odstránené.


## D016 – Finálny deployment vyžaduje tri VM v Docker Swarme
**Rozhodnutie:** D015 je pre finálny školský deployment prekonané. Po opätovnom
overení požiadaviek zadania používame tri samostatné Ubuntu VM/Docker hosty v
jednom Docker Swarm clustri. NODE2 a NODE3 vzniknú ako Hyper-V kópie NODE1
golden image. Sieť medzi VM bude Tailscale priamo v Ubuntu.

**Dôvod:** Zadanie vyžaduje multi-host VM deployment a Docker Swarm. Docker
Desktop na Windowse nevedel použiť host Hamachi IP ako vlastnú Swarm
advertise/data adresu. Tri Linux VM odstránia túto vrstvu nejednoznačnosti.

**Dôsledok:** `docker/docker-stack.yml` je opäť kanonický finálny deployment.
`docker/docker-compose.node.yml` ostáva iba pomocný standalone variant.
Dashboard sa používa cez publikované Swarm porty; VM sa bežne spravujú cez SSH,
nie cez Hyper-V konzolu.


## D017 – Dva lokálne uzly a neskorší tretí worker (2026-11-15)
**Rozhodnutie:** NODE1 (manager) a NODE2 (worker) sú na Adamovom Hyper-V;
NODE3 (worker) bude na kamarátovom PC, prípadne vo VirtualBoxe. Týmto sa
spresňuje fyzické rozloženie D016. Sieť ostáva Tailscale priamo v Ubuntu VM.

**Dôsledok:** Bootstrap môže začať s dvoma hostmi po overení stabilnej siete;
tretí sa pridá worker joinom. Zhodný hypervízor ani klon nie sú podmienkou.
Finálny stack a acceptance vyžadujú tri labelované hosty. Jeden manager
nemá HA; výpadok Adamovho PC súčasne vyradí dva uzly.


## D018 – Distribuované verzie staníc a tombstones
Identita je UUIDv5 z globálne unikátneho station_code (rovnaký kód = rovnaká logická stanica; lokálne int ID zachované). Každá zmena má logickú verziu + writer + event_id; lexikograficky väčšia trojica vyhráva. Nejde o fyzický čas; súbežné zmeny majú deterministický tie-breaker. Po DELETE sa odstráni business riadok, ale metadata zostávajú ako tombstone; nová lokálna zmena rovnakého kódu použije vyššiu verziu. Staré záznamy majú neznámy pôvod legacy. PostgreSQL advisory lock / SQLite BEGIN IMMEDIATE serializujú lokálne zápisy a príjem. Manifest zahrňuje tombstones, verzie a globálne ID, nie lokálne číselné ID. Konflikty sa riešia na úrovni celého záznamu. Od 0.6.3 je k dispozícii obnova potvrdených verzií podľa D022. Všetky staré pending operácie musia byť doručené pred koordinovaným upgrade.


## D019 – Koordinovaný upgrade a voliteľná prevádzková konfigurácia
Pri prechode z neversionovaného protokolu sa zastavia všetky tri API až po zdravom preflight a zálohách; PostgreSQL volumes sa zachovajú. Image je pripnutý na SHA tag, deploy workflow je manuálne spúšťaný na dedikovanom manager runneri; živý deploy sa nespúšťa z push/PR. Secrets override je opt-in (existujúce DB heslo musí zodpovedať), centralizovaný collector neblokuje aplikácie pri výpadku managera. CRUD autentifikácia zostáva mimo rozsahu dôveryhodného labu.


## D020 – Peer REST cez Tailscale a host porty
Nahrádza interné peer DNS v Swarm konfigurácii, nie Swarm ani overlay. Dôvod: po VPN reconnecte NODE2 pretrvával timeout z NODE1 cez VIP aj task IP, priame HTTP cez Tailscale fungovalo. Host publish obíde aj ingress routing mesh. Každý API/DB pár ostáva na svojom označenom hostiteľovi, DB bez publikovaných portov, volumes a protokol nezmenené. Overiť reálny reconnect bez Docker restartu; lokálna overlay DB komunikácia môže byť stále ovplyvnená.


## D021 – Kontrolovaná izolácia replikačného transportu
Pri Hyper-V NAT samotné tailscale down môže ponechať odchádzajúce HTTP dostupné. Na NODE2 kombinovať VPN down s dočasnými blackhole /32 trasami k NODE1 a NODE3; obnoviť odstránením oboch trás a tailscale up. Používať LAN SSH/konzolu, nie VPN SSH. Test 25.11.2026 prešiel bez reštartu Dockeru, 12 staníc na každom uzle, pending=0. Podrobnosti docs/09-direct-tailscale.md. Nejde o úplné odpojenie VM od siete.

## D022 – Obnova verzií potvrdených oboma ostatnými uzlami
Pri dostupných, pripojených a konzistentných lokálnych databázach s prázdnymi outboxmi si každý uzol periodicky porovná manifesty cez existujúce dôveryhodné peer URL. Kandidát na obnovu musí byť na oboch ostatných uzloch totožný, musí mať verziu aspoň 1 a jeho kľúč musí byť väčší ako lokálny. Existujúca transakcia prijatia zaistí kontrolu aktuálnej verzie aj po načítaní manifestov. Obnova zachováva pôvodný event_id a používa nové ID doručenia. Ak sa peery nezhodnú, uzol im dá priestor na bežnú synchronizáciu a ponechá rozdiel viditeľný v dashboarde.
