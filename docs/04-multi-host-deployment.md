# 04 – Multi-host deployment

Tento dokument opisuje prechod z lokálnej simulácie na jednom PC na tri
samostatné Docker hosty.

## Odporúčaný fyzický layout

Najjednoduchší stabilný školský setup:

```text
VM / host A                     VM / host B                    VM / host C
NODE1                           NODE2                          NODE3
Swarm manager                   Swarm worker                   Swarm worker

node1 API                       node2 API                      node3 API
node1-db PostgreSQL             node2-db PostgreSQL            node3-db PostgreSQL
node1-db-data                   node2-db-data                  node3-db-data
        \________________ branchdesk-overlay ________________/
```

Manager môže zároveň normálne hostovať NODE1. Nemusí byť vyhradený iba na
orchestráciu.

Odporúčanie pre prvé reálne overenie: tri Linux VM s Docker Engine. VM môžu
bežať na rôznych notebookoch alebo na jednom/dvoch výkonnejších hostiteľoch,
ale musia mať vzájomnú IP konektivitu.

## Sieťové požiadavky medzi Docker hostmi

Medzi všetkými Swarm hostmi povoľ:

- TCP 2377 – Swarm control plane,
- TCP + UDP 7946 – node discovery,
- UDP 4789 – overlay/VXLAN data plane.

Tieto porty majú byť dostupné iba v dôveryhodnej internej sieti/VPN, nie
otvorené do verejného internetu.

## Čo už repo pripravuje

- `docker/docker-stack.yml` – samostatný multi-host Swarm stack,
- `.github/workflows/publish-image.yml` – build/push image do GHCR,
- image: `ghcr.io/mackaminka/dsd-projekt-ao:latest`,
- overlay network: `branchdesk-overlay`,
- placement label: `branchdesk-node=node1|node2|node3`,
- každý API service a jeho PostgreSQL service sú pripnuté na rovnaký host,
- každý PostgreSQL používa lokálny persistentný volume.

Lokálny `docker/docker-compose.yml` naďalej používame iba pre vývoj na jednom
PC.

## Krok 1 – pripraviť tri hosty

Na každom hoste musí fungovať:

```bash
docker --version
docker info
```

Každý host musí mať stabilnú IP adresu alebo aspoň IP, ktorú ostatné hosty
vidia počas testovania.

Príklad:

```text
NODE1 / manager: 192.168.1.101
NODE2 / worker:  192.168.1.102
NODE3 / worker:  192.168.1.103
```

Konkrétne IP adresy sa do repozitára necommitujú.

## Krok 2 – inicializovať Swarm

Na hoste NODE1:

```bash
docker swarm init --advertise-addr <NODE1-IP>
```

Docker vypíše príkaz typu:

```bash
docker swarm join --token <TOKEN> <NODE1-IP>:2377
```

Tento join príkaz spusti na NODE2 a NODE3.

Ak ho neskôr potrebuješ znova:

```bash
docker swarm join-token worker
```

Overenie na manageri:

```bash
docker node ls
```

Očakávanie: tri uzly v stave `Ready`.

## Krok 3 – priradiť placement labels

Na manageri podľa mien z `docker node ls`:

```bash
docker node update --label-add branchdesk-node=node1 <NODE1-NAME>
docker node update --label-add branchdesk-node=node2 <NODE2-NAME>
docker node update --label-add branchdesk-node=node3 <NODE3-NAME>
```

Overenie:

```bash
docker node inspect <NODE1-NAME> --pretty
docker node inspect <NODE2-NAME> --pretty
docker node inspect <NODE3-NAME> --pretty
```

## Krok 4 – vytvoriť overlay network

Na manageri:

```bash
docker network create --driver overlay --attachable branchdesk-overlay
```

Overenie:

```bash
docker network ls
```

## Krok 5 – pripraviť application image

GitHub Actions workflow publikuje image:

```text
ghcr.io/mackaminka/dsd-projekt-ao:latest
```

Workflow sa spúšťa pri relevantnom pushi do `main` a dá sa spustiť aj ručne
cez GitHub Actions.

Ak je GHCR package verejný, Swarm workery ho vedia pullnúť bez loginu.

Ak je package private, prihlás sa na manageri do GHCR účtom/tokenom, ktorý má
`read:packages`:

```bash
docker login ghcr.io
```

Pri deployi potom použi `--with-registry-auth`, aby manager odovzdal registry
credentials workerom.

## Krok 6 – deploy stacku

Na manageri, v clone repozitára:

```bash
docker stack deploy   --with-registry-auth   -c docker/docker-stack.yml   branchdesk
```

Ak je image verejný, `--with-registry-auth` nie je nutný.

Overenie:

```bash
docker stack services branchdesk
docker stack ps branchdesk
```

Očakávanie:

```text
branchdesk_node1       1/1
branchdesk_node1-db    1/1
branchdesk_node2       1/1
branchdesk_node2-db    1/1
branchdesk_node3       1/1
branchdesk_node3-db    1/1
```

## Krok 7 – overiť placement

Na manageri:

```bash
docker stack ps branchdesk
```

Skontroluj, že:
- `node1` a `node1-db` bežia na hoste označenom `node1`,
- `node2` a `node2-db` na `node2`,
- `node3` a `node3-db` na `node3`.

## Krok 8 – overiť aplikáciu

Publikované porty sú:

```text
NODE1 service: 8001
NODE2 service: 8002
NODE3 service: 8003
```

Zo zariadenia, ktoré má prístup k Swarm hostom, over:

```bash
curl http://<SWARM-HOST-IP>:8001/health
curl http://<SWARM-HOST-IP>:8002/health
curl http://<SWARM-HOST-IP>:8003/health
```

Swarm routing mesh môže publikovaný port sprístupniť cez ktorýkoľvek Swarm host.
Pre vizuálne demo je preto možné používať IP managera a porty 8001/8002/8003.

Interná komunikácia aplikácie nepoužíva tieto hostiteľské IP. API služby sa
navzájom oslovujú cez overlay DNS:

```text
http://node1:8000
http://node2:8000
http://node3:8000
```

## Krok 9 – distribuovaný test

1. otvor NODE1, NODE2 a NODE3 dashboard,
2. vytvor stanicu na NODE1,
3. over jej repliku na NODE2 a NODE3,
4. na NODE3 aktivuj simulovanú izoláciu,
5. vytvor lokálnu zmenu na NODE3,
6. NODE1/NODE2 ju zatiaľ nesmú vidieť,
7. reconnect NODE3,
8. over convergence,
9. over `/sync/status`,
10. over Alembic revision na každom API service.

## Reálny výpadok hostiteľa

Simulované tlačidlo testuje network partition pri zachovaní lokálnej práce.

Multi-host Swarm navyše umožňuje fyzický test:
- vypnúť VM/host NODE3,
- NODE1 a NODE2 ostanú dostupné,
- NODE3 lokálna DB je na volume hosta NODE3,
- po návrate hosta môže NODE3 pokračovať s vlastnými dátami.

Dôležité: local Docker volume nie je distribuované storage. Swarm preto nemá
automaticky presunúť `node3-db` na iný host; placement constraint ju drží pri
dátach NODE3. Toto je zámer pre náš model autonómnych uzlov.

## Aktualizácia aplikácie

Po pushi novej verzie do `main` workflow publikuje nový `:latest` image.

Na manageri:

```bash
docker pull ghcr.io/mackaminka/dsd-projekt-ao:latest
docker stack deploy --with-registry-auth -c docker/docker-stack.yml branchdesk
```

Swarm následne aktualizuje služby podľa stack definície.

Pre finálnu prezentáciu je vhodnejšie neskôr deployovať konkrétny immutable
SHA tag namiesto `:latest`.

## Troubleshooting

### Service ostáva 0/1

```bash
docker service ps branchdesk_node1 --no-trunc
docker service logs branchdesk_node1
```

### Worker nevie pullnúť GHCR image

Over:
- package visibility,
- `docker login ghcr.io`,
- token `read:packages`,
- deploy s `--with-registry-auth`.

### Uzly sa nevidia

Over firewall a porty:
- 2377/tcp,
- 7946/tcp,
- 7946/udp,
- 4789/udp.

### Nesedí placement

```bash
docker node ls
docker node inspect <NODE> --pretty
```

a skontroluj `branchdesk-node` label.
