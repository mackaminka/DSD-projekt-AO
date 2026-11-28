# 07 – Manuálne akceptačné testy BranchDesk
Aktualizované: 2026-11-25. S0 a S3 (na NODE2 s blackhole) potvrdené; ostatné scenáre vyžadujú samostatné dôkazy.
Zdroj správania: app/main.py, app/services/sync.py, app/simulation.py a docker/docker-stack.yml.
Pôvodné úplné znenie školského zadania nebolo pri tejto aktualizácii dostupné; tento plán vychádza z projektovej dokumentácie a implementácie. Schválenie iba aplikačnej simulácie vyučujúcim nie je potvrdené.

## Adresy a príprava
| Uzol | Tailscale IPv4 | Rola | Dashboard priamo na hoste |
|---|---|---|---|
| NODE1 | 100.109.121.125 | manager | http://100.109.121.125:8001/dashboard |
| NODE2 | 100.84.65.31 | worker | http://100.84.65.31:8002/dashboard |
| NODE3 | 100.99.126.103 | worker | http://100.99.126.103:8003/dashboard |

Stará adresa NODE3 100.124.189.102 sa už nesmie používať pre join/data path.
Na klientskom Windows musí byť Tailscale v spoločnom tailnete; Ubuntu VM a Windows sú samostatné zariadenia.
Rozdielne účty sú v poriadku pri členstve a povoleniach v spoločnom tailnete.

Príkazy označené NODE1/NODE3 vykonávajte v Ubuntu na príslušnej VM.
PowerShell príkazy vykonávajte vo Windows mimo SSH.
Pred každým scenárom ukončite predchádzajúcu izoláciu a počkajte na vyprázdnenie outboxov.
Používajte jedinečný prefix, napr. DSD-20261119-A; pri opakovaní ho zmeňte.
Pri vytvorení stanice vyplňte kód podľa scenára, konektor CCS, výkon 50 kW a stav free.
Zoznam staníc po zmene na inom uzle obnovte cez F5: Od 0.6 UI periodicky obnovuje aj stanice a manifesty; v staršej verzii treba F5.
Pri každom kroku overte badge node1/node2/node3, aby ste neupravovali nesprávny uzol.
Na doručenie čakajte približne 15–30 sekúnd; je to testovací limit, nie garantované SLA.
Ak zmena nepríde, zapíšte chybu a skontrolujte /sync/status a logy. Manuálny flush môže pomôcť diagnostike, ale nepreukazuje automatické doručenie.

## Čo znamená izolácia
| Zásah | Skutočný efekt | Lokálna práca | Členstvo v Swarme |
|---|---|---|---|
| Izolovať uzol v UI | Pozastaví outbound sync a odmieta inbound /sync/apply; health aj ostatné HTTP zostávajú dostupné | áno | zostáva, typicky Ready |
| tailscale down na NODE3 | Preruší VPN cestu používanú pre Swarm control aj overlay traffic | overiť cez miestnu LAN/konzolu | zostáva registrovaný, manager ho neskôr označí Down |
| Vypnutie NODE3 VM | Zastaví celý host, API aj DB | nie | záznam zostáva, neskôr Down |
| docker swarm leave / drain | Administratívne opustenie/odstavenie uzla a jeho úloh | môže zastaviť API aj DB | mení konfiguráciu |

Na test výpadku nepoužívajte swarm leave, node rm ani drain. Pri obnovení siete sa pôvodný worker má vrátiť bez nového joinu.
Tlačidlo je aplikačná simulácia, nie fyzické odpojenie. Pre silnejší dôkaz predveďte S2 aj S3.
Izolačný prepínač žije iba v pamäti API: reštart API ho vráti na connected.
Stav stanice offline znamená nedostupnú nabíjaciu stanicu; neizoluje server.

## S0 – Nasadenie a zdravie (už človekom potvrdené)
Na NODE1:
```bash
sudo docker node ls
sudo docker stack services branchdesk
curl --max-time 10 http://100.109.121.125:8001/health
curl --max-time 10 http://100.84.65.31:8002/health
curl --max-time 10 http://100.99.126.103:8003/health
```
Očakávanie: 3 Ready/Active, NODE1 Leader; 6 služieb 1/1; každé API správny node_id, status ok, database ok, backend postgresql a network_mode connected.
Zaznamenajte aj aktuálny čas, Docker verzie a screenshoty dashboardov.
Samotné 1/1 nedokazuje replikáciu.

## S1 – CREATE, UPDATE a DELETE cez všetky tri uzly
1. NODE1: pridajte DSD-20261119-A-N1.
2. Počkajte, obnovte NODE2/NODE3; všade musí existovať práve jedna stanica s týmto kódom a rovnakými atribútmi.
3. NODE2: zmeňte túto stanicu na charging. Počkajte a obnovte NODE1/NODE3; všade charging.
4. NODE3: odstráňte túto stanicu a potvrďte mazanie. Počkajte; po F5 musí chýbať na všetkých troch.
5. NODE2 vytvorí DSD-20261119-A-N2 a NODE3 vytvorí DSD-20261119-A-N3. Overte oba kódy na všetkých uzloch.
6. Skontrolujte /sync/status na všetkých uzloch: pending_count sa pri zdravej sieti vráti na 0.
PASS: prenesené vytvorenie, zmena aj mazanie a zápisy vznikajúce na každom uzle.
Porovnávajte station_code a atribúty; lokálne číselné id môžu byť medzi databázami odlišné.

## S2 – Tlačidlo: lokálna práca a obojsmerné dobehnutie
1. Pred testom všetky uzly connected, outboxy pending_count=0.
2. Na zelenom NODE3 kliknite Izolovať uzol. Overte banner a http://100.99.126.103:8003/simulation/status: network_isolated=true.
3. Na NODE3 vytvorte DSD-20261119-A-OFF3. Na NODE3 ho musíte vidieť, na NODE1/NODE2 ani po 15–30 s a F5 nesmie byť.
4. NODE3 /sync/status: pri jedinom CREATE a čistom outboxe očakávajte 2 pending operácie (pre dva ciele).
5. Na NODE1 vytvorte iný kód DSD-20261119-A-ON1. Musí sa dostať na NODE2, ale nie na izolovaný NODE3.
6. NODE1 /sync/status ukáže čakajúce doručenie na NODE3. NODE1/NODE2 musia umožňovať ďalšiu lokálnu prácu.
7. Na NODE3 kliknite Pripojiť uzol. Bez manuálneho flush počkajte 15–30 s a obnovte všetky tri zoznamy.
8. Oba nové kódy musia existovať na všetkých troch uzloch práve raz; outboxy sa majú vyprázdniť.
PASS: lokálna dostupnosť počas izolácie, zmeny oboma smermi a automatická synchronizácia po reconnecte.
Pri UI izolácii je správne, že Swarm ukazuje Ready a health je dostupný. Monitor má ukazovať isolated, nie predstierať fyzický pád.
Počas tohto testu neupravujte tú istú stanicu súčasne na dvoch uzloch; riešenie konfliktov je implementované; samostatný runtime test zostáva otvorený.

## S3 – Skutočné odpojenie VPN so zachovaním lokálnej práce
Predpoklad: S1 a S2 prešli. Nepoužívajte UI izoláciu; všetky uzly musia byť connected.
Test vypne VPN na NODE3, nie na jeho Windows hostiteľovi. Nevykonávať tailscale logout ani meniť účet/tailnet.
Tailscale down/up zachová konfiguráciu; pri vypnutí cez Tailscale SSH stratíte toto spojenie.

### Pripravte miestny prístup ešte pred odpojením
1. Otvorte konzolu NODE3 v hypervízore. V Ubuntu zistite miestnu LAN/NAT adresu:
```bash
ip -br -4 address
```
2. Vyberte adresu bežného rozhrania (napr. eth0/enp0s3), nie tailscale0/docker0/br-*. Overte SSH z Ondrejovho Windows. Ak NAT adresu hostiteľ nevie dosiahnuť, najprv nastavte port forwarding SSH v hypervízore alebo host-only sieť.
3. V Ondrejovom Windows PowerShelli otvorte tunel (nahraďte LAN_IP_NODE3 skutočnou miestnou IP):
```powershell
ssh -L 18003:127.0.0.1:8003 ibaondrej@LAN_IP_NODE3
```
Okno nechajte otvorené. Na http://localhost:18003/dashboard musí byť zelený NODE3.
Nepoužite v tomto tuneli Tailscale IP. Pred vypnutím VPN musí fungovať konzola aj lokálny prístup.

### Odpojenie, práca a návrat
4. V konzole NODE3:
```bash
sudo tailscale down
```
5. NODE1: curl na http://100.99.126.103:8003/health musí zlyhať; NODE1/NODE2 zostávajú funkčné.
6. Na miestnom http://localhost:18003/dashboard obnovte stránku a overte node3. Vytvorte DSD-20261119-A-REAL3 a overte lokálne uloženie/pending. Nesmie byť na NODE1/NODE2.
7. Na NODE1 vytvorte iný kód DSD-20261119-A-REAL1. NODE2 ho dostane, NODE3 zatiaľ nie. Overte pending na NODE1.
8. Po chvíli môže manager ukazovať NODE3 Down. Už spustené lokálne kontajnery majú zostať dostupné. Stav 1/1 na manageri nemusí hneď odrážať výpadok.
9. V konzole NODE3 obnovte pôvodné pripojenie:
```bash
sudo tailscale up
tailscale ip -4
```
Očakávaná IP zostáva 100.99.126.103; žiadny nový swarm join.
10. Počkajte na Ready/Active, health a synchronizáciu oboch kódov na všetkých uzloch; pending_count má klesnúť na 0.
PASS: reálne nedostupná VPN cesta, pokračujúca lokálna práca a automatické dobehnutie oboma smermi.
Ak lokálny dashboard po down nefunguje, netvrďte, že offline práca prešla. Obnovte VPN z konzoly a zapíšte konkrétnu chybu; môže zlyhať miestny ingress alebo lokálna API–DB cesta.
Toto odpája transport používaný clustrom; VM má stále miestnu LAN. Úplné odpojenie virtuálnej sieťovky by vyžadovalo ďalší nezávislý lokálny prístup.

## S4 – Úplný výpadok VM a trvácnosť čakajúceho outboxu
1. Po skončení S3 musí byť tailscale up a UI izolácia vypnutá.
2. NODE3 korektne vypnite:
```bash
sudo poweroff
```
3. NODE1/NODE2 musia naďalej obsluhovať CRUD. NODE3 API/DB a lokálna práca sú teraz nedostupné; nejde o offline-first test.
4. Na NODE1 vytvorte DSD-20261119-A-DOWN3. NODE2 ho má dostať, NODE1 má pending operáciu pre NODE3.
5. Zapíšte /sync/status NODE1. Na NODE1 reštartujte iba API službu:
```bash
sudo docker service update --force --update-order stop-first branchdesk_node1
```
6. Po nabehnutí NODE1 musí jeho stanica aj pending operácia stále existovať. NODE3 je stále vypnutý, takže pending sa nemôže úspešne doručiť.
7. Zapnite tú istú NODE3 VM cez hypervízor. Nespúšťajte nové init/join ani nový deploy.
8. Overte Ready, šesť služieb 1/1 a doručenie DSD-20261119-A-DOWN3 na NODE3; pending sa vyprázdni.
PASS: ostatné uzly fungujú pri výpadku workera; outbox prežil reštart odosielateľa a po návrate sa doručil.
Tento lab má iba jedného managera: vypnutie NODE1/Adamovho notebooku nie je test HA riadenia. API/DB NODE3 sa vďaka placement constraints nepresťahujú na iný host.

## S5 – Perzistencia NODE3 bez zamaskovania replikáciou
1. Všetky uzly zdravé. Na NODE3 zapnite UI izoláciu a vytvorte DSD-20261119-A-PERSIST3.
2. Overte: záznam iba na NODE3, dve pending operácie na NODE3. Takýto nový kód nemôžu ostatné uzly po reštarte doplniť späť.
3. Na NODE1 zastavte službu API NODE3:
```bash
sudo docker service scale branchdesk_node3=0
```
Počkajte, kým na NODE3 docker ps neukazuje bežiaci API kontajner. Potom na NODE1:
```bash
sudo docker service scale branchdesk_node3-db=0
```
Počkajte aj na zastavenie DB kontajnera. Volumes nemažte.
4. Na NODE1 obnovte iba DB:
```bash
sudo docker service scale branchdesk_node3-db=1
```
5. Na NODE3 počkajte na healthy DB; nájdite aktuálny kontajner a overte obsah priamo v PostgreSQL ešte pred spustením API:
```bash
db_cid=$(sudo docker ps -q --filter label=com.docker.swarm.service.name=branchdesk_node3-db)
sudo docker exec "$db_cid" psql -U branchdesk -d branchdesk -c "SELECT station_code, status FROM charging_stations WHERE station_code = 'DSD-20261119-A-PERSIST3';"
sudo docker exec "$db_cid" psql -U branchdesk -d branchdesk -c "SELECT target_node, status FROM sync_outbox WHERE entity_code = 'DSD-20261119-A-PERSIST3';"
```
Očakávajte stanicu a dve pending operácie. Ak ste použili iný prefix, upravte aj SQL.
6. Na NODE1 obnovte API:
```bash
sudo docker service scale branchdesk_node3=1
```
7. API po reštarte začne connected (UI izolácia nie je persistentná). Počkajte na automatické doručenie stanice ostatným uzlom.
PASS: nový DB kontajner na rovnakom hoste má stanicu aj outbox z pôvodného volume, ešte pred spustením replikácie.
Pri prerušení testu obnovte obe služby na 1; DB najprv, API potom.

## S6 – Idempotentné prijatie rovnakej operácie (doplnkový API test)
1. Otvorte http://100.84.65.31:8002/docs, POST /sync/apply, Try it out.
2. Vložte payload; pri ďalšom opakovaní celého testu použite nový operation_id aj entity_code:
```json
{
  "operation_id": "7c95fb50-e38a-4c81-a322-8c719e19c601",
  "origin_node": "node1",
  "target_node": "node2",
  "entity_type": "station",
  "entity_code": "DSD-20261119-A-IDEM",
  "operation_type": "UPSERT",
  "payload": {"connector_type": "CCS", "status": "free", "max_power_kw": 50}
}
```
3. Execute dvakrát úplne rovnaký payload. Prvý výsledok má status applied, druhý already_applied.
4. Na NODE2 existuje iba jedna stanica s týmto kódom. applied_count sa zvýši iba pri prvom prijatí.
5. Ide o priame prijatie operácie na NODE2, nie normálny CRUD: nečakajte automatické preposlanie testovacej operácie na ostatné uzly.
6. Testovaciu stanicu potom zmažte cez normálny dashboard NODE2.
PASS: duplicitné doručenie nevykoná operáciu druhýkrát.

## S7 – Súbežné zmeny rovnakého objektu (prieskumný, nie garantovaný)
Po dokončení základných testov môžete počas izolácie zmeniť rovnakú stanicu na NODE1 aj NODE3 na rozdielne stavy.
Po návrate zaznamenajte konečné stavy všetkých uzlov.
Verzia 0.5.3 nemala deterministické riešenie konfliktov. Kandidát 0.6 porovnáva (version, writer, event_id); fyzický test konvergencie ešte treba vykonať.
Neuvádzajte tento scenár ako runtime PASS, kým neprejde na všetkých troch VM.

## Protokol výsledkov
| Test | Stav k 2026-11-19 | Doplniť dôkaz |
|---|---|---|
| S0 deploy/health | PASS – výstupy tímu v chate | node ls, 6×1/1, 3×health, správny ingress peer NODE3 |
| S1 CRUD/replikácia | NEOVERENÉ | rovnaké kódy/stavy, zmazanie, pending=0 |
| S2 UI izolácia | NEOVERENÉ | banner, oddelené dáta, pending, výsledok reconnectu |
| S3 reálna VPN partition | NEOVERENÉ | nedostupný peer, lokálny CRUD, návrat a dobehnutie |
| S4 VM výpadok/outbox retry | NEOVERENÉ | ostatné uzly dostupné, pending pred/po reštarte API |
| S5 DB perzistencia | NEOVERENÉ | SQL pred štartom API, nový kontajner, zachovaný outbox |
| S6 idempotencia | NEOVERENÉ | applied/already_applied, jediná stanica |
| S7 konflikty | OTVORENÁ LIMITÁCIA | pozorovanie a návrh riešenia |

Po každom teste zapíšte dátum, vykonávateľa, PASS/FAIL, čas dobehnutia a dôkaz do PROJECT_STATE/PROJECT_LOG.
AI skontrolovala postup proti kódu; nevykonala príkazy vo vašich VM ani tieto manuálne testy.
Nepoužívajte down -v, volume prune, swarm leave ani mazanie DB volume ako súčasť testov.

## Podklady
- Aplikačná simulácia: app/simulation.py, app/main.py (/simulation/isolation a /sync/apply), app/services/sync.py (flush_outbox).
- Tailscale down/up: https://tailscale.com/docs/reference/tailscale-cli
- Swarm pri výpadku uzla: https://docs.docker.com/engine/swarm/admin_guide/


## Doplnok pre verziovanú aplikáciu
Pred upgrade prejdite koordinovaný postup (všetky pending=0, rovnaké dáta, zálohy všetkých DB, žiadny zmiešaný starý/nový runtime). Po upgrade S6 payload musí obsahovať _meta (global_id vypočítaný UUIDv5 z "branchdesk:station:" + entity_code cez uuid.NAMESPACE_URL; origin_node, version=1, writer=origin_node, event_id=UUID). Pre S7 izolujte uzol, zmeňte rovnakú stanicu na dvoch uzloch, obnovte sieť, porovnajte /sync/manifests. Vyššia logická verzia vyhráva, pri rovnakej verzii vyšší writer. Test oneskoreného UPSERT po DELETE: /sync/apply s nižšou verziou musí vrátiť stale_ignored, záznam sa nesmie vrátiť. Pri kroku 9 obhajoby ukážte /sync/manifest vrátane records, global_id, version a checksum, potom dashboard panel troch hashov. Staré pending nesmú byť vymazané kvôli migrácii.


Doplnenie 0.6: pred S6 použite kód a payload generovaný z nového API modelu. Po S7 skontrolujte aj integrity_ok=true a zhodu SHA-256 na troch uzloch. Ak ste zapli secure override, pri priamom POST /sync/apply pošlite X-BranchDesk-Sync; token neukazujte na slajdoch ani v logoch. Bežný CRUD nemá vyžadovať tento peer token. Overte centrálny journal a workflow iba ak ich tím skutočne nainštaloval.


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
## S8 – Obnova po návrate staršieho stavu

Tento regresný scenár používa tri oddelené testovacie SQLite databázy. Spustite `python -m pytest -q tests/test_multinode.py` z koreňa repozitára. Test zachytí stav NODE2 pred zmazaním, zmaže stanicu cez NODE2 a počká na zhodu troch manifestov. Potom obnoví iba testovaciu DB NODE2 zo staršej kópie a reštartuje jeho API.

PASS: NODE2 zo začiatku ukazuje aktívnu stanicu a `pending=0`. Bez ručného flushu obnoví pôvodný tombstone z NODE1 a NODE3. Jeho hash sa zhoduje s hashom po pôvodnom zmazaní. Cielenú kontrolu podmienok obnovy spustíte cez `python -m pytest -q tests/test_recovery.py`.

Na nasadenom Swarme overte `python3 scripts/check-cluster.py --manifest --wait 240` a zopakujte izolované zmazanie podľa S2 na novej testovacej stanici. Pri izolovanom zmazaní očakávajte dve pending operácie na zdroji. Po reconnecte očakávajte tri zhodné manifesty a zachovaný DB volume NODE2. Starší snapshot v S8 obnovujte iba v oddelenom testovacom prostredí.
