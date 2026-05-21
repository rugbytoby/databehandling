

## Bilag

**Lokal PEEM evaluering gennem Ollama**

### Introduktion til evalueringsopsætningen

Alle PEEM evalueringer i denne analyse blev gennemført lokalt på en Windows 11 PC. Formålet med opsætningen var at sikre, at behandlingen af datamaterialet kunne foregå uden brug af eksterne cloudtjenester. Bilaget dokumenterer derfor ikke kun, hvad der blev evalueret, men også hvordan den tekniske opsætning blev etableret, så prompt respons par kunne behandles lokalt på den anvendte maskine.

Det er centralt at understrege, at selve evalueringsprocessen var lokal. De rensede interaktionsfiler blev læst fra den lokale harddisk, behandlet gennem en lokalt afviklet Ollama instans og skrevet tilbage til lokale rapportfiler. Ingen promptdata, responsdata eller evalueringsresultater blev som led i evalueringen sendt til eksterne servere, cloud API’er eller tredjepartstjenester.

### Modeltilstand og versionering

Evalueringerne blev gennemført med Llama 3 `llama3:latest`, som var installeret lokalt gennem Ollama. Til kortere testkørsler blev også Qwen 2.5 3B `qwen2.5:3b` anvendt. Modelvalget blev foretaget ud fra en afvejning mellem nuanceringsgrad og lokal afviklingshastighed på standardhardware uden dedikeret GPU.

Det er vigtigt at skelne mellem modelinstallation og evaluering. Selve modellen blev på et tidligere tidspunkt hentet og installeret lokalt gennem Ollama. Denne installation er ikke en del af selve evalueringsprocessen. Når modellen først var installeret på den lokale maskine, blev de efterfølgende PEEM evalueringer gennemført lokalt uden at sende inputdata eller outputdata ud af computeren.

Da Ollama og modeltags kan ændre sig over tid, fastlåser denne dokumentation det konkrete setup, der blev anvendt i analysen. Hvis evalueringen senere skal gentages, bør samme model og samme konfiguration anvendes så tæt som muligt, selv om helt identiske resultater ikke kan garanteres på grund af generative modelllers stokastiske karakter.

### Hardwareopbygning og begrænsninger

Alle evalueringer blev gennemført på en Windows 11 PC uden dedikeret GPU. Systemet var derfor CPU baseret, og Ollama inferensen belastede CPU’en markant under evalueringerne. Denne begrænsning påvirkede først og fremmest hastigheden, ikke den grundlæggende logik i evalueringsforløbet. En typisk evaluering af 3 til 4 prompt respons par tog omkring 2 til 5 minutter afhængigt af længden på materialet.

Hukommelsesbegrænsninger blev håndteret gennem Ollamas `keep alive` parameter, så modellen kunne blive i RAM mellem flere evalueringer. Det reducerede den samlede køretid og gjorde det muligt at afvikle analysen som sekventielle batch jobs. Denne del af opsætningen vedrørte alene lokal ressourcehåndtering på den anvendte PC.

### Arkitektur for evalueringskald

Evalueringerne blev orkestreret gennem et Python script, som læste lokale instruktionsfiler, parse de rensede interaktionsfiler, identificerede komplette prompt respons par, byggede evalueringskald til Ollama, parse modeloutputtet og skrev resultaterne til lokale rapporter.

Det centrale punkt i denne arkitektur er, at evalueringskald blev sendt til `http://127.0.0.1:11434/api/generate`. Adressen `127.0.0.1` er localhost og henviser til den samme computer, som scriptet blev kørt på. Det betyder, at kommunikationen mellem Python scriptet og Ollama foregik internt på den lokale maskine. Kaldet blev dermed ikke sendt til en ekstern server, men til en lokalt hostet Ollama instans på samme PC.

De rensede interaktionsfiler blev læst fra lokale filer, og de færdige PEEM rapporter blev skrevet til lokale mapper. Evalueringen bestod derfor af en lokal kæde, hvor input blev læst lokalt, behandlet lokalt og gemt lokalt.

Hver anmodning til Ollama modtog fuldt prompt, fuldt respons og eksplicitte instruktioner for, hvordan scorer skulle returneres. Der blev ikke foretaget chunking eller summarisering af par før evaluering. Hvert prompt respons par blev således evalueret i sin fulde tekstlige form. Hvis der i de oprindelige interaktionslogs optrådte henvisninger til filer eller billeder, indgik disse alene som tekstlige referencer i loggen, medmindre andet udtrykkeligt er angivet. De blev ikke som led i PEEM evalueringen uploadet eller videresendt til eksterne tjenester.

### Input og outputformat for evaluator

Hver PEEM evaluering blev struktureret som et system prompt og et user prompt. System prompten instruerede modellen i PEEM rammen og specificerede, at ét prompt respons par skulle vurderes ad gangen, at hver score skulle være et heltal fra 1 til 5, og at output skulle returneres i et fast tekstformat. User prompten indeholdt det konkrete prompt respons par i klar tekst samt den nødvendige kontekst for vurderingen.

Returneringen fra Ollama blev parse linje for linje og mappet til de relevante PEEM kategorier. Denne behandling foregik i Python scriptet på den lokale maskine. Der blev ikke anvendt eksterne analyseplatforme til at fortolke eller lagre outputtet.

### Evalueringsopsætning som zero shot

Alle evalueringer blev gennemført som zero shot. Det betyder, at modellen ikke fik eksempelbesvarelser på korrekt PEEM scoring før vurderingen af det aktuelle par. I stedet modtog modellen kun instruktioner om kriteriernes betydning og blev bedt om at anvende dem direkte på det konkrete prompt respons par.

Denne beslutning havde både en metodisk og en teknisk begrundelse. Metodisk reducerede det risikoen for, at eksempler kunne præge vurderingen. Teknisk reducerede det mængden af kontekst, som skulle indlæses per lokalt evalueringskald, hvilket var relevant på en CPU baseret opsætning.

### Temperaturstyring

Ollama kaldet blev gennemført med `temperature=0.1`, hvilket reducerede variation i modellens output og gjorde evalueringerne mere stabile på tværs af kørsler. Context window blev sat til `2048` tokens, hvilket var tilstrækkeligt til langt de fleste prompt respons par i materialet.

Disse indstillinger vedrører alene den lokale modelafvikling og ændrer ikke ved det centrale forhold, at behandling og generering foregik på den lokale maskine.

### Dataminimering og lokal binding

Et afgørende princip i denne evalueringsopsætning var lokal binding. De rensede interaktionsfiler blev opbevaret lokalt og behandlet lokalt. Python scriptet sendte ikke prompt respons par til eksterne cloud API’er, GPU tjenester eller analyseplatforme. Ollama instansen lyttede på localhost, og kommunikationen mellem script og model foregik derfor internt på samme PC.

Under analysen blev udgående netværksforbindelser for `ollama.exe` blokeret gennem Windows Firewall. Denne afgrænsning blev anvendt som en ekstra teknisk sikkerhed for, at evalueringsdata ikke kunne sendes ud under selve afviklingen. På den baggrund blev inputdata læst lokalt, evalueret lokalt og gemt lokalt gennem hele processen.

### Behandling af data og visualiseringer

Som led i den videre databehandling blev de rensede interaktionsfiler behandlet i Python, hvor komplette prompt respons par blev identificeret og afgrænset som analyseenheder. Ufuldstændige eller afbrudte interaktioner blev frasorteret, så de efterfølgende opgørelser tog udgangspunkt i sammenlignelige forløb. Derudover blev de relevante scoringsfelter fra PEEM rapporterne samlet i tabelform, så prompt- og responsvurderinger kunne kobles til samme gruppe og samme parnummer.

Visualiseringerne blev genereret lokalt ud fra disse strukturerede data. Plottene over promptlængde blev beregnet på baggrund af antal tegn i hver prompt, hvorefter forløbene blev normaliseret til en fælles 0-100 procents skala for at muliggøre sammenligning på tværs af grupper med forskellig længde. I de sammenlignende figurer blev der desuden anvendt interpolation og glidende gennemsnit, så udviklingen fremstod som et sammenhængende forløb frem for som isolerede enkeltpunkter. Heatmaps over PEEM kriterierne blev konstrueret ud fra de samlede scoringsdata og viser gruppers scoreudvikling på tværs af de ni kriterier, mens figurerne over kontekstafhængighed bygger på en klassifikation af prompts, hvor vedhæftninger, valgte grænsefladeelementer og deiktiske henvisninger registreres som analytisk relevante markører.

Alle figurer blev produceret som lokale outputfiler i rapportmappen, primært som SVG for at bevare skarphed ved indsættelse i dokumenter og senere redigering. Denne arbejdsform betyder, at visualiseringerne ikke fungerer som løse illustrationer, men som dokumenterede afledninger af det samme datamateriale, der ligger til grund for analysen. Derved bliver figurerne et metodisk mellemled mellem rå data og den efterfølgende fortolkning, snarere end et separat eller dekorativt lag.

### Afgrænsning

Bilaget dokumenterer den tekniske evalueringsproces for de lokale PEEM vurderinger. Hvis datamaterialet tidligere har indgået i andre arbejdsgange uden for denne specifikke evalueringsopsætning, må disse vurderes særskilt. Det, der dokumenteres her, er alene den konkrete PEEM evaluering gennem Ollama. Inden for denne afgrænsning blev promptdata, responsdata og evalueringsresultater behandlet lokalt på den anvendte PC og ikke overført til eksterne servere som led i evalueringen.

