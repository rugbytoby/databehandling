# GDPR-checkliste for lokal LLM på denne pc

Denne checkliste er lavet til den konkrete lokale Ollama-opsøtning i dette projekt.

## 1. Teknisk afgrénsning

- Brug kun lokale modeller, der allerede er hentet med Ollama.
- Kør analyser mod `127.0.0.1:11434` og ikke mod eksterne API'er.
- Brug kun lokale inputfiler i projektmappen.
- Gem output lokalt i `reports/`.

## 2. Netvørkskontrol

- Bekrøft at Ollama kun lytter på `127.0.0.1:11434`.
- Blokér udgående trafik for `ollama.exe` i Windows Firewall.
- Undgå `ollama pull` under behandling af projektdata.
- Kør helst analysen uden andre cloud-vørktøjer åbne i samme workflow.

## 3. Dataminimering

- Brug kun de nødvendige prompt- og svarfiler.
- Undgå at løgge rå personoplysninger i prompts, rapporter eller filnavne.
- Fjern eller pseudonymisér direkte identifikatorer før analyse.
- Kontroller at outputrapporter ikke gengiver unødige personhenførbare oplysninger.

## 4. Dokumentation

- Notér hvilken lokal model der blev brugt.
- Notér at kald gik til `localhost`.
- Gem resultatet fra den lokale verifikationsrutine.
- Notér om firewall-blok for udgående trafik var aktiv under analysen.

## 5. Lokal verifikation

Kør denne kommando:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\verify_local_ollama_privacy.ps1
```

Det vigtigste at kontrollere i outputtet er:

- `ollama_exe_exists` er `true`
- `localhost_only` er `true`
- `has_outbound_block_rule` er `true`

## 6. Praktisk konklusion

Hvis verifikationen viser lokal binding til `127.0.0.1` og en aktiv outbound firewall-blok for `ollama.exe`, har du en størk praktisk kontrol, der understøtter at data forbliver på denne pc under selve analysen.
