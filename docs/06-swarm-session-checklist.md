# 06 – Checklist pred spoločným Swarm nasadením

Stav k 2026-11-15: NODE1/NODE2 majú nainštalovaný Tailscale 1.104.7,
prihlásenie Success a navzájom sa zobrazujú v tailscale status.
Aktívny ping, Swarm porty, overlay a registry pull zatiaľ neboli overené.
Swarm bootstrap odkladáme na spoločné stretnutie podľa preferencie tímu.
Nie je potrebná osobitná dvojuzlová konfigurácia.

| Uzol | Tailscale IPv4 | Rola |
|---|---|---|
| branchdesk-node1 | 100.109.121.125 | plánovaný manager |
| branchdesk-node2 | 100.84.65.31 | plánovaný worker |
| branchdesk-node3 | doplniť po príprave | plánovaný worker |

## Adam – pred stretnutím

Voliteľný jednoduchý test na NODE1:
```bash
tailscale ping --c 3 100.84.65.31
ping -c 3 100.84.65.31
```
Na NODE2:
```bash
tailscale ping --c 3 100.109.121.125
ping -c 3 100.109.121.125
```
Tieto testy nepreukazujú otvorenie Swarm TCP/UDP portov.
Ak používateľ nechce pokračovať, možno tu skončiť a obe VM korektne vypnúť:
`sudo poweroff`. Po zapnutí overiť `tailscale status`.
Nie je potrebné znovu inštalovať Tailscale.

Pre prístup z Windows na Tailscale IP musí byť aj Windows klient pripojený
do príslušného tailnetu a mať dovolený prístup. Inak ponechať SSH cez eth0 IP.
Dashboard v prehliadači cez Tailscale má rovnakú podmienku.

## Kamarát – pred stretnutím

- [ ] Ubuntu VM s internetom/DNS (VirtualBox je v poriadku).
- [ ] Hostname branchdesk-node3; SSH funkčné.
- [ ] Docker Engine, služba docker aktívna; hello-world úspešný.
- [ ] Docker verziu porovnať s NODE1 (29.1.3); nemiešať inštalačné balíky.
- [ ] Tailscale priamo v Ubuntu, zariadenie v ROVNAKOM tailnete ako NODE1/NODE2.
- [ ] Vlastný účet možno pozvať do tailnetu; nezdieľať heslo k Adamovmu účtu.
- [ ] Zaznamenať Tailscale IPv4 a overiť ping na oba uzly.
- [ ] Zistiť stav firewallu; pravidlá tailnetu/guest firewallu musia povoľovať komunikáciu.
- [ ] Swarm ponechať inactive, nevytvárať samostatný cluster.

Príkazy na kontrolu:
```bash
hostname
docker --version
sudo docker info --format '{{.Swarm.LocalNodeState}}'
systemctl is-active ssh docker tailscaled
tailscale ip -4
tailscale status
sudo ufw status
```

Čistá inštalácia: [05-vm-provisioning.md](05-vm-provisioning.md).
Docker príkazy vykonávať konzistentne pod používateľom s prístupom k Dockeru;
ak prístup nemá, použiť sudo. Aj registry login musí používať rovnaký kontext.

## Registry pripraviť ešte pred deployom

Na všetkých troch VM:
```bash
docker pull postgres:18-alpine
docker pull ghcr.io/mackaminka/dsd-projekt-ao:latest
```

Ak private image vráti denied, autentizovať sa do ghcr.io účtom/tokenom
s právom čítať balík, napr. interaktívne `docker login ghcr.io -u GITHUB_LOGIN`.
Token zadávať do password promptu, nie do príkazu, chatu ani Gitu.
Overiť existenciu publikovaného image; jeho build úspech nie je týmto dokumentom potvrdený.
Pred samotným deployom manager vykoná pull znova, aby latest nebol zastaraný.

Repozitár stačí mať na manageri:
```bash
git clone https://github.com/mackaminka/DSD-projekt-AO.git
cd DSD-projekt-AO
git switch main
git pull --ff-only
docker stack config -c docker/docker-stack.yml >/dev/null
```
Pre private Git repo použiť existujúcu autentizáciu; nedávať token do URL.
Ak už clone existuje, nevykonávať clone znovu, iba prejsť do priečinka a pull.
Workers nepotrebujú Python venv ani clone aplikácie; potrebujú prístup k image.

## Spoločné stretnutie – poradie

1. Zapnúť všetky VM, overiť Tailscale adresy, obojsmerný ping všetkých párov.
2. Overiť pravidlá: 2377 TCP na manager; 7946 TCP/UDP a 4789 UDP medzi všetkými uzlami.
   Nepovoľovať verejne; dostupnosť listenerov sa overuje až po init/join.
   Ping sám osebe nie je portový ani overlay test.
3. NODE1 inicializovať iba raz:
```bash
docker swarm init --advertise-addr 100.109.121.125 --data-path-addr 100.109.121.125
docker swarm join-token worker
```
4. NODE2 pripojiť (TOKEN nahradiť hodnotou z managera):
```bash
docker swarm join --token TOKEN --advertise-addr 100.84.65.31 --data-path-addr 100.84.65.31 100.109.121.125:2377
```
5. NODE3 analogicky so svojou Tailscale IP pre obe adresné voľby.
   Tokeny neukladať do dokumentácie.
6. Na NODE1 overiť `docker node ls`: tri Ready/Active, NODE1 Leader.
7. Priradiť labels a vytvoriť overlay podľa
   [runbooku 04](04-multi-host-deployment.md#6-placement-labels).
8. Overiť cross-node overlay prevádzku. Po deployi kontrolovať
   `/nodes/status` a reálnu REST synchronizáciu medzi hostmi; Ready členstvo samo nestačí.
   Pri timeoutoch diagnostikovať UDP 4789, firewall/tailnet pravidlá a MTU.
9. Deploy na manageri z koreňa aktuálneho repozitára:
```bash
docker stack deploy --with-registry-auth -c docker/docker-stack.yml branchdesk
docker stack services branchdesk
docker stack ps --no-trunc branchdesk
```
10. Očakávať šesť služieb 1/1; pri zlyhaní kontrolovať task error a service logs.
    Stack nečaká cez Compose depends_on; API môže počas štartu DB krátko reštartovať.
11. Z Windows pripojeného do tailnetu otvoriť:
    - http://100.109.121.125:8001/dashboard
    - http://100.109.121.125:8002/dashboard
    - http://100.109.121.125:8003/dashboard
12. Overiť health všetkých API, replikáciu, izoláciu/reconnect, pending outbox a persistence.
    Výsledky zapísať do PROJECT_STATE a PROJECT_LOG.

Existujúci stack má placement labels a tri lokálne DB volumes.
Bez NODE3 budú jeho služby Pending. Zlyhanie hosta nemigruje jeho lokálne DB dáta.
Nevykonávať `down -v`, volume prune ani reset clustra pri diagnostike.
Jeden manager je pre lab zvolený zámerne, nemá vysokú dostupnosť riadenia.

## Čo sa zámerne nemení

docker/docker-stack.yml už definuje 3 API + 3 DB a externú overlay sieť.
Pre čakanie na tretí host netreba vytvárať dočasný stack ani meniť aplikačný kód.
Vyššie uvedené príkazy sú pripravený runbook; v čase zápisu neboli vykonané.
