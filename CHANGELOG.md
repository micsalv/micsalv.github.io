# CHANGELOG

## Non rilasciato — candidato v1.1.3

- Allineamento delle annualità e delle versioni delle dieci risorse ai repository originali e alle indicazioni del docente.
- SwappyBase associata alle classi I e V, con finalità distinte; aggiornamento della scheda e dei test.
- Nessuna modifica alle applicazioni, ai collegamenti o alla logica di filtraggio.

## v1.1.2 — 2026-12-12

- Rettifica del payoff istituzionale e dei titoli del metodo.
- Consolidamento documentale della v1.1.1 già pubblicata.

## v1.1.1 — 2026-12-12

- Integrazione di Il Natale di Ebenezer Byte v1.0.0 nel catalogo: 20 enigmi sulla selezione in C, classi II–III dopo i prerequisiti.
- Aggiornamento dei conteggi, della descrizione dell’ambito C e dei test del catalogo.

## v1.1.0 — 2026-12-11 (versione del portale)

### Identità grafica

- Adeguamento dell'identità istituzionale al Brand Kit SALVEMINI / LAB v1.1.
- Sostituzione del precedente monogramma SLB con Fusion Primary A3.
- Aggiornamento delle favicon con Fusion Micro.
- Aggiornamento del banner del repository e delle immagini di anteprima sociale.
- Conservazione del wordmark GPT-CE01, della palette, della tipografia, della tagline e del payoff istituzionale.

### Documentazione

- Aggiornamento del README con le informazioni relative alla pubblicazione della versione v1.0.0.
- Consolidamento dello storico delle versioni e dei riferimenti alla release ufficiale.

### Compatibilità

- Nessuna modifica alle funzionalità didattiche, al catalogo delle risorse e alla navigazione.
- Conservazione degli URL, dei collegamenti alle applicazioni, dell'architettura tecnica e delle licenze esistenti.

### Collaudo e limiti

- Catalogo valido (9 risorse); sincronizzazione senza divergenze; test Python 46/46 e JavaScript 15/15 eseguiti dal docente, con output analizzato dall'assistente.
- Collaudo manuale riferito dal docente: 18/18; integrità asset verificata tramite 16/16 hash Git; diff limitato ai 18 file previsti prima del consolidamento finale.
- Deployment del rebranding e favicon Fusion confermati dalle evidenze del docente; Social Preview del repository aggiornata su conferma del docente. Verifiche online conclusive e anteprime effettive da completare.
- Data indicata per il consolidamento della versione del portale; data della release GitHub risultante dalla pubblicazione effettiva.
- Su Windows usare `git fetch --no-tags` o `git pull --no-tags` per evitare il conflitto tra i due tag storici conservati.
- Conservata la riserva sulla leggibilità della favicon a 16 px.

## v1.0.0 — 2026-12-10

### Aggiunte
- Portale didattico statico con cinque pagine, pagina 404 e nove risorse collegate nei repository originali.
- Catalogo per ambito, tipologia e annualità, con dettagli nativi, prerequisiti, risorse correlate e URL condivisibili.
- Tema automatico, chiaro e scuro, navigazione adattiva, asset istituzionali approvati e Inter 4.1 locale.
- Generazione deterministica, validazione del catalogo, sitemap, politica robots configurabile e metadati Open Graph.

### Correzioni e consolidamento
- Terminatori LF per i sorgenti e chiusura delle risposte HTTP nei test 404.
- Nome accessibile stabile del menu, indicazione della lingua dei passaggi inglesi e centralizzazione dei colori fissi.
- Controlli di manutenzione estesi a riferimenti HTML, immagini responsive, URL CSS e configurazione del percorso base.
- Documentazione delle licenze e dei contenuti; ritratto con nota di provenienza nella pagina Informazioni e licenze.

### Compatibilità e limiti
- Nessuna dipendenza runtime esterna, account del portale o sistema di analytics. La preferenza del tema è memorizzata localmente quando consentito.
- I collegamenti e le funzionalità essenziali restano disponibili senza JavaScript; i filtri avanzati richiedono JavaScript.
- Biblioteca documentale rinviata. Prima versione ufficiale pubblicata il 10 dicembre 2026 ([release GitHub](https://github.com/micsalv/micsalv.github.io/releases/tag/V1.0.0)). Il registro di collaudo pre-release non è stato riesaminato in questo intervento.
