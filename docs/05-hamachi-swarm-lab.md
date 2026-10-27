# 05 – Hamachi + Linux VM Swarm lab

Tento dokument je praktický runbook pre prvé reálne multi-host nasadenie
BranchDesk cez Hamachi.

## Prečo nepoužiť priamo Windows Docker Desktop + Hamachi

Na Windows Docker Desktop beží Linux Docker Engine vo vnútornej VM.
Hamachi adaptér je na Windows hoste a nemusí byť priamo dostupný ako sieťové
rozhranie Docker Engine.

Pre Docker Swarm potrebujeme explicitne určiť adresu, ktorú ostatné Docker
hosty reálne dosiahnu cez:
- control plane,
- node discovery,
- overlay/VXLAN data plane.

Preto je pre školský lab predvídateľnejšie použiť samostatné Linux VM a
Hamachi spustiť priamo v každej VM.

## Odporúčaný layout

Máme dva fyzické notebooky a potrebujeme tri Docker hosty.

Praktický variant:

```text
Notebook A
├── Linux VM A = NODE1 / Swarm manager
└── Linux VM C = NODE3 / Swarm worker

Notebook B
└── Linux VM B = NODE2 / Swarm worker
```

Ak pribudne tretí fyzický notebook, NODE3 VM sa môže presunúť tam.

Podmienkou sú tri samostatné Docker Engines. Nie je nutné mať tri fyzické PC.

## Fáza A – overiť Hamachi medzi Windows notebookmi

Na oboch Windows hostoch zisti Hamachi IPv4 adresu:

```powershell
Get-NetIPAddress -AddressFamily IPv4 |
  Where-Object { $_.InterfaceAlias -match "Hamachi" } |
  Select-Object InterfaceAlias, IPAddress
```

Alternatívne:

```powershell
ipconfig
```

Z notebooku A otestuj Hamachi IP notebooku B:

```powershell
ping <HAMACHI-IP-NOTEBOOK-B>
```

A opačne z B na A.

Ak ping nefunguje, Swarm zatiaľ nerieš. Najprv oprav Hamachi/firewall
konektivitu.

## Fáza B – vytvoriť Linux VM

Odporúčanie:
- Ubuntu Server 24.04 LTS alebo podobná stabilná Linux distribúcia,
- minimálne 2 CPU,
- 2–4 GB RAM,
- približne 20 GB disk,
- internet connectivity.

Každá VM musí mať unikátny hostname:

```bash
sudo hostnamectl set-hostname branchdesk-node1
sudo hostnamectl set-hostname branchdesk-node2
sudo hostnamectl set-hostname branchdesk-node3
```

Príslušný príkaz spusti iba na správnej VM.

## Fáza C – Hamachi priamo v každej Linux VM

Hamachi má Linux CLI klienta. Po jeho inštalácii sa každá VM musí pripojiť do
rovnakej Hamachi siete ako ostatné VM.

Po pripojení zisti VPN interface/IP:

```bash
ip addr
hamachi list
```

Zapíš si tri Hamachi IP:

```text
NODE1_HAMACHI_IP=
NODE2_HAMACHI_IP=
NODE3_HAMACHI_IP=
```

Tieto konkrétne IP necommituj do repozitára.

## Fáza D – overiť VM-to-VM konektivitu

Z NODE1:

```bash
ping -c 4 <NODE2_HAMACHI_IP>
ping -c 4 <NODE3_HAMACHI_IP>
```

Z NODE2:

```bash
ping -c 4 <NODE1_HAMACHI_IP>
ping -c 4 <NODE3_HAMACHI_IP>
```

Z NODE3:

```bash
ping -c 4 <NODE1_HAMACHI_IP>
ping -c 4 <NODE2_HAMACHI_IP>
```

Až keď funguje všetkých 6 smerov, pokračuj.

## Fáza E – nainštalovať Docker Engine

Na každej VM over:

```bash
docker --version
docker info
```

Používateľ, ktorý spúšťa lab, musí mať oprávnenie používať Docker.

## Fáza F – overiť Swarm porty cez Hamachi

Docker Swarm potrebuje medzi hostmi:

```text
2377/tcp
7946/tcp
7946/udp
4789/udp
```

Na Linux firewalle musia byť tieto porty povolené pre Hamachi/VPN sieť.

Pozor: úspešný `ping` nepotvrdzuje UDP 4789. Ping dokazuje iba základnú IP
konektivitu.

## Fáza G – inicializovať managera

Na NODE1 použi jeho Hamachi IP pre control aj data path:

```bash
docker swarm init \
  --advertise-addr <NODE1_HAMACHI_IP> \
  --data-path-addr <NODE1_HAMACHI_IP>
```

Docker vypíše worker join token.

Ak treba token zobraziť znova:

```bash
docker swarm join-token worker
```

## Fáza H – pripojiť workerov

Na NODE2:

```bash
docker swarm join \
  --token <WORKER_TOKEN> \
  --advertise-addr <NODE2_HAMACHI_IP> \
  --data-path-addr <NODE2_HAMACHI_IP> \
  <NODE1_HAMACHI_IP>:2377
```

Na NODE3:

```bash
docker swarm join \
  --token <WORKER_TOKEN> \
  --advertise-addr <NODE3_HAMACHI_IP> \
  --data-path-addr <NODE3_HAMACHI_IP> \
  <NODE1_HAMACHI_IP>:2377
```

## Fáza I – skutočné názvy Docker nodes

Na NODE1 manageri:

```bash
docker node ls
```

Príklad:

```text
ID       HOSTNAME           STATUS  AVAILABILITY  MANAGER STATUS
...      branchdesk-node1   Ready   Active        Leader
...      branchdesk-node2   Ready   Active
...      branchdesk-node3   Ready   Active
```

Až TERAZ používaj tieto reálne názvy v label príkazoch.

Napríklad:

```bash
docker node update --label-add branchdesk-node=node1 branchdesk-node1
docker node update --label-add branchdesk-node=node2 branchdesk-node2
docker node update --label-add branchdesk-node=node3 branchdesk-node3
```

Texty ako `<NODE1-NAME>` v dokumentácii sú placeholdery. Znak `<` sa nemá
zadávať do PowerShellu ani shellu.

## Fáza J – overlay a deploy

Na manageri:

```bash
docker network create --driver overlay --attachable branchdesk-overlay
```

Potom pokračuj podľa:

```text
docs/04-multi-host-deployment.md
```

## Stop checkpoint

Pred prvým deployom musí platiť:

- [ ] tri samostatné Linux VM/Docker Engines,
- [ ] všetky tri VM sú v rovnakej Hamachi sieti,
- [ ] každá VM má vlastnú Hamachi IP,
- [ ] VM sa navzájom pingnú,
- [ ] Docker je funkčný na všetkých troch,
- [ ] NODE1 je Swarm manager,
- [ ] NODE2/NODE3 sú workers,
- [ ] `docker node ls` ukazuje tri `Ready` nodes,
- [ ] labels sú priradené,
- [ ] `branchdesk-overlay` existuje.

Až potom deployujeme BranchDesk stack.
