# Figurbilag

## Formål

Dette bilag dokumenterer præcist, hvordan projektets figurer er blevet fremstillet. Fokus er ikke på den analytiske tolkning af figurerne, men på den tekniske og metodiske proces fra rå tekstdata til færdige grafer. Bilaget beskriver derfor datakilder, mellemprodukter, beregningsregler, normaliseringer, interpolationer og outputformater, så grafikproduktionen kan reproduceres så direkte som muligt.

## Overordnet datagrundlag

Figurerne bygger på to primære datatyper:

1. De rensede interaktionsfiler i mappen `rensede_interaktioner/`.
2. De PEEM-rapporter, som indeholder de kvantitative scoretabeller for hvert gruppeforløb i `reports/peem_prompt_evaluation_reports/`.

De rensede interaktionsfiler fungerer som grundlag for graferne over promptlængde og kontekstafhængighed. PEEM-rapporterne fungerer som grundlag for graferne over prompt- og responskvalitet over tid samt for heatmaps over de ni PEEM-kriterier.

Den centrale arbejdslogik er derfor todelt: nogle figurer udledes direkte af de rensede tekstinteraktioner, mens andre udledes af de scoretabeller, der er skrevet ind i de genererede PEEM-rapporter.

## Den generelle grafpipeline

Grafproduktionen er implementeret i separate Python-scripts i mappen `scripts/`. Der er ikke én samlet masterfil for alle figurer; i stedet producerer hvert script sin egen figurfamilie. Det gør processen mere gennemsigtig, fordi hver figurtype kan spores tilbage til den kode, der beregner og tegner netop den type graf.

Fælles for alle figurscripts er, at de kører lokalt og skriver output direkte til `reports/peem_prompt_evaluation_reports/figures/`. Hvor det er relevant, gemmes figurer både som SVG og PNG. SVG bruges, når figuren skal kunne skaleres uden kvalitetstab, mens PNG bruges til visninger eller sammenhænge, hvor rasterformat er mere praktisk.

## Grafer over promptlængde

Graferne over promptlængde er lavet i `scripts/plot_prompt_length_trends.py`.

Scriptet læser hver fil i `rensede_interaktioner/` med navnemønstret `Gruppe*_interaktioner_renset.txt`. Hver fil parses som en sekvens af interaktioner, hvor et par kun medtages, hvis både prompt og svar er til stede. Ufuldstændige eller afbrudte interaktioner frasorteres derfor, så grafikken bygger på komplette prompt-respons-par.

For hvert komplet par beregnes:

- promptens nummer i forløbet,
- hvor langt forløbet er nået i procent af gruppens samlede længde,
- antal tegn i promptteksten.

Antallet af tegn er beregnet på den rensede prompttekst efter trimning af ydre linjeskift og mellemrum, men inklusive de mellemrum, der indgår inde i teksten. Det betyder, at promptlængden er en ren tekstlig længde og ikke et semantisk mål.

Scriptet skriver først et mellemprodukt i CSV-format til `reports/peem_prompt_evaluation_reports/figures/prompt_length/data/prompt_length_summary.csv`. Denne fil bruges derefter som datagrundlag for de øvrige promptlængdefigurer.

De følgende figurer produceres af scriptet:

- En separat linjegraf for hver gruppe, hvor promptnummeret er på x-aksen, og antal tegn er på y-aksen.
- Kombinerede gruppefigurer, hvor forløbene er normaliseret til en fælles 0-100 procentskala, så grupper med forskellig længde kan sammenlignes.
- En gennemsnitsfigur, hvor de normaliserede forløb er lagt sammen på tværs af grupper.
- Tabellen over promptlængde i delintervaller, hvor promptforløbet deles op i intervaller på otte prompts ad gangen.

Når grupperne sammenlignes direkte, anvendes interpolation til at omsætte hvert gruppes forløb til de samme x-værdier. Det betyder, at graferne ikke bare overlejrer rå punkter, men estimerer et glat forløb på fælles procentpunkter. Den fremgangsmåde bruges, fordi grupperne ikke har helt samme antal prompts.

Den annoterede promptlængdefigur produceres i `scripts/plot_prompt_length_annotated.py`. Her læses den tidligere genererede CSV-fil sammen med teksten i `kvantitativ undersøgelse.txt`. Teksten placeres i en separat tekstboks i figuren, mens promptlængdekurverne stadig tegnes ud fra CSV-data. Scriptet gemmer både `prompt_length_annotated.png` og `prompt_length_annotated.svg`.

## Grafer over kontekstafhængighed

Graferne over kontekstafhængighed er lavet i `scripts/plot_context_dependency.py`.

Her analyseres de samme rensede interaktionsfiler, men med et andet formål. Scriptet klassificerer prompts ud fra tre konkrete tegn på kontekstafhængighed:

- henvisninger til vedhæftede filer eller filtyper som billeder, screenshots og uploads,
- henvisninger til valgte elementer i brugerfladen,
- tydeligt deiktiske formuleringer, for eksempel ord som peger på noget synligt eller allerede etableret i samtalesituationen.

Kategorierne overlapper bevidst. En enkelt prompt kan derfor blive talt med i mere end én kategori, hvis den både nævner et vedhæftet billede og anvender deiktisk sprog.

Scriptet producerer tre SVG-figurer:

- en cirkelfigur, der viser andelen af prompts, som er kontekstafhængige,
- en søjlefigur, der viser de forskellige typer af kontekstafhængighed,
- en søjlefigur, der fordeler kontekstafhængige prompts på grupper.

Alle tre figurer skriver output som SVG-filer i figurmappen, så de kan indsættes og justeres uden tab af opløsning.

## Grafer over PEEM over tid

Graferne over PEEM-scorer over tid er lavet i `scripts/plot_peem_time_trends.py`.

Scriptet læser ikke de rensede interaktionsfiler direkte. I stedet læser det de markdownrapporter, der allerede indeholder de kvantitative PEEM-tabeller for hver gruppe. Det afgørende datastykke er sektionen med overskriften `### Pair-level score summary` i hver rapport. Herfra parses hver række i tabellen, så prompt- og responsscorer kan kobles til gruppe og parnummer.

Scriptet skriver først en CSV-fil med de udtrukne scorer. Denne CSV fungerer som mellemprodukt for flere andre figurer i projektet. Derefter genereres flere graftyper:

- en rå tidsserie pr. gruppe, hvor `Prompt overall` og `Response overall` vises i kronologisk rækkefølge,
- en normaliseret figur, hvor hele forløbet er omregnet til 0-100 procent af gruppens længde,
- en gennemsnitsfigur, hvor de normaliserede forløb er gennemsnitliggjort på tværs af grupper,
- en prompt-only figur, hvor kun `Prompt overall` vises for alle grupper,
- en gennemsnitsfigur for promptkvalitet,
- figurer, der viser de enkelte PEEM-kriterier over tid,
- figurer, der opdeler forløbene i sektioner og sammenligner første, midterste og sidste del.

Normaliseringen til 0-100 procent sker for at gøre forløb med forskelligt antal par sammenlignelige. Før sammenligningen anvendes der desuden en glidende middelværdi med vinduesstørrelse 3 på nogle af kurverne. Derefter interpoleres værdierne til faste x-punkter, typisk i trin på 5 eller 10 procent. Det betyder, at de endelige figurer viser et harmoniseret udviklingsforløb snarere end rå, ujævnt fordelte observationspunkter.

Forskellen mellem de forskellige tidsseriefigurer er primært, hvilke scoringsfelter der vises:

- `Prompt overall` bruges som samlet mål for promptkvalitet.
- `Response overall` bruges som samlet mål for responskvalitet.
- De enkelte kriterier bruges, når udviklingen skal ses mere detaljeret for eksempelvis relevans, coherence eller clarity.

Scriptet skriver også figurenes billedtekster til `peem_time_trend_captions.md`, så de analytiske kommentarlinjer er adskilt fra selve tegningen.

## Grafer over responskriterier pr. gruppe

Graferne over responskriterier pr. gruppe over tid er lavet i `scripts/plot_response_criteria_by_group_over_time.py`.

Dette script bruger de samme PEEM-rapporttabeller som tidsseriegrafen, men det fokuserer kun på de seks responskriterier:

- Accuracy
- Coherence
- Relevance
- Objectivity
- Clarity
- Conciseness

For hver gruppe beregnes et normaliseret forløb på 0-100 procent af gruppens længde. Derefter interpoleres scorerne til faste x-punkter i trin på 5 procent. Resultatet er én SVG-figur pr. kriterium, hvor grupperne kan sammenlignes direkte på samme skala.

Derudover produceres en trepanelsfigur med Relevance, Coherence og Clarity side om side. I denne figur vises også en stiplet gennemsnitslinje for det pågældende kriterium på tværs af alle grupper. Det gør det lettere at se, om en gruppe ligger over eller under den samlede tendens.

## Heatmaps over PEEM-kriterierne

Heatmaps over de ni PEEM-kriterier er lavet i `generate_peem_heatmaps.py`.

Her samles to datakilder:

- promptkriterierne læses fra CSV-filen med pair scores,
- responskriterierne udtrækkes fra de markdownrapporter, der indeholder de kvantitative tabeller.

De to dele merges på `group` og `pair_number`, så hvert prompt-respons-par får en samlet række med alle ni kriterier.

Heatmap-scriptet pivoterer derefter data, så grupperne bliver rækker, og parnumrene bliver kolonner. Hver celle annoteres med scoreværdien med to decimaler. Farveskalaen er `RdYlGn`, og skalaen er fast sat til intervallet 1 til 5. Det betyder, at figuren altid læses på samme scoregrundlag, uanset hvilken kriterium den viser.

Der produceres i alt ni SVG-heatmaps, ét for hvert PEEM-kriterium:

- Clarity and Structure
- Linguistic Quality
- Fairness
- Accuracy
- Coherence
- Relevance
- Objectivity
- Clarity
- Conciseness

Heatmaps gemmes i figurmappen som skalerbare vektorgrafikker, så de kan indsættes i dokumenter uden at miste læsbarhed.

## Outputformat og reproducerbarhed

Grafproduktionen er opbygget, så hvert skridt efterlader et spor i filsystemet. Det vil sige, at data ikke kun omsættes til figurer, men også til mellemprodukter, som gør processen efterprøvbar.

De vigtigste mellemprodukter er:

- CSV-filen med promptlængder,
- CSV-filen med PEEM pair scores,
- markdownfilen med billedtekster til tidsserierne,
- de færdige SVG- og PNG-filer i figurmappen.

Den praktiske reproduktion af figurerne kræver derfor ikke manuel redigering i selve grafikfilerne. Den kræver derimod, at de relevante scripts køres igen på baggrund af de samme rensede interaktionsfiler og de samme PEEM-rapporttabeller. Når det er tilfældet, vil figurerne blive genereret ud fra de samme beregningsregler og med samme struktur som i den aktuelle version af analysen.
