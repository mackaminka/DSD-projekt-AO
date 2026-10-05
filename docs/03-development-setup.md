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

## Spustenie API cez Docker Compose – Windows PowerShell

Spusti Docker Desktop a z koreňa repozitára vykonaj:

```powershell
docker compose -f docker/docker-compose.yml up --build -d
```

API počúva na `http://127.0.0.1:8000`; uzol možno skontrolovať na
`http://127.0.0.1:8000/health`. `NODE_ID` má predvolenú hodnotu `node1`;
možno ju zmeniť pred spustením:

```powershell
$env:NODE_ID="node2"
docker compose -f docker/docker-compose.yml up --build -d
```

Zastavenie kontajnera:

```powershell
docker compose -f docker/docker-compose.yml down
```

Compose konfigurácia zatiaľ obsahuje iba API, bez PostgreSQL a ďalších uzlov.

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
