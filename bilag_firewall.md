## Bilag

**Dokumentation for outbound firewallregel**

### Introduktion til firewallblokering

For at sikre, at databehandlingen forblev afskærmet, blev der etableret en Windows Firewall-regel, der blokererede udgående netværkstrafik fra Ollama-programmet. Bilaget dokumenterer denne regel, dens konfiguration og verifikation af dens aktive status under analysen.

Formålet med reglen er at fungere som en teknisk barriere, der forhindrer, at Ollama-processen kan etablere udgående netværksforbindelser, selvom dets netværks-stack på anden vis skulle tillades. Denne rule-baserede afgrænsning komplimenterer den lokale binding til `127.0.0.1:11434` og udgør et redundant sikkerhedslag.

### Regelens navn og dybdedetaljer

Reglen hedder **"Block Ollama Outbound"** og er konfigureret som følger:

| Egenskab | Værdi |
|---|---|
| Displaynavn | Block Ollama Outbound |
| Direction | Outbound |
| Action | Block |
| Program | C:\Users\tobya\AppData\Local\Programs\Ollama\ollama.exe |
| Profil | Any (applies to all network profiles) |
| Status | Enabled |

Retning "Outbound" betyder, at reglen vedrører udgående netværksforbindelser — altså trafikken fra Ollama-processen *ud til* eksterne systemer. En Outbound-blokering tillader således lokale netværksoperationer (som at lytte på port 11434), men blokerer forsøg på at sende data til eksterne IP-adresser eller DNS-forespørgelser, der kunne medføre dataleakage.

### Aktiveringstidspunkt

Firewall-reglen blev etableret forud for den primære PEEM-evalueringskørsel. Som udgangspunkt var reglen aktiv under hele analyseperioden. Den blev oprettet gennem PowerShell-scriptet `scripts/block_ollama_outbound.ps1`, som checkes ind i projektets version control. Ved kørsel af scriptet søges der først efter en eksisterende regel med samme navn; hvis den ikke findes, oprettes den.

Reglen kan aktiveres og deaktiveres efter behov gennem samme script eller gennem Windows Defender Firewall med avanceret sikkerhed (en Windows GUI-applet).

### Verifikation af regelens aktive status

For at dokumentere, at reglen var aktiv under analysen, blev scriptet `scripts/verify_local_ollama_privacy.ps1` eksekveret som delen af processen. Dette script returnerer en JSON-struktur med flere kontrol­punkter.

**Eksempel på verifikationsoutput fra 7. april 2026 13:52:29:**

```json
{
  "timestamp": "2026-04-07T13:52:29",
  "ollama_exe_exists": true,
  "localhost_only": true,
  "has_outbound_block_rule": true,
  "firewall_rules": [
    {
      "DisplayName": "Block Ollama Outbound",
      "Enabled": 1,
      "Direction": 2,
      "Action": 4
    }
  ]
}
```

Betydningen af værdierne:
- `timestamp`: Verifikationstidspunktet
- `ollama_exe_exists`: Bekræfter at ollama.exe blev fundet på den forventede sti
- `localhost_only`: Bekræfter at Ollama kun lytter på 127.0.0.1, ikke på 0.0.0.0 eller ::
- `has_outbound_block_rule`: Bekræfter at en aktiv Outbound Block-regel eksisterer for ollama.exe
- `Enabled`: 1 = True; betyder reglen er aktiv
- `Direction`: 2 = Outbound; betyder regel vedrører udgående trafik
- `Action`: 4 = Block; betyder trafikken blokeredes

alle værdier peger på, at både regelkonfigurationen og systemet var i den forventede tilstand under analysen.

### Praktisk demonstration af blokeringen

For at demonstrere, at reglen fungerer, vises her hvordan netværksstatus blev verificeret.

**Netstat-output, der viser Ollama-lytteprocesen:**

```
TCP    127.0.0.1:11434        0.0.0.0:0              LISTENING
```

Dette udsnit fra `netstat -ano` viser, at:
- Port 11434 lyttes på (LISTENING)
- Kun fra 127.0.0.1 (localhost), ikke fra 0.0.0.0 (alle netværksinterfaces)
- Destination er 0.0.0.0:0, fordi det er en lokal listen, ikke en afgående forbindelse

Kombineret med outbound-blokeringen betyder det, at selv hvis Ollama-processen forsøgte at oprette en udgående forbindelse, ville den blive blokeret af Windows Firewall før den kunne forlade maskinen.

### Praktisk test: Forsøg på udgående forbindelse

For at vise regelens praktiske effekt kunne man køre en test:

**Uden blokeringen** kunne en proces køre `curl https://api.example.com` og potentielt sende data.

**Med blokeringen** ville det samme forsøg mislykkes, fordi Windows Firewall ville afvise de udgående pakker fra ollama.exe. I et typisk tilfælde ville processen se en timeout eller en nedlagt forbindelse (connection refused), afhængigt af hvordan applikationen håndterer afvisningen.

I denne opsætning blev blockeringen testveret indirekte gennem verifikationens `has_outbound_block_rule`-flag, som viser, at reglen eksisterer og er enabled.

### Regel-afstemning med blokerings-script

Hvis reglen skulle gentages eller migreres til anden hardware, indeholder projektet scriptet:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\block_ollama_outbound.ps1
```

Dette script:
1. Søger efter ollama.exe på standardinstallationsstien
2. Kontrollerer om en regel ved navn "Block Ollama Outbound" allerede eksisterer
3. Opretter reglen, hvis den ikke eksisterer  
4. Returnerer regelstatus som visning

Reglen kan fjernes gennem Windows Firewall GUI (Windows Defender Firewall med avanceret sikkerhed) eller gennem PowerShell:

```powershell
Remove-NetFirewallRule -DisplayName "Block Ollama Outbound"
```

### Dokumentering af dataflows under analyzed

Med både localhost-binding (127.0.0.1:11434) og outbound-blokering aktiv, var dataflowet under PEEM-analysen som følger:

1. Python-script på lokal PC læser rensede interaktionsfiler fra lokal harddisk
2. Python-script sender prompt-respons-par til Ollama via `http://127.0.0.1:11434/api/generate`
3. Ollama-proces behandler anmodningen lokalt (CPU-baseret inferens)
4. Ollama returnerer evalueringsresultat til Python-script på samme PC
5. Python-script skriver rapport til lokal harddisk i `reports/`

Trin 2-4 forbliver altid lokale på maskinen, fordi:
- IP-destinationen er 127.0.0.1 (samme PC)
- Selv hvis en proces ville tjekke eksterne tjenester, ville outbound-reglen blokere det
- Der var ingen brugerdataaflytninger ud af systemet som del af PEEM-evalueringen

### Sammenfatning

Firewall-reglen "Block Ollama Outbound" var aktiv under hele PEEM-analysen. Reglen er konfigureret til at blokere all outbound trafik fra ollama.exe, sætter således en teknisk grænse for, hvad Ollama-processen kan kommunikere med. Kombineret med localhost-bindingen sikrer den, at behandlingen af evalueringsmaterialet forbliver afskærmet fra eksterne forbindelser. Verifikationen af regelens aktive status blev gennemført og dokumenteret gennem automatiserede PowerShell-skripter, der bekræfter regelens tilstedeværelse og enabled-status.
