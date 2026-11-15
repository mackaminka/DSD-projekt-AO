# 05 – Príprava VM, klonovanie a aktuálny lab

Aktualizované 2026-11-15. Overené človekom podľa výstupov z Ubuntu/PowerShellu;
nové postupy pre NODE3 a Swarm zatiaľ neboli vykonané.

## Aktuálny stav

| Hostiteľ | VM | Stav |
|---|---|---|
| Adamov Windows / Hyper-V | branchdesk-node1 | Ubuntu, SSH, Docker 29.1.3, Swarm inactive |
| Adamov Windows / Hyper-V | branchdesk-node2 | klon NODE1, SSH funkčné, nová guest identita, Swarm inactive |
| Kamarátov PC | branchdesk-node3 | pravdepodobne Oracle VirtualBox; presný OS, Docker a sieť ešte overiť |

NODE1: machine-id 905d93ee6010489ea7f3f2c4a7017741, MAC 00:15:5d:0a:0d:00.
NODE2: machine-id 3bc4565714ae4b3abdbf4a1768fb6a0a, MAC 00:15:5d:0a:0d:02.
SSH ED25519 odtlačky sú odlišné. Posledné lokálne IP boli
NODE1 172.18.120.140 a NODE2 172.18.116.145; nie sú stabilnou konfiguráciou.
Obe VM používajú Default Switch. Hamachi bolo pred exportom odstránené.
NODE1 mal iba ukončený hello-world kontajner a žiadne Docker volumes.

Nedokončená VM „New Virtual Machine“ bola odstránená z Hyper-V.
Zvyšný disk bol nahlásený ako
`C:\ProgramData\Microsoft\Windows\Virtual Hard Disks\New Virtual Machine.vhdx`;
jeho odstránenie nebolo potvrdené. Nezamieňať s diskami funkčných uzlov.

## SSH a zistenie IP

V Ubuntu cez konzolu VM:

```bash
whoami
ip -br -4 address
hostname -I
```

Použiť adresu eth0 (alebo skutočného LAN rozhrania), bez /prefixu.
127.0.0.1 je loopback zariadenia, na ktorom beží klient; docker0 nie je LAN IP VM.

Vo Windows PowerShelli alebo Windows Terminal:

```powershell
ssh adam@IP_ADRESA
```

SSH nepotrebuje administrátorský PowerShell. Pri prvom spojení overiť host key
odtlačok cez konzolu VM, napr.:

```bash
ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub
```

Heslo sa pri písaní nezobrazuje. Odpojenie: `exit`.
Windows Terminal: Ctrl+Shift+V; klasický konzolový host: menu Edit → Paste
alebo pravé tlačidlo podľa nastavení. Ctrl+V poslané do Ubuntu môže zobraziť ^V.
Na konkrétnom Lenovo klávese Shift+Insert spúšťalo Qira.

Administrátorský PowerShell môže skúsiť:

```powershell
Get-VMNetworkAdapter -VMName "branchdesk-node1" |
    Select-Object -ExpandProperty IPAddresses
```

V tomto labe vracal prázdny výsledok; IP bola zistená v Ubuntu.

## Export existujúcej VM ako základ klonovania

Tento export je záloha a predloha; nie je automaticky generalizovaný obraz.
Klon musí dostať vlastnú guest identitu. Neklonovať už pripojený Swarm node
ani prihlásený Tailscale bez osobitnej prípravy.

Na NODE1 sme vykonali:

```bash
sudo apt purge logmein-hamachi
dpkg -l | grep -i hamachi
ip -br address
docker ps -a
docker volume ls
docker info --format '{{.Swarm.LocalNodeState}}'
sudo poweroff
```

Hamachi aj ham0 zmizli; upozornenie, že /opt nie je prázdny, nebolo chybou.
Neodstraňovať celý /opt. Swarm bol inactive.

Vo Windows PowerShelli ako správca:

```powershell
Get-VM -Name "branchdesk-node1" | Select-Object Name, State
$exportRoot = Join-Path $env:USERPROFILE ("Documents\BranchDesk-backups\" + (Get-Date -Format "yyyyMMdd-HHmmss"))
New-Item -ItemType Directory -Path $exportRoot -Force | Out-Null
Export-VM -Name "branchdesk-node1" -Path $exportRoot
$exportRoot
```

Pred exportom musí byť VM Off. Skutočný export:

`C:\Users\andel\Documents\BranchDesk-backups\20261115-160010\branchdesk-node1`

## Hyper-V import NODE2

1. Import Virtual Machine → vybrať export.
2. **Copy the virtual machine (create a new unique ID)**.
3. Konfigurácia, checkpoints a Smart Paging môžu zostať v predvolenom Hyper-V umiestnení.
4. Pre disk vybrať samostatný priečinok:
   `C:\ProgramData\Microsoft\Windows\Virtual Hard Disks\branchdesk-node2`.
5. Predvolený spoločný priečinok zlyhal, pretože branchdesk-node1.vhdx už existoval.
   Pôvodný disk neprepisovať ani nepremenúvať. Rovnaký názov VHDX v inom priečinku neprekáža.
6. Novú VM premenovať cez Rename na branchdesk-node2. Pri dvoch rovnakých názvoch
   identifikovať klon podľa cesty disku v Settings → Hard Drive.
7. Pred prvým bootom klonu: Network Adapter → Not connected.
8. Pôvodný NODE1 ponechať vypnutý až po oddelenie identity klonu.

Hyper-V VM ID a názov v Manageri sú iné veci než Linux hostname/machine-id/SSH kľúče.

## Guest identita klonu (iba na klone)

Cez Hyper-V Connect v odpojenom NODE2 sme vykonali:

```bash
sudo hostnamectl set-hostname branchdesk-node2
sudo sed -i 's/\bbranchdesk-node1\b/branchdesk-node2/g' /etc/hosts
sudo rm -f /var/lib/dbus/machine-id
sudo truncate -s 0 /etc/machine-id
sudo systemd-machine-id-setup
sudo ln -s /etc/machine-id /var/lib/dbus/machine-id
sudo rm -f /etc/ssh/ssh_host_*
sudo ssh-keygen -A
sudo poweroff
```

Odstránenie dbus kópie pred generovaním zabraňuje znovupoužitiu starej identity.
Po vypnutí: Default Switch → zapnúť VM → zistiť novú IP → SSH.
Pri odpojenej sieti boli viditeľné iba lo a docker0; bolo to očakávané.

Overiť na oboch uzloch:

```bash
hostname
cat /etc/machine-id
ip -br -4 address
cat /sys/class/net/eth0/address
sudo ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub
docker info --format 'Name={{.Name}} | Swarm={{.Swarm.LocalNodeState}}'
```

Hostname, machine-id, MAC, IP a SSH odtlačky musia byť unikátne.
Zmeny boli potvrdené človekom; oba Swarmy inactive.
Ak cloud-init spravuje hostname alebo sieť, overiť, že po reboote nastavenia ostali.
Tento konkrétny klon ich zachoval.

## NODE3 od nuly (Hyper-V alebo Oracle VirtualBox)

Nie je potrebný rovnaký hypervízor ani identický VM disk.
Odporúčaný základ pre školský lab: 2 vCPU, 2–4 GB RAM a disk aspoň 25 GB
(podľa dostupných prostriedkov; nie je to garantované minimum).

1. Nainštalovať podporované Ubuntu Server x86-64, hostname branchdesk-node3.
2. Vytvoriť používateľa, zapnúť OpenSSH server; prihlasovacie údaje nezapisovať do Gitu.
3. Overiť internet/DNS. VirtualBox NAT postačí pre outbound Tailscale a VM–VM
   komunikáciu cez Tailscale. Priamy SSH prístup z Windows do NAT guest potrebuje
   napr. port forwarding; alternatívou je Tailscale aj na Windows.
4. Nainštalovať balíky cez jednu konzistentnú cestu.
   Pre podporovaný Ubuntu release s distro balíkom Docker:

```bash
sudo apt update
sudo apt install openssh-server docker.io git curl ca-certificates
sudo systemctl enable --now ssh docker
sudo docker run --rm hello-world
sudo docker info --format 'Name={{.Name}} | Swarm={{.Swarm.LocalNodeState}}'
```

Ak Docker už existuje, najprv zistiť jeho pôvod a verziu; nemiešať docker.io
s docker-ce/containerd.io. Pre inštaláciu z Docker repozitára použiť oficiálny
postup pre podporovaný Ubuntu release: https://docs.docker.com/engine/install/ubuntu/
Na Docker príkazy možno ponechať sudo. Pridanie používateľa do docker skupiny
udeľuje prakticky root oprávnenia a nie je nutné pre tento postup.
Compose plugin nie je podmienkou Swarm join.

5. Overiť hostname, IP, machine-id, SSH kľúče, Docker verziu a Swarm inactive.
   Pri čistej inštalácii guest identitu neregenerovať.
6. Docker Engine verzie ideálne zladiť s NODE1/NODE2; rovnaký hypervízor nie je potrebný.
7. Pripojiť Tailscale priamo v Ubuntu podľa runbooku 04 a overiť všetkých peerov.
8. Neskôr pripojiť ako worker. Aplikačný image sa stiahne z GHCR pri deployi;
   na worker netreba kopírovať Python venv ani manuálne inštalovať requirements.

## Swarm postupne s dvoma uzlami

Môžeme začať s NODE1 manager + NODE2 worker. NODE3 pridáme neskôr;
nie je potrebné preinštalovať existujúce VM. Základom je stabilná, vzájomne
dostupná sieť. V tomto projekte je dohodnutý Tailscale priamo vo VM.

Default Switch IP nie sú finálne multi-host advertise adresy.
Najprv nastaviť Tailscale na oboch VM, overiť IP a obojsmernú komunikáciu.
Na všetkých uzloch musia sieťové pravidlá dovoliť 7946 TCP/UDP, 4789 UDP;
manager musí prijímať aj 2377 TCP. Tieto porty nevystavovať verejnému internetu.
Ping nepotvrdzuje funkčnosť VXLAN; tú overí cross-node služba/overlay.

NODE1:

```bash
docker swarm init --advertise-addr NODE1_TAILSCALE_IP --data-path-addr NODE1_TAILSCALE_IP
docker swarm join-token worker
```

NODE2 (token nezapisovať do repozitára):

```bash
docker swarm join --token WORKER_TOKEN --advertise-addr NODE2_TAILSCALE_IP --data-path-addr NODE2_TAILSCALE_IP NODE1_TAILSCALE_IP:2377
```

NODE1:

```bash
docker node ls
docker node update --label-add branchdesk-node=node1 branchdesk-node1
docker node update --label-add branchdesk-node=node2 branchdesk-node2
docker network create --driver overlay --attachable branchdesk-overlay
```

Očakávať 2 Ready uzly. Ak už sieť existuje, nevytvárať ju opakovane.
Pred plným stackom overiť cross-node overlay a registry/image prístup.

Existujúci docker/docker-stack.yml vyžaduje placement label node3.
Pri deployi iba s dvoma hostmi služby node3 a node3-db zostanú Pending (0/1);
nie je to plne funkčný trojuzlový deployment. Finálny acceptance test a
očakávanie šiestich služieb 1/1 platia až po pridaní NODE3. Na tento stav nečakať
automaticky bez diagnózy placement constraints.

Keď je NODE3 pripravený, získať aktuálny worker join príkaz na manageri,
pridať vlastné advertise/data-path IP NODE3 a vykonať join. Na NODE1:

```bash
docker node update --label-add branchdesk-node=node3 branchdesk-node3
docker node ls
```

Potom pokračovať runbookom 04: registry, stack deploy a replikácia/izolácia/persistence.
Jeden manager nemá HA riadenia; po jeho výpadku nemožno meniť/schedulovať služby.
Dva managers nie sú riešením tolerancie jedného výpadku (quorum 2/2).
Dve VM na jednom fyzickom PC tiež zdieľajú fyzický bod zlyhania.

## Referencie

- https://docs.docker.com/engine/swarm/swarm-tutorial/
- https://docs.docker.com/engine/swarm/join-nodes/
- https://docs.docker.com/engine/swarm/admin_guide/
