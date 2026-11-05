# 04 – Reálny multi-host deployment: 3 Ubuntu VM + Docker Swarm

Toto je kanonický postup pre finálny školský deployment BranchDesk.

## Cieľová topológia

```text
Notebook A
├── branchdesk-node1 VM  → Swarm manager
└── branchdesk-node3 VM  → Swarm worker

Notebook B
└── branchdesk-node2 VM  → Swarm worker
```

Každá VM:
- Ubuntu Server,
- Docker Engine,
- vlastná Tailscale IP,
- vlastný Docker host,
- po deployi dostane svoj BranchDesk API + PostgreSQL pár podľa placement labelu.

Hyper-V konzola sa používa iba na boot a základnú správu. Bežná administrácia
VM prebieha cez SSH z Windows PowerShellu.

## 1. Golden image z existujúcej NODE1

NODE1 už má Ubuntu, SSH a Docker Engine. Je vhodná ako základ pre NODE2/NODE3.

Pred exportom:
1. NODE1 vypni,
2. v Hyper-V Manager klikni pravým na VM -> Export,
3. export ulož do priečinka s dostatkom miesta.

Pri importe NODE2/NODE3:
1. Hyper-V Manager -> Import Virtual Machine,
2. vyber exportovaný priečinok,
3. zvoľ **Copy the virtual machine (create a new unique ID)**,
4. zvoľ nový cieľový priečinok pre VM/VHDX,
5. VM premenuj na branchdesk-node2 alebo branchdesk-node3.

Hyper-V copy import vytvorí nový VM ID. Linux guest identita sa ale musí
zmeniť po prvom boote klonu.

## 2. Prvý boot každého klonu

NODE2:

```bash
sudo hostnamectl set-hostname branchdesk-node2
sudo rm -f /etc/ssh/ssh_host_*
sudo ssh-keygen -A
sudo rm -f /etc/machine-id
sudo systemd-machine-id-setup
sudo reboot
```

NODE3:

```bash
sudo hostnamectl set-hostname branchdesk-node3
sudo rm -f /etc/ssh/ssh_host_*
sudo ssh-keygen -A
sudo rm -f /etc/machine-id
sudo systemd-machine-id-setup
sudo reboot
```

Po reboote over:

```bash
hostname
cat /etc/machine-id
docker info --format '{{.Name}} {{.Swarm.LocalNodeState}}'
```

Očakávanie:
- unikátny hostname,
- unikátny machine-id,
- Swarm = inactive.

## 3. Sieť medzi VM: Tailscale priamo v Ubuntu

Tailscale nainštaluj na NODE1/NODE2/NODE3:

```bash
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up --hostname=$(hostname)
tailscale ip -4
tailscale status
```

Prihlás všetky tri VM do rovnakého tailnetu.

Zapíš tri Tailscale IPv4 adresy:

```text
NODE1_TAILSCALE_IP=100.x.x.x
NODE2_TAILSCALE_IP=100.x.x.x
NODE3_TAILSCALE_IP=100.x.x.x
```

Ak je na NODE1 ešte Hamachi, po overení Tailscale ho už nepotrebujeme.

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
docker swarm init \
  --advertise-addr <NODE1_TAILSCALE_IP> \
  --data-path-addr <NODE1_TAILSCALE_IP>
```

Zobraz worker join command:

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

## 6. Placement labels

```bash
docker node update --label-add branchdesk-node=node1 branchdesk-node1
docker node update --label-add branchdesk-node=node2 branchdesk-node2
docker node update --label-add branchdesk-node=node3 branchdesk-node3
```

Over:

```bash
docker node inspect branchdesk-node1 --pretty
docker node inspect branchdesk-node2 --pretty
docker node inspect branchdesk-node3 --pretty
```

## 7. Overlay network

Na manageri:

```bash
docker network create --driver overlay --attachable branchdesk-overlay
docker network ls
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

docker stack deploy \
  --with-registry-auth \
  -c docker/docker-stack.yml \
  branchdesk
```

Over:

```bash
docker stack services branchdesk
docker stack ps branchdesk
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
http://<NODE1_TAILSCALE_IP>:8001/dashboard
http://<NODE1_TAILSCALE_IP>:8002/dashboard
http://<NODE1_TAILSCALE_IP>:8003/dashboard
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
