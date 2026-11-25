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


## Overený postup izolácie NODE2 (25.11.2026)
Použiť LAN SSH alebo konzolu; pred odpojením overiť miestny dashboard na aktuálnej LAN IP (naposledy http://172.20.232.203:8002/dashboard). Iba tailscale down nestačí na úplnú izoláciu pri Hyper-V NAT. Na NODE2:
```bash
sudo tailscale down
sudo ip route add blackhole 100.109.121.125/32
sudo ip route add blackhole 100.99.126.103/32
```
Overiť z NODE2 aj z jeho API kontajnera, že HTTP na oba peery zlyhá, z NODE1 že NODE2 Tailscale health zlyhá. Vytvoriť rozdielne stanice a pozrieť /sync/status. Reálne testovanie izolácie prebehlo na NODE2, nie NODE3. Tento postup izoluje replikačné endpointy, nie všetku LAN komunikáciu.
Obnova na NODE2:
```bash
sudo ip route del blackhole 100.109.121.125/32
sudo ip route del blackhole 100.99.126.103/32
sudo tailscale up
```
Na NODE1:
```bash
cd ~/DSD-projekt-AO
python3 scripts/check-cluster.py --manifest --wait 240
sudo docker stack services branchdesk
```
Nevynucovať restart Dockeru pri teste automatickej obnovy. Pri opakovanom add s existujúcou route alebo del pri chýbajúcej route skontrolovať ip route; IP musia zodpovedať peer konfigurácii.

## 2026-11-25 – overený runtime 0.6.1
- Nasadený image SHA aee5c3b4eb371b8b84a9913296cfb6140b3cfb1d na troch VM. Po štarte NODE3 všetkých 6 služieb 1/1; NODE2 PublishMode=host. Pred a po upgrade 6 staníc, pending=0, rovnaký manifest be377d6e3d61e73058e97c6b47a5c154b1432fc324b1dfcf3fb8e03cd82c990b.
- 0.6.0: po reconnecte NODE2 timeout z NODE1 cez VIP, tasks DNS aj priamu IP tasku. Tailscale ping 1 ms; HTTP cez Tailscale 20 ms, NODE3 overlay 50 ms. Výmena tasku NODE1 nepomohla; restart Dockeru NODE2 obnovil overlay. 0.6.1: priamy peer REST a host porty, overlay zostáva pre DB.
- Samotné tailscale down na NODE2 spôsobilo asymetrickú izoláciu: NODE1/NODE3 nemohli dosiahnuť NODE2, ale NODE2 mohol dosiahnuť NODE1/NODE3 aj z kontajnera. Tailscale stopped, trasy na peer IP cez eth0 a gateway 172.20.224.1, HTTP 200 na oboch peer endpointoch, správne NODE*_URL. Pravdepodobná alternatívna cesta cez Windows Hyper-V NAT a hostiteľský Tailscale; Windows forwarding nebol priamo overený.
- Úplnú izoláciu replikačnej komunikácie NODE2 sme dosiahli kombináciou tailscale down a blackhole routes pre NODE1/NODE3. Lokálne API/DB ostali dostupné. NODE1 pending=2 (OFFLINE-TEST-A, Vypadok node-2 C), NODE2 pending=2 (vypadok 2 D pre NODE1 a NODE3), NODE3 pending=0. OFFLINE-TEST-A mal 90 pokusov; outbox zachoval operáciu.
- Po odstránení blackhole routes a tailscale up, bez ďalšieho restartu Dockeru, sa automaticky doručili operácie oboma smermi: NODE1 najprv 11, potom 12 staníc, NODE2 dočasne 2 pending, následne 12 staníc na každom uzle, pending=0, Cluster snapshot verified. Spoločný SHA-256: 645491c8153bcec03c625f202f0f50ddcac988af13cb1041e2ee473fd405e9bf.
- NODE2 LAN 172.20.232.203 (dynamická, overiť po štarte); NODE1 172.20.239.16 je staršia známa adresa; NODE3 LAN treba zistiť. Tailscale IP nemeníme.
- Na konci dňa používateľ VM vypol. Ide o posledný overený stav, nie živý monitoring. Pri ďalšom štarte overiť služby, health a manifest. Testy perzistencie/rebootu, kompletný S1/S2/S6/S7 protokol, central logging, secrets a runner nie sú jednotlivo doložené. Používateľ uviedol, že ostatné vykonané testy fungovali, bez presného protokolu.
- Nedostatok deploy skriptu: pri prvom úspešnom HTTP/manifeste ešte NODE3 0/1, napriek Release verified. Neskôr potvrdené 1/1. Sprísniť finálnu kontrolu všetkých 6 služieb v ďalšej etape; dnes iba dokumentácia.
