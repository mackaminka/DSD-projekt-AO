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


## 2026-11-25 – výsledky živého testu 0.6.1
Nasadený image sha-aee5c3b4eb371b8b84a9913296cfb6140b3cfb1d; všetkých šesť služieb následne 1/1, PublishMode=host potvrdený na NODE2. Pri deploy NODE3 nabehol neskôr: HTTP manifest prešiel ešte pri 0/1 v manager výpise, neskôr 1/1. Záverečný deploy gate treba sprísniť aj o stav služieb; príčina oneskorenia nie je potvrdená. Pred a po upgrade 6 staníc, pending=0, hash be377d6e3d61e73058e97c6b47a5c154b1432fc324b1dfcf3fb8e03cd82c990b.

Po tailscale down na NODE2 stále fungovalo odchádzajúce HTTP z VM aj kontajnera na NODE1 a NODE3; opačný smer zlyhal. Tailscale status stopped, ip route get ukázal eth0 cez 172.20.224.1, src 172.20.232.203. Pravdepodobná cesta cez Hyper-V NAT a Windows Tailscale, neoverená na Windows. Samotné VPN down teda nestačí na úplnú izoláciu replikačnej komunikácie. Doplnené dočasné blackhole /32 trasy k obom peerom; lokálna API/DB zostala funkčná.

Na NODE2 cez LAN SSH/konzolu (LAN 172.20.232.203 platná v čase testu):
```bash
sudo tailscale down
sudo ip route add blackhole 100.109.121.125/32
sudo ip route add blackhole 100.99.126.103/32
```
Overiť nedostupnosť peer HTTP aj zvnútra API kontajnera; lokálny dashboard http://172.20.232.203:8002/dashboard. Zápisy na NODE1 a NODE2, outbox:
- NODE1 pending=2 pre NODE2 (OFFLINE-TEST-A, 90 pokusov; Vypadok node-2 C, 11 pokusov).
- NODE2 pending=2 pre NODE1 a NODE3 (vypadok 2 D, 9 pokusov).
- NODE3 pending=0.
Obnova na NODE2:
```bash
sudo ip route del blackhole 100.109.121.125/32
sudo ip route del blackhole 100.99.126.103/32
sudo tailscale up
```
Na NODE1: `python3 scripts/check-cluster.py --manifest --wait 240`. Najprv NODE1 11 staníc, NODE2 pending=2; potom 12 staníc na každom, pending=0, Cluster snapshot verified. Spoločný SHA-256: 645491c8153bcec03c625f202f0f50ddcac988af13cb1041e2ee473fd405e9bf. Bez manuálneho reštartu Dockeru po obnove. PASS pre reálnu izoláciu replikačného transportu a automatické dobehnutie; nie úplné odpojenie všetkých sieťových rozhraní. Dôkaz: výpisy tímu v chate. VM po testovaní vypnuté. Na ďalší deň overiť boot, 6 služieb, manifest, lokálne IP (DHCP). Zostáva explicitný test perzistencie/outbox po výmene DB, VM výpadku, central logging, idempotencie a konfliktov podľa scenárov; voliteľne secrets a CD runner. Aktuálne node1 LAN z minulosti 172.20.239.16 (neoverená), node3 LAN neznáma.
