# 05 – WSL2 + Tailscale Swarm lab

Toto je kanonický praktický runbook pre multi-host BranchDesk lab bez troch
klasických virtuálnych strojov.

## Cieľová topológia

Používame presne jednu klasickú Hyper-V VM a dva WSL2 Linux hosty:

```text
Notebook A
├── Hyper-V Ubuntu VM: branchdesk-node1
└── WSL2 Ubuntu:       branchdesk-node2

Notebook B
└── WSL2 Ubuntu:       branchdesk-node3
```

Každý z týchto troch Linux hostov má:
- vlastný Docker Engine / dockerd,
- vlastnú Tailscale adresu,
- vlastné lokálne Docker volumes,
- vlastný BranchDesk API + PostgreSQL pár podľa placement labelu.

Docker Desktop engine sa do Swarmu nepoužíva. Na notebookoch používame natívny
Docker Engine nainštalovaný priamo vo WSL2 Ubuntu.

## Prečo nie Docker Desktop ako Swarm node

Docker Desktop na Windowse prevádzkuje Linux Docker Engine vo vlastnom
internom prostredí. Windows VPN/LAN adresa nie je automaticky systémovou
adresou tohto dockerd.

Reálny test na notebooku s Hamachi IP skončil pri:

```text
docker swarm init --advertise-addr 25.7.211.2 --data-path-addr 25.7.211.2

Error:
must specify a listening address because the address to advertise is not
recognized as a system address
```

Preto Docker Desktop zostáva lokálny development runtime a Swarm hosty sú
samostatné Linux Docker Engines.

## Prečo Tailscale

Tailscale beží priamo vo všetkých troch Linux prostrediach a každému pridelí
vlastnú stabilnú 100.x.x.x adresu.

Swarm potom používa túto adresu priamo:

```text
--advertise-addr <TAILSCALE_IP>
--data-path-addr <TAILSCALE_IP>
```

Notebooky teda nemusia byť v jednej fyzickej LAN. Môžu byť:
- na rovnakej Wi-Fi,
- na rôznych Wi-Fi,
- na mobilnom hotspote,
- alebo na iných internetových pripojeniach.

Mobilný hotspot slúži iba ako internetové pripojenie; peer-to-peer komunikáciu
rieši Tailscale.

Dôležité: pre tento lab neinštaluj/nepúšťaj Tailscale zároveň vo Windows hoste
a v jeho WSL2 node. Tailscale pre WSL2 upozorňuje na problémy pri dvojitom
tunelovaní. Tailscale používame priamo vo WSL2 a v NODE1 VM.

## NODE1 – existujúca Hyper-V VM

Aktuálny NODE1:
- hostname: `branchdesk-node1`,
- Ubuntu 26.04.1 LTS,
- Docker Engine funkčný,
- Swarm zatiaľ inactive.

Hamachi už nie je kanonická sieťová vrstva. Môže zostať nainštalované počas
prechodu, ale pred Swarm testom ho odporúčame odhlásiť alebo odstrániť, aby bola
aktívna iba jedna VPN cesta.

### Tailscale na NODE1

```bash
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up --hostname=branchdesk-node1
tailscale ip -4
tailscale status
```

Zapíš si:

```text
NODE1_TAILSCALE_IP=100.x.x.x
```

## NODE2 – WSL2 na notebooku A

### 1. Windows PowerShell ako Administrator

```powershell
wsl --install -d Ubuntu-24.04
```

Po inštalácii/reštarte over:

```powershell
wsl -l -v
```

Distribúcia musí mať VERSION = 2.

### 2. Docker Desktop integrácia

Ak je na notebooku Docker Desktop:
- Docker Desktop -> Settings -> Resources -> WSL Integration,
- pre Ubuntu, ktorú používame ako BranchDesk node, integráciu vypni,
- počas prvého Swarm setupu je najjednoduchšie Docker Desktop úplne ukončiť.

Cieľ je, aby príkaz `docker` vo WSL komunikoval s vlastným dockerd vo WSL,
nie s Docker Desktop enginom.

### 3. Persistentný hostname + systemd

Vo WSL Ubuntu:

```bash
sudo nano /etc/wsl.conf
```

Obsah:

```ini
[boot]
systemd=true

[network]
hostname=branchdesk-node2
```

Potom z Windows PowerShellu:

```powershell
wsl --shutdown
```

Znova otvor Ubuntu a over:

```bash
hostname
systemctl is-system-running
```

Hostname má byť `branchdesk-node2`.

### 4. Docker Engine vo WSL

Pre školský lab možno použiť Docker convenience installer:

```bash
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER
newgrp docker
```

Over:

```bash
docker --version
docker info
docker run --rm hello-world
```

`docker info` musí ukázať:

```text
Swarm: inactive
OSType: linux
Name: branchdesk-node2
```

### 5. Tailscale vo WSL2

```bash
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up --hostname=branchdesk-node2
tailscale ip -4
tailscale status
```

Zapíš:

```text
NODE2_TAILSCALE_IP=100.x.x.x
```

## NODE3 – WSL2 na notebooku B

Zopakuj NODE2 postup s hostname:

```text
branchdesk-node3
```

a zapíš:

```text
NODE3_TAILSCALE_IP=100.x.x.x
```

## Sieťový checkpoint

Na všetkých troch nodes:

```bash
tailscale status
```

NODE1 musí vedieť:

```bash
ping -c 4 <NODE2_TAILSCALE_IP>
ping -c 4 <NODE3_TAILSCALE_IP>
```

NODE2:

```bash
ping -c 4 <NODE1_TAILSCALE_IP>
ping -c 4 <NODE3_TAILSCALE_IP>
```

NODE3:

```bash
ping -c 4 <NODE1_TAILSCALE_IP>
ping -c 4 <NODE2_TAILSCALE_IP>
```

Ak ICMP blokuje firewall, použi aj TCP test na NODE1 SSH port 22.

Swarm potrebuje medzi Linux hostmi:
- TCP 2377,
- TCP + UDP 7946,
- UDP 4789.

Tieto porty nepovolujeme do verejného internetu; komunikácia ide cez Tailscale.

## Inicializácia Swarmu

Až keď všetky tri Tailscale nodes fungujú.

Na NODE1:

```bash
docker swarm init \
  --advertise-addr <NODE1_TAILSCALE_IP> \
  --data-path-addr <NODE1_TAILSCALE_IP>
```

Získaj worker join command:

```bash
docker swarm join-token worker
```

NODE2:

```bash
docker swarm join \
  --token <WORKER_TOKEN> \
  --advertise-addr <NODE2_TAILSCALE_IP> \
  --data-path-addr <NODE2_TAILSCALE_IP> \
  <NODE1_TAILSCALE_IP>:2377
```

NODE3:

```bash
docker swarm join \
  --token <WORKER_TOKEN> \
  --advertise-addr <NODE3_TAILSCALE_IP> \
  --data-path-addr <NODE3_TAILSCALE_IP> \
  <NODE1_TAILSCALE_IP>:2377
```

Na NODE1:

```bash
docker node ls
```

Očakávanie: tri nodes v stave Ready.

## Placement labels

Na NODE1 manageri podľa hostname:

```bash
docker node update --label-add branchdesk-node=node1 branchdesk-node1
docker node update --label-add branchdesk-node=node2 branchdesk-node2
docker node update --label-add branchdesk-node=node3 branchdesk-node3
```

## Overlay

Na NODE1:

```bash
docker network create --driver overlay --attachable branchdesk-overlay
docker network ls
```

Potom pokračuj podľa `docs/04-multi-host-deployment.md` s GHCR a
`docker/docker-stack.yml`.

## Stop checkpoint pred deployom BranchDesk

Musí platiť:
- [x] NODE1 = existujúca Hyper-V Ubuntu VM,
- [ ] NODE2 = WSL2 Ubuntu na notebooku A,
- [ ] NODE3 = WSL2 Ubuntu na notebooku B,
- [ ] Docker Engine funguje na každom node,
- [ ] Tailscale funguje priamo v každom Linux node,
- [ ] máme tri unikátne Tailscale IP,
- [ ] nodes sa navzájom dosiahnu,
- [ ] NODE1 je Swarm manager,
- [ ] NODE2/NODE3 sú workers,
- [ ] `docker node ls` ukazuje tri Ready nodes,
- [ ] placement labels sú nastavené,
- [ ] `branchdesk-overlay` existuje.
