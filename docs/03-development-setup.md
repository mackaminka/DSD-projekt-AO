# 03 – Development setup

## Potrebné nástroje

Na oboch počítačoch:
1. Git,
2. GitHub účet,
3. Python,
4. IDE – PyCharm alebo VS Code,
5. Docker Desktop a WSL2 na Windows – potrebné od Docker etapy,
6. voliteľne DBeaver,
7. voliteľne Bruno alebo Postman.

FastAPI poskytuje automatické Swagger UI na `/docs`, takže samostatný API klient zatiaľ nie je nutný.

## Overenie inštalácie

```bash
git --version
python --version
```

Na Windows môže byť Python dostupný cez:

```bash
py --version
```

Docker budeme neskôr overovať:

```bash
docker --version
docker compose version
```

## Prvé stiahnutie projektu

```bash
git clone https://github.com/mackaminka/DSD-projekt-AO.git
cd DSD-projekt-AO
```

Potom si vždy prečítaj `PROJECT_STATE.md`.

## Príprava Python prostredia – Windows PowerShell

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Spustenie API

```powershell
$env:NODE_ID="node1"
python -m uvicorn app.main:app --reload
```

## Spustenie troch uzlov cez Docker Compose – Windows PowerShell

Spusti Docker Desktop a z koreňa repozitára vykonaj:

```powershell
docker compose -f docker/docker-compose.yml up --build -d
```

Adresy API:

- NODE1: `http://127.0.0.1:8001`
- NODE2: `http://127.0.0.1:8002`
- NODE3: `http://127.0.0.1:8003`

Compose spúšťa tri API kontajnery a tri PostgreSQL kontajnery:

```text
node1 -> node1-db
node2 -> node2-db
node3 -> node3-db
```

Skontroluj stav:

```powershell
docker compose -f docker/docker-compose.yml ps
```

DB služby majú byť `healthy`. Health endpoint API má obsahovať
`database_backend: postgresql`.

Zastavenie kontajnerov zachová dáta:

```powershell
docker compose -f docker/docker-compose.yml down
```

Nepoužívaj `down -v`, pokiaľ nechceš zmazať aj PostgreSQL volumes a ich dáta.

## Demo offline režimu bez Docker príkazov

1. Otvor napr. `http://127.0.0.1:8003/dashboard`.
2. Klikni **Izolovať uzol**.
3. NODE3 zostane lokálne funkčný, ale status sa zmení na `Izolovaný`.
4. Vytvor na NODE3 novú stanicu.
5. Skontroluj, že NODE1/NODE2 ju zatiaľ nevidia.
6. Na NODE3 sleduj rast `Čakajúce v Outboxe`.
7. Klikni **Pripojiť uzol**.
8. Worker okamžite skúsi pending operácie doručiť.
9. Over stanicu na NODE1 a NODE2.

Tvrdé failure testy:

```powershell
# API crash
docker compose -f docker/docker-compose.yml stop node3
docker compose -f docker/docker-compose.yml start node3

# DB crash
docker compose -f docker/docker-compose.yml stop node3-db
docker compose -f docker/docker-compose.yml start node3-db

# celý uzol
docker compose -f docker/docker-compose.yml stop node3 node3-db
docker compose -f docker/docker-compose.yml start node3-db node3
```

## Overenie Alembic revision

Po rebuilde:

```powershell
docker compose -f docker/docker-compose.yml exec node1 alembic current
docker compose -f docker/docker-compose.yml exec node2 alembic current
docker compose -f docker/docker-compose.yml exec node3 alembic current
```

Očakávaná revision:

```text
20261027_0001 (head)
```

## Multi-host deployment

Lokálny development setup končí pri Docker Compose na jednom PC.

Pre reálny setup na troch VM/notebookoch nepoužívaj kombináciu lokálneho
Compose + override. Kanonický multi-host súbor je:

```text
docker/docker-stack.yml
```

Podrobný postup vrátane Swarm init, join tokenov, node labels, overlay siete,
GHCR image a smoke testov je v:

```text
docs/04-multi-host-deployment.md
```

## Testy

```bash
python -m pytest -q
```

## Git workflow

Aktuálne pracujeme priamo cez spoločný `main`, aby bol workflow pre dvoch členov čo najjednoduchší.

Pred prácou:

```bash
git switch main
git pull
```

Po logickom kroku:

```bash
git status
git add .
git commit -m "feat: short description"
git push
```

Ak push zlyhá, pretože na GitHube pribudli nové commity:

```bash
git pull --rebase
```

Potom vyriešiť prípadné konflikty, spustiť testy a push zopakovať.

Ak začne paralelná práca spôsobovať problémy, môžeme neskôr prejsť na krátke feature branches.

## Povinná dokumentácia po práci

Po každom logickom kroku:
- aktualizovať `PROJECT_STATE.md`,
- pridať záznam do `docs/PROJECT_LOG.md`,
- nový pojem vysvetliť v `docs/02-know-how.md`,
- architektonické rozhodnutie zapísať do `docs/DECISIONS.md`.

## Secrets

Reálne heslá a lokálne `.env` súbory necommitujeme.

Repo obsahuje iba `.env.example` s ukážkovými hodnotami.
