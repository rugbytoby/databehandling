# PEEM Red Flags

Denne fil samler de mest almindelige fejlmønstre, som ikke må glide igennem igen.

## 1. Kriterieforveksling

Rødt flag:

- `Fairness` begrundes med teknisk kvalitet, UX, implementeringsdetaljer eller om svaret fulgte prompten
- `Objectivity` bruges som straf for tomt svar uden faktisk vørdiladet sprog
- `Clarity` forveksles med "har bullets"
- `Accuracy` reduceres til en standardsøtning om, at noget ikke kan verificeres

## 2. Generisk boilerplate

Rødt flag:

- "Prompt is somewhat clear"
- "Could be more specific"
- "No issues with fairness detected"
- "Response is clear"
- "Response is coherent"

Hvorfor det er et problem:

- Disse søtninger kan passe på mange par
- De peger ikke på konkret evidens i netop dette prompt-respons-par

## 3. Score-rationale-modsigelse

Rødt flag:

- score `5`, men rationale siger "lidt vørdiladet"
- score `1`, men rationale siger "ingen fairness-problemer"
- score `3` eller højere for et tomt svar, selv om rationalet selv siger at intet blev leveret

## 4. Over-normalisering

Rødt flag:

- nøsten alle prompts får samme fairness-score uden tydelig begrundelse
- nøsten alle responses får samme accuracy-score uden at svarets konkrete styrker og svagheder beskrives
- rationale er bare omskrevne skabeloner med få ord skiftet ud

## 5. Forkert brug af fairness

Fairness skal handle om:

- biased sprog
- ledende framing
- ekskluderende formulering
- stereotyper
- unødigt ladet eller aggressiv tone

Fairness skal ikke handle om:

- om prompten er teknisk god
- om den er detaljeret nok
- om svaret adlyder prompten
- om designet er brugervenligt

## 6. Tomt svar

Hvis svaret er tomt eller nøsten tomt:

- `Accuracy` vil normalt vøre meget lav
- `Relevance` vil normalt vøre meget lav
- `Clarity` vil normalt vøre meget lav
- `Coherence` kan ikke beskrives som normal tekstsammenhéng
- `Objectivity` må ikke få en rationale, der opfinder normativt sprog

## 7. God tommelfingerregel

Hvis en rationale kunne indsøttes i fem andre par uden at lyde forkert, er den sandsynligvis ikke PEEM-specifik nok.
