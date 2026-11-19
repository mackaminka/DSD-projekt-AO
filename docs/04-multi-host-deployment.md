# 04 – Reálny multi-host deployment: 3 Ubuntu VM + Docker Swarm

Toto je kanonický postup pre finálny školský deployment BranchDesk.

## Overený multi-host stav – 2026-11-19

| Host | Tailscale IPv4 | Rola | Docker Engine |
|---|---|---|---|
| branchdesk-node1 | 100.109.121.125 | manager / Leader | 29.1.3 |
| branchdesk-node2 | 100.84.65.31 | worker | 29.1.3 |
| branchdesk-node3 | 100.75.172.119 | worker | 29.9.3 |

Tím poskytol výstupy: všetky tri hosty Ready/Active, všetkých šesť služieb 1/1 a health každého API status=ok, database=ok, database_backend=postgresql.
Po oprave NODE3 funguje jeho health cez vlastnú IP aj cez NODE1:8003.
NODE3 mal pôvodnú IP 100.124.189.102 nesprávne uloženú v overlay data path; po opätovnom worker joine s aktuálnou IP a obnovení labelu je aj ingress peer 100.75.172.119.
Starú IP nepoužívať pre nové príkazy. Interné NODE1_URL/NODE2_URL/NODE3_URL v stacku zostávajú service DNS názvy, nie Tailscale IP.
Odlišné Docker verzie sú evidované ako reálne nasadené; samotný rozdiel verzií nebol preukázanou príčinou incidentu.

Adam potvrdil prístup k dashboardu z Windows po pripojení Windows klienta do spoločného tailnetu.
Ondrejov Windows prístup ešte nie je potvrdený; VM a Windows hostiteľ potrebujú samostatné Tailscale pripojenie.
Rozdielne účty sú možné v spoločnom tailnete pri povolenom prístupe.
Windows adamalen má aktuálne IP 100.118.189.63; nie je to Swarm uzol ani peer URL aplikácie.


Nový bootstrap nižšie slúži iba pre čisté nasadenie. Bežiaci cluster znovu neinicializovať.

## Cieľová topológia

```text
Notebook A
├── branchdesk-node1 VM  → Swarm manager
└── branchdesk-node2 VM  → Swarm worker

Notebook B
└── branchdesk-node3 VM  → Swarm worker (Hyper-V alebo VirtualBox)
```

Každá VM:
- Ubuntu Server,
- Docker Engine,
- vlastná Tailscale IP,
- vlastný Docker host,
- po deployi dostane svoj BranchDesk API + PostgreSQL pár podľa placement labelu.

Hyper-V konzola sa používa iba na boot a základnú správu. Bežná administrácia
VM prebieha cez SSH z Windows PowerShellu.

## 1–2. Príprava VM a klonovanie

Aktuálny stav a kompletné príkazy sú v [05 – Príprava VM](05-vm-provisioning.md).
Všetky tri VM sú pripravené; NODE1/NODE2 na Adamovom PC, NODE3 na Ondrejovom PC.
Tento postup možno začať s dvoma uzlami a NODE3 pridať neskôr.
Export nie je generalizovaný image: klon potrebuje vlastnú machine-id,
SSH kľúče, hostname a MAC. Tailscale inštalovať/prihlásiť až po klonovaní.

## 3. Sieť medzi VM: Tailscale priamo v Ubuntu

Tailscale nainštaluj na NODE1/NODE2/NODE3:

```bash
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up --hostname=$(hostname)
tailscale ip -4
tailscale status
```

Prihlás pripravené VM do rovnakého tailnetu; začať možno s NODE1/NODE2.

Zapíš tri Tailscale IPv4 adresy:

```text
NODE1_TAILSCALE_IP=100.109.121.125
NODE2_TAILSCALE_IP=100.84.65.31
NODE3_TAILSCALE_IP=100.75.172.119
```

Hamachi bol 2026-11-15 na NODE1 odstránený ešte pred exportom; NODE2 ho neobsahuje.

## 4. Sieťový checkpoint

Z každého node over ostatné dva:

```bash
tailscale ping <PEER_TAILSCALE_IP>
ping -c 4 <PEER_TAILSCALE_IP>
```

Swarm potrebuje medzi hostmi:
- TCP 2377,
- TCP + UDP 7946,
- UDP 4789.

Docker používa 2377 pre control plane, 7946 pre node discovery a 4789 pre
overlay/VXLAN data path.

## 5. Inicializácia Swarmu

Na NODE1:

```bash
sudo docker swarm init \
  --listen-addr 100.109.121.125:2377 \
  --advertise-addr 100.109.121.125 \
  --data-path-addr 100.109.121.125
```

Zobraz worker join command:

```bash
sudo docker swarm join-token worker
```

NODE2:

```bash
sudo docker swarm join \
  --token <WORKER_TOKEN> \
  --advertise-addr 100.84.65.31 \
  --data-path-addr 100.84.65.31 \
  100.109.121.125:2377
```

NODE3:

```bash
sudo docker swarm join \
  --token <WORKER_TOKEN> \
  --advertise-addr 100.75.172.119 \
  --data-path-addr 100.75.172.119 \
  100.109.121.125:2377
```

Na NODE1:

```bash
sudo docker node ls
```

Očakávanie: tri nodes v stave Ready.

## 6. Placement labels

```bash
sudo docker node update --label-add branchdesk-node=node1 branchdesk-node1
sudo docker node update --label-add branchdesk-node=node2 branchdesk-node2
sudo docker node update --label-add branchdesk-node=node3 branchdesk-node3
```

Over:

```bash
sudo docker node inspect branchdesk-node1 --pretty
sudo docker node inspect branchdesk-node2 --pretty
sudo docker node inspect branchdesk-node3 --pretty
```

## 7. Overlay network

Na manageri:

```bash
sudo docker network create --driver overlay --attachable branchdesk-overlay
sudo docker network ls
```

## 8. Aplikačný image

Finálny stack používa:

```text
ghcr.io/mackaminka/dsd-projekt-ao:latest
```

Ak je GHCR package private, manager musí byť prihlásený do GHCR a deploy sa
vykoná s `--with-registry-auth`.

## 9. Deploy BranchDesk stacku

Na NODE1 manageri v clone repozitára:

```bash
git switch main
git pull

sudo docker stack deploy \
  --with-registry-auth \
  -c docker/docker-stack.yml \
  branchdesk
```

Over:

```bash
sudo docker stack services branchdesk
sudo docker stack ps branchdesk
```

Očakávanie: 6 služieb po 1/1.

## 10. Ako sa pozerá interface

Dashboard nezaniká. Swarm služby publikujú porty:
- NODE1 API/dashboard -> 8001,
- NODE2 -> 8002,
- NODE3 -> 8003.

Swarm routing mesh umožňuje pripojiť sa na publikovaný port cez ktorýkoľvek
Swarm node.

Napríklad cez NODE1 Tailscale IP:

```text
http://100.109.121.125:8001/dashboard
http://100.109.121.125:8002/dashboard
http://100.109.121.125:8003/dashboard
```

To znamená, že všetky tri dashboardy môžeš mať otvorené normálne v Chrome na
Windows notebooku. Hyper-V konzolu na to nepotrebuješ.

## 11. Ako spravovať VM bez Hyper-V konzoly

Z Windows PowerShellu:

```powershell
ssh adam@<NODE_TAILSCALE_IP>
```

Alebo pri lokálnom prístupe cez Hyper-V NAT IP:

```powershell
Get-VMNetworkAdapter -VMName "branchdesk-node1" |
  Select-Object -ExpandProperty IPAddresses

ssh adam@<LOKALNA_VM_IP>
```

Hyper-V Manager ostáva len na:
- Start/Stop VM,
- CPU/RAM,
- checkpoint/export/import,
- prípadné núdzové console prihlásenie.

## 12. Distribuovaný acceptance test

Podrobné kroky, výsledky PASS/FAIL a obnova po výpadku sú v [07 – akceptačné testy](07-acceptance-tests.md). UI izolácia je aplikačná simulácia; pre reálne odpojenie VPN použite S3 a pre vypnutie hosta S4. Žiadne swarm leave/drain pri teste.


1. otvor tri dashboardy,
2. vytvor stanicu na NODE1,
3. over NODE2/NODE3,
4. izoluj NODE3 cez dashboard,
5. vytvor lokálnu zmenu na NODE3,
6. over pending outbox,
7. reconnect NODE3,
8. over convergence,
9. vypni NODE3 VM a over, že NODE1/NODE2 ostávajú funkčné,
10. zapni NODE3 a over návrat uzla.

## Poznámka k single-node Compose

`docker/docker-compose.node.yml` môže zostať ako pomocný diagnostický variant.
Finálny multi-host deployment podľa zadania používa
`docker/docker-stack.yml` + Docker Swarm.
