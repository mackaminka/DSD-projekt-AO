# 04 – Reálny multi-host deployment cez Docker Compose + Tailscale

Toto je aktuálny kanonický postup pre reálne nasadenie BranchDesk na troch hostoch bez potreby troch klasických VM a bez Docker Swarmu.

## Cieľová topológia

NODE1 = existujúca Ubuntu Hyper-V VM + Docker Engine + Tailscale
NODE2 = notebook A + Docker Desktop + Tailscale
NODE3 = notebook B + Docker Desktop + Tailscale

Každý host spúšťa iba svoj API + PostgreSQL pár cez `docker/docker-compose.node.yml`.
BranchDesk synchronizuje dáta na aplikačnej vrstve cez REST + durable outbox, preto Docker Swarm nie je potrebný pre samotnú replikáciu.

## Prečo Tailscale

Tailscale pridelí každému hostu stabilnú adresu `100.x.x.x`. Notebooky preto nemusia byť na rovnakej Wi-Fi. Fyzická sieť môže byť domáca Wi-Fi, školská Wi-Fi, mobilný hotspot alebo dve odlišné internetové siete.

## 1. Tailscale na NODE2 a NODE3 (Windows)

Na oboch Windows notebookoch:
1. nainštaluj Tailscale pre Windows,
2. prihlás oba notebooky do rovnakého tailnetu,
3. zisti IPv4:

```powershell
tailscale ip -4
tailscale status
```

Zapíš si `NODE2_TAILSCALE_IP` a `NODE3_TAILSCALE_IP`.

## 2. Tailscale na NODE1 Ubuntu VM

```bash
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up --hostname=branchdesk-node1
tailscale ip -4
tailscale status
```

Zapíš si `NODE1_TAILSCALE_IP`.

Hamachi už nie je potrebné. Po úspešnom Tailscale teste ho možno odstrániť:

```bash
sudo hamachi logout || true
sudo apt remove -y logmein-hamachi
```

## 3. Sieťový checkpoint

Na všetkých troch hostoch použi:

```text
tailscale ping <IP_DRUHEHO_HOSTA>
```

Over všetkých šesť smerov medzi NODE1, NODE2 a NODE3.

## 4. Rovnaký commit na všetkých hostoch

```bash
git switch main
git pull
git rev-parse HEAD
```

`git rev-parse HEAD` musí byť na všetkých troch rovnaký.

## 5. Konfigurácia jednotlivého node

Repo obsahuje:
- `docker/docker-compose.node.yml`
- `docker/node.env.example`

Na každom hoste vytvor lokálny `docker/node.env`.

Linux:
```bash
cp docker/node.env.example docker/node.env
nano docker/node.env
```

Windows:
```powershell
Copy-Item docker\node.env.example docker\node.env
notepad docker\node.env
```

Všetky tri hosty musia mať rovnaké peer URL, napr.:

```text
NODE1_URL=http://100.64.10.11:8000
NODE2_URL=http://100.64.10.12:8000
NODE3_URL=http://100.64.10.13:8000
```

Líši sa iba `NODE_ID=node1|node2|node3`. Všetky tri hosty môžu používať `NODE_PORT=8000`, pretože majú rozdielne Tailscale IP.

## 6. Zastaviť starú lokálnu 6-service simuláciu

Ak ešte beží:

```powershell
docker compose -f docker/docker-compose.yml down
```

Nepoužívaj `-v`, ak nechceš zmazať existujúce PostgreSQL volumes.

## 7. Spustiť jeden node na každom hoste

NODE1 Linux:
```bash
docker compose --env-file docker/node.env -f docker/docker-compose.node.yml -p branchdesk-node1 up --build -d
```

NODE2 Windows:
```powershell
docker compose --env-file docker/node.env -f docker/docker-compose.node.yml -p branchdesk-node2 up --build -d
```

NODE3 Windows:
```powershell
docker compose --env-file docker/node.env -f docker/docker-compose.node.yml -p branchdesk-node3 up --build -d
```

Každý host vytvorí iba dve služby: BranchDesk API a vlastný PostgreSQL.

## 8. Runtime kontrola

```bash
docker compose --env-file docker/node.env -f docker/docker-compose.node.yml ps
```

Health lokálne:
`http://127.0.0.1:8000/health`

Health cez Tailscale:
`http://<NODE_TAILSCALE_IP>:8000/health`

Windows peer test:
```powershell
curl.exe http://<NODE_TAILSCALE_IP>:8000/health
Test-NetConnection <NODE_TAILSCALE_IP> -Port 8000
```

Linux peer test:
```bash
curl http://<NODE_TAILSCALE_IP>:8000/health
```

Ak Windows blokuje inbound port 8000, skontroluj Windows Defender Firewall a Docker Desktop povolenia. PostgreSQL port 5432 sa navonok nepublikuje.

## 9. Distribuovaný acceptance test

1. vytvor stanicu na NODE1,
2. over repliku na NODE2 a NODE3,
3. izoluj NODE3 cez dashboard,
4. vytvor lokálnu zmenu na NODE3,
5. over pending outbox,
6. reconnect NODE3,
7. over convergence na všetkých troch.

Dashboardy:
- `http://<NODE1_TAILSCALE_IP>:8000/dashboard`
- `http://<NODE2_TAILSCALE_IP>:8000/dashboard`
- `http://<NODE3_TAILSCALE_IP>:8000/dashboard`

## Persistence test

```bash
docker compose --env-file docker/node.env -f docker/docker-compose.node.yml down
docker compose --env-file docker/node.env -f docker/docker-compose.node.yml up -d
```

Dáta musia zostať. Nepoužívaj `down -v`.

## Reálny výpadok hosta

NODE1 VM možno vypnúť. NODE2/NODE3 možno simulovať zastavením Docker Desktop alebo odpojením notebooku. Ostatné uzly pokračujú lokálne a po návrate peeru outbox vykoná retry.

## Docker Swarm

`docker/docker-stack.yml` ostáva ako voliteľný experimentálny deployment variant. Nie je kanonickou cestou pre aktuálny školský lab. Pri našom teste Docker Desktop nevedel použiť Windows Hamachi IP ako vlastnú Swarm advertise/data adresu.
