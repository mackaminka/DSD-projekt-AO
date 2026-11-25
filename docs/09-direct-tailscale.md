# BranchDesk 0.6.1 – priama komunikácia medzi uzlami

## Prečo
25.11.2026 po tailscale down/up na NODE2: z kontajnera NODE1 zlyhali node2:8000, tasks.node2:8000 aj IP tasku (timeout). NODE3 cez overlay fungoval (50 ms), priame NODE2 Tailscale HTTP fungovalo (20 ms). Peers a DNS boli správne. Výmena API tasku NODE1 nepomohla. Reštart Dockeru NODE2 obnovil komunikáciu, 6 staníc na každom uzle, pending=0 a rovnaký SHA-256. Presná chyba VXLAN/IPVS nebola potvrdená.

## Nová topológia
Swarm ostáva orchestrátor, overlay ostáva pre API -> vlastná DB. Peer REST používa Tailscale IP konkrétneho hostiteľa. API port je publikovaný v mode: host (nie ingress). Zákaz používať IP managera pre port 8002/8003. DB porty sa nepublikujú. Lokálne dashboardy používajú aktuálnu LAN IP danej VM a jej vlastný port. Nemeniť placement, názvy služieb, volume ani DB schému.

| Node | URL |
|---|---|
| node1 | http://100.109.121.125:8001 |
| node2 | http://100.84.65.31:8002 |
| node3 | http://100.99.126.103:8003 |

IP override: BRANCHDESK_NODE1_IP, BRANCHDESK_NODE2_IP, BRANCHDESK_NODE3_IP. Pri sudo ich explicitne preniesť cez sudo env. Ak IP nie je aktuálna, nastaviť všetky potrebné override pred deploy. Docker host port je dostupný aj cez LAN podľa firewallu; dôveryhodný lab, nepublikovať do verejného internetu. Voliteľný secure override z 0.6 ostáva podporovaný.

## Upgrade existujúceho Swarmu
1. Freeze zápisov, všetky uzly connected, pending=0 a rovnaké manifesty. Zálohovať každú lokálnu DB podľa docs/08-upgrade-0.6.md.
2. Na managerovi git switch main; git pull --ff-only. Overiť úspešný publish image pre SHA.
3. python3 scripts/check-cluster.py --manifest
4. sudo bash scripts/deploy-swarm.sh "$(git rev-parse HEAD)" --backups-verified (pridať --secure ak už používané). Skript zastaví API, nie DB; nemení volumes. Nepoužívať swarm init, leave ani stack rm.
5. python3 scripts/check-cluster.py --manifest --wait 240
6. Skontrolovať port mode cez sudo docker service inspect branchdesk_node2 --format '{{json .Endpoint.Spec.Ports}}'.

## Akceptácia reálneho reconnectu
Z každého API kontajnera overiť HTTP /health ostatných dvoch Tailscale endpointov a správne node_id. NODE2 lokálny dashboard otvoriť cez LAN ešte pred odpojením. Cez konzolu/LAN SSH vykonať sudo tailscale down, vytvoriť unikátne stanice na NODE1 aj NODE2, overiť pending. sudo tailscale up. Bez reštartu Dockeru počkať na automatické doručenie, overiť dashboardy všetkých uzlov, python3 scripts/check-cluster.py --manifest --wait 240. Rovnaký hash, pending=0, oba záznamy raz. Ak zlyhá lokálny API -> DB overlay alebo Swarm task, zaznamenať FAIL; zmena transportu to negarantuje. Neprezentovať runtime PASS pred testom.

Starší prepínač --ip je len kompatibilita pre ingress deployment. Nové príkazy nepoužívajú --ip. Lokálny Compose sa nemení.
