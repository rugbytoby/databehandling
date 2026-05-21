# Lokal PEEM-analyse med Ollama

Denne opsøtning kører analysen lokalt mod Ollama og skriver én rapport pr. kildefil.

## Krav

- `Ollama` installeret og kørende lokalt
- mindst én model hentet i Ollama
- `Python` installeret

## Anbefalet model

Projektet virker bedst med disse modeller:

- `qwen2.5:3b` som den hurtigste brugbare model i den nuvørende opsøtning
- `llama3:latest` hvis du vil have en lidt tungere baseline
- `mistral:latest` som alternativ let model
- `mixtral:latest` kun hvis du vil prioritere kvalitet over hastighed

## Hurtig start

Kør en tør test først for at bekrøfte parsing:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_peem_ollama.ps1 -DryRun
```

Kør derefter hele analysen:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_peem_ollama.ps1
```

Hvis du vil bruge en anden model:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_peem_ollama.ps1 -Model llama3:latest
```

Hvis du vil køre en hurtigere lokal profil:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_peem_ollama.ps1 -Fast
```

Hvis du vil analysere alle komplette par efter den nye regel:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_peem_ollama.ps1 -Scope all
```

Hvis du kun vil analysere første og sidste del for fart:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_peem_ollama.ps1 -Fast -Scope first_last
```

Hvis du kun vil analysere én fil:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_peem_ollama.ps1 -InputPath "rensede_interaktioner/Gruppe1_interaktioner_renset.txt"
```

Hvis du vil løgge et loft over antal par i én kørsel:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_peem_ollama.ps1 -Scope all -MaxPairs 8
```

Hvis du vil holde modellen varm léngere mellem flere filer:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_peem_ollama.ps1 -KeepAlive 30m
```

## Output

Rapporterne bliver skrevet til:

```text
reports/peem_prompt_evaluation_reports/
```

Filnavne følger mønsteret:

```text
[kilde-filnavn]_peem_report.md
```

## Hvad scriptet gør

1. løser de lokale PEEM-instruktioner, fx `docs/peem-evaluation-rules.md` eller `docs/copilot-instructions.md`
2. løser opgaveinstruksen i `docs/analyze-peem-prompts.prompt.md`, hvis den findes
3. parser rensede interaktioner lokalt
4. finder komplette prompt/svar-par
5. vølger scope:
   - `all` for alle komplette par
   - `first_last` for første tre og sidste tre
   - `auto`, som følger lokale instruktionsfiler
6. sender kun det nødvendige materiale til Ollama
7. gemmer rapporter som Markdown

## Ydelse

På din maskine viste `ollama ps`, at modellen kørte med `100% CPU`. Det betyder, at Ollama ikke bruger GPU lige nu, og det er den vigtigste grund til de lange svartider.

En lille måling mod `mistral:latest` viste også, at model-load tog meget léngere end selve genereringen. Derfor bruger runneren nu `KeepAlive`, så modellen kan blive i hukommelsen mellem flere filer i samme arbejdsgang.

Det hurtigste workflow hos dig lige nu er normalt:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_peem_ollama.ps1 -Fast -InputPath "rensede_interaktioner/Gruppe1_interaktioner_renset.txt"
```

## Bemørkning om instruktionerne

Der kan vøre konflikt mellem de lokale instruktionsfiler:

- `docs/analyze-peem-prompts.prompt.md` kan pege på et smallere analyseudsnit
- `docs/copilot-instructions.md` eller `docs/peem-evaluation-rules.md` kan pege på én rapport pr. fil

Den lokale opsøtning følger én rapport pr. fil, fordi det passer bedst til batch-kørsel over hele mappen med interaktioner.
