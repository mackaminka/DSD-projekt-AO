# 03 – Development setup

## Potrebné nástroje

Na oboch počítačoch odporúčame:
1. Git,
2. GitHub účet,
3. Docker Desktop,
4. WSL2 pri Windows,
5. Python,
6. IDE – PyCharm alebo VS Code,
7. voliteľne DBeaver,
8. voliteľne Bruno alebo Postman.

FastAPI neskôr poskytne aj automatické Swagger UI pre testovanie API.

## Overenie inštalácie

```bash
git --version
python --version
docker --version
docker compose version
```

Na Windows môže byť Python dostupný aj cez:

```bash
py --version
```

## Prvé stiahnutie projektu

```bash
git clone https://github.com/mackaminka/DSD-projekt-AO.git
cd DSD-projekt-AO
```

## Git workflow pre novú úlohu

```bash
git switch main
git pull
git switch -c feature/nazov-ulohy
```

Po úprave:

```bash
git status
git add .
git commit -m "feat: short description"
git push -u origin feature/nazov-ulohy
```

Následne vytvoríme Pull Request do `main`.

## Tímové pravidlá

- nepracovať dlhodobo priamo v `main`,
- pred novou branchou aktualizovať `main`,
- jedna branch = jedna logická zmena,
- používať zmysluplné commit messages,
- pred merge nech druhý člen tímu aspoň stručne skontroluje PR,
- dokumentáciu aktualizovať spolu s funkcionalitou.

## Secrets

Reálne heslá a lokálne `.env` súbory necommitujeme.

Do repozitára patrí iba `.env.example` s názvami premenných a bezpečnými ukážkovými hodnotami.
