# Upgrade 0.6 – koordinované nasadenie variantu 2

**Predpoklad:** PR je skontrolovaný a testy prešli, z main je publikovaný image s tagom sha-<full commit SHA>. Nepoužívajte nový protokol na jednom uzle popri dvoch starých. Nedáta sa nemažú, ale starý protokol nevie verzované operácie korektne interpretovať. Tento postup je určený pre existujúci Swarm s tromi zdravými uzlami.

## Pred upgrade
1. Na všetkých troch ukončite simuláciu izolácie, obnovte Tailscale a zastavte používateľské zápisy. Počkajte na pending=0. Overte rovnaké stanice; ak sa líšia, najskôr vyriešte starú nekonzistenciu.
2. Na managerovi po checkout novej verzie: `python3 scripts/check-cluster.py --ip 100.109.121.125`.
3. Na každej z VM (skript musí byť dostupný lokálne) zálohujte jej vlastnú DB: `sudo bash scripts/backup-local-db.sh node1` (na node2/node3 zmeňte argument). Archívy v /var/backups/branchdesk skopírujte na bezpečné miesto mimo VM. Skript kontroluje TOC archívu; nenahrádza skúšku obnovy.
4. Overte GitHub Actions úspešné SQLite, PostgreSQL, Chromium testy a image sha-<full SHA>. Pri privátnom GHCR sa na managerovi prihláste cez `sudo docker login ghcr.io` s oprávneným read:packages tokenom (nezadávajte token v príkazovom riadku).

## Nasadenie (NODE1 manager)
```bash
cd ~/DSD-projekt-AO
git switch main
git pull --ff-only
git rev-parse HEAD
sudo bash scripts/deploy-swarm.sh "$(git rev-parse HEAD)" --backups-verified
```
Ak HEAD je len dokumentačný commit bez image, použite presný SHA úspešného publish workflow (musí byť predkom HEAD). Skript skontroluje cluster, stiahne konkrétny image, zastaví všetky tri API, vykoná stack deploy, počká na zdravie a rovnaké manifesty. PostgreSQL volumes zachová. Počas údržby nezapisujte dáta. Ak zlyhá, pozrite service ps/logs a opravte príčinu; nespúšťajte starú verziu s novými údajmi a nemažte volumes. Migrácia 0002 odmieta legacy pending, nevyprazdňujte outbox ručne.

## Voliteľné Docker Secrets
Na managerovi: `sudo bash scripts/create-swarm-secrets.sh` (zadajte existujúce DB heslo všetkých troch DB; skript ho nezobrazuje). Potom deploy s dodatočným `--secure`. Pre všetky tri API sa nastaví spoločný sync token a DB URL zo secrets, pre PostgreSQL password file. Toto **nerotuje** heslo už existujúcej databázy; vývojové heslo z pôvodnej konfigurácie je známe, preto ho pred reálnou prevádzkou rotujte koordinovane. Ochrana sync endpointu je voliteľná; dashboard a CRUD nie sú autentifikované, zostávajú v dôveryhodnom tailnete/labe. Docker Secrets skript neprepisuje existujúce secrets; ak zlyhá uprostred, skontrolujte vytvorené secrets a nepoužite nekompletnú konfiguráciu. Ak už používate secure stack, použite --secure aj pri ďalšom deployi.

## Centralizované logovanie
Na managerovi `sudo bash scripts/install-central-logging.sh`. Zber nasleduje logy všetkých šiestich služieb do systemd journald. Čítanie: `sudo journalctl -u branchdesk-central-logs -f` alebo `sudo journalctl -u branchdesk-central-logs --since "10 minutes ago"`. Pri reconnecte sa opakuje posledná hodina (max 1000 riadkov/službu); možné duplicity a medzery pri dlhom odpojení. Neovplyvňuje lokálnu prácu uzlov. Overte perzistentný journal podľa systemd konfigurácie. Zastavenie: `sudo systemctl disable --now branchdesk-central-logs`.

## Voliteľné automatizované nasadenie
Workflow Deploy BranchDesk to existing Swarm je manuálne spúšťaný z main. Vyžaduje dedikovaného dôveryhodného self-hosted Linux runnera s labelom branchdesk-manager, prístupom k Docker managerovi a GHCR; nastavte ho na NODE1. Docker socket je root-ekvivalent, nepoužívajte runner pre nedôveryhodné PR. GitHub environment branchdesk-deployment odporúčame chrániť schválením, ak to plán GitHub podporuje. Nastavte premennú BRANCHDESK_MANAGER_IP (predvolená 100.109.121.125), pred spustením zálohujte všetky DB a zmrazte zápisy. Workflow spustí rovnaký deploy skript. Runner nie je súčasťou aplikácie, jeho registrácia a test sú manuálne. Bežný CI push iba publikuje image, neaktualizuje živý Swarm bez schválenia.

## Overenie
- GET /health na troch portoch: správny node_id, database ok, connected.
- /sync/manifest a /sync/manifests: rovnaký SHA-256, počty, UUID, verzie, origin, tombstones, integrity_ok, pending=0.
- Vytvoriť názov s apostrofom, zrušiť Delete dialóg, znovu potvrdiť mazanie, overiť replikáciu.
- S1–S7 podľa docs/07-acceptance-tests.md, zvlášť reálna VPN izolácia a zachovanie lokálnej práce, DB reštart a konflikt.
- Pre nový konflikt dve súbežné úpravy rovnakej stanice na rôznych uzloch, potom reconnect. Zhodný stav a checksum.
- Kontrolný hash je dôkaz rovnakých pozorovaných snímok, nie globálny transakčný snapshot.
- V prípade starej divergencie mechanizmus iba deteguje rozdiel; automatická anti-entropy oprava starého nekonzistentného stavu nie je implementovaná.
