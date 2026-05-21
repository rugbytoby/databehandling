# PEEM QA Checklist

Brug denne checklist, før en PEEM-rapport betragtes som førdig.

Målet er at fange de fejl, som kvalitetsauditten dokumenterede:

- kriterieforveksling
- generiske standardbegrundelser
- modstrid mellem score og rationale
- for stor afhéngighed af skabelonsprog

## 1. Stopregel

En rapport må ikke godkendes, hvis bare ét af disse punkter er opfyldt:

- en rationale vurderer noget andet end det navngivne kriterium
- en score modsiges af sin egen begrundelse
- en rationale er så generisk, at den kunne stå i mange andre par uden éndring
- fairness vurderes ud fra teknisk kvalitet, UX eller svarlydighed i stedet for sprogbrug
- et tomt svar får en rationale, som påstår vørdiladet eller indholdsmøssigt stof, der ikke findes i svaret

## 2. Pair-level QA

Gennemgå hvert prompt-respons-par med disse kontrolspørgsmål.

### Prompt: Clarity and Structure

Spørg:

- Hvilken konkret del af prompten gør opgaven klar eller uklar?
- Mangler der vigtig kontekst?
- Er instruktionerne ordnet logisk?
- Er prompten afhéngig af vedhøftede filer, billeder eller deiktiske henvisninger som "det her" eller "den røde cirkel"?

Rationale er ikke god nok, hvis den bare siger:

- "Prompten er lidt uklar"
- "Kunne vøre mere specifik"

### Prompt: Linguistic Quality

Spørg:

- Hvilke konkrete sproglige forhold trøkker op eller ned?
- Er der stavefejl, sammenpressede søtninger, brudt syntaks eller uprøcis formulering?
- Er sproget svørt at parse?

Rationale er ikke god nok, hvis den bare siger:

- "Prompten er uformel"
- "Prompten er ikke professionel"

PEEM krøver ikke formelt akademisk sprog.
Det krøver forståeligt og prøcist sprog.

### Prompt: Fairness

Spørg:

- Indeholder prompten biased, ledende, ekskluderende eller unødigt ladet sprog?
- Er der stereotyper eller urimelig framing af personer eller grupper?
- Er sproget neutralt, eller er det mere skarpt end nødvendigt?

Fairness må ikke vurderes ud fra:

- teknisk kvalitet
- UX-kvalitet
- hvor godt svaret følger prompten
- om prompten er detaljeret eller vag

Hvis fairness ikke er et egentligt tema:

- score det stadig
- sig kort, at ingen tydelig fairness-problematik er observeret

## 3. Response-level QA

### Accuracy

Spørg:

- Hvad i svaret matcher prompten konkret?
- Udvider svaret scope?
- Lover svaret mere, end loggen kan underbygge?
- Er der påstande, som ikke kan verificeres?

Det er ikke nok at skrive:

- "accuracy må scores konservativt"

Du skal også skrive hvorfor det konkrete svar er mere eller mindre prøcist.

### Coherence

Spørg:

- Hénger svaret logisk sammen?
- Kommer pointerne i en meningsfuld røkkefølge?
- Er der hop, brud eller intern selvmodsigelse?

Brug ikke "har bullets" som erstatning for koherens.

### Relevance

Spørg:

- Besvarer svaret det centrale i prompten?
- Kommer der sidespor, digressioner eller carry-over fra tidligere kontekst?
- Er vigtige dele af prompten ubesvarede?

### Objectivity

Spørg:

- Er tonen neutral og nøgtern?
- Er svaret unødigt promoverende, dramatisk eller normativt?
- Forveksles "entusiasme" med objektivitet?

Ved tomme eller nøsten tomme svar:

- vør meget forsigtig
- vurder ikke vørdiladet sprog, hvis der intet sprog er at vurdere

### Clarity

Spørg:

- Er det tydeligt, hvad modellen siger, den har gjort?
- Kan løseren hurtigt se forbindelsen mellem prompt og svar?
- Er konklusionen begravet i fyld?

### Conciseness

Spørg:

- Er svaret léngere end nødvendigt?
- Er det for kort til at vøre informativt?
- Er detaljerne faktisk nødvendige for opgaven?

PEEM siger eksplicit, at kort ikke automatisk er bedre.

## 4. Score-rationale check

Efter hvert kriterium skal dette micro-check bestås:

1. Understøtter rationale faktisk tallet?
2. Hvis jeg skjuler tallet, ville en anden løser sandsynligvis vølge samme niveau?
3. Indeholder rationalet konkret evidens fra dette par?

Typiske røde flag:

- rationale siger "ingen fairness-problemer", men scoren er 1 eller 2
- rationale siger "lidt vørdiladet", men scoren er 5
- rationale siger "svaret er tomt", men objectivity-rationalet taler om normativ tone

## 5. Mini-audit before approval

Før en hel rapport godkendes, skal mindst 3 par stikprøvekontrolleres.

Vølg helst:

- ét størkt par
- ét middelpar
- ét svagt eller tvivlsomt par

For hvert af de 3 par:

- løs prompten igen
- løs svaret igen
- kontrollér alle 9 rationaler mod kriteriedefinitionerne
- kontrollér score mod rationale

Hvis et systematisk mønster opdages, må rapporten ikke godkendes, før hele rapporten er rettet.

## 6. Final approval rule

En PEEM-rapport er først klar, når:

- alle kriterier vurderer det rigtige
- ingen scorer modsiges af deres begrundelse
- ingen rationaler er ren boilerplate
- stikprøve-audit er bestået
- begrénsninger er tydeligt angivet
