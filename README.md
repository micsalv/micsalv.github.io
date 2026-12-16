![SALVEMINI / LAB — Computer Science Education](publishing/banner.png)

# SALVEMINI / LAB

**Computer Science Education — Think → Solve → Create**

Portale didattico personale del Prof. Michele Salvemini, docente di Informatica presso il Liceo Scientifico – Scienze Applicate. Un ambiente dedicato alla comprensione, al problem solving e alla sperimentazione. Non è il sito istituzionale della scuola.

## Accesso e versione

- **Portale online:** [SALVEMINI / LAB](https://micsalv.github.io/).
- **Versione del portale:** [v1.1.2](https://github.com/micsalv/micsalv.github.io/releases/tag/v1.1.2) — rettifica editoriale. Candidato v1.1.3: allineamento dei metadati del catalogo, non ancora rilasciato.
- **Release:** [versioni ufficiali](https://github.com/micsalv/micsalv.github.io/releases); [versione precedente v1.0.0](https://github.com/micsalv/micsalv.github.io/releases/tag/V1.0.0), pubblicata il 10 dicembre 2026.
- Per lezioni, dispense e consegne delle classi del docente: [Google Classroom](https://classroom.google.com/).

## Risorse e metodo

Cinque pagine: Home, Laboratori, Didattica, Il progetto, Informazioni e licenze. Il catalogo riunisce dieci risorse interattive già ospitate nei repository originali: [SwappyBase](https://github.com/micsalv/convertitori-binari) e [escape room e flashcard](https://github.com/micsalv/didattica-informatica). Le attività sono organizzate per ambito, tipologia e annualità, con indicazioni sui prerequisiti; sono destinate all'esercitazione e al ripasso, non alla valutazione sommativa. SwappyBase comprende tre moduli di conversione. La biblioteca documentale sarà sviluppata progressivamente.

Il sito dispone di tema automatico, chiaro e scuro e navigazione adattiva. Il catalogo e i collegamenti essenziali restano disponibili senza JavaScript.

## Tecnologie e struttura

HTML, CSS e JavaScript senza dipendenze esterne a runtime; carattere Inter locale. Python 3.10+ (libreria standard) per generazione, validazione e server locale; Node.js facoltativo per i test della logica URL. Non sono richiesti servizi backend o account del portale.

- `docs/`: sito statico, pagine e asset; `docs/assets/data/catalog.json`: catalogo canonico.
- `tools/`: configurazione, template, generatore e validatore.
- `tests/`: controlli automatizzati preliminari.
- `licenses/`: ambiti delle licenze e attribuzioni; `publishing/`: asset di comunicazione.

## Anteprima e manutenzione

Dalla radice del repository:

```sh
python tools/validate-catalog.py
python tools/sync-site.py
python tools/sync-site.py --check
python -m unittest discover -s tests -v
python tools/serve.py
```

Aprire http://127.0.0.1:8000/. Per fermare il server, Ctrl+C. Su Windows usare `py` se `python` non è disponibile. Per i test URL, se Node.js è installato: `node --test tests/test_catalog_url.cjs`. Per registrare un'esecuzione di sviluppo con ambiente e riferimenti Git: `python tools/run-development-checks.py`.

Modificare il catalogo e i template, non i blocchi GENERATED. `--check` verifica senza scrivere. `ROBOTS_POLICY` in `tools/site-config.json` accetta `preview` (blocco della scansione del percorso) o `public` (scansione consentita e sitemap); la configurazione del portale è `public`. Il file robots.txt agisce alla radice dell'host, non è un controllo di accesso; un eventuale deployment in sottopercorso richiede coordinamento con la politica dell'host. La pubblicazione richiede autorizzazione distinta.

### Recupero del sincronizzatore

Se la validazione fallisce, nessun file viene modificato. Se la scrittura fallisce, il programma tenta il ripristino dei file già sostituiti. Se rimane `.sync-recovery`, non rieseguire la sincronizzazione: salvare una copia della cartella, consultare `manifest.txt`, ripristinare ogni file dal corrispondente `.bak` (rimuovere i file marcati NUOVO soltanto se creati dalla sincronizzazione), quindi rimuovere la cartella di recupero e gli eventuali temporanei dopo verifica. In caso di interruzione prima della creazione del manifesto, confrontare con l'ultima copia valida. Non è una transazione globale. Non eseguire sincronizzazioni concorrenti o modifiche ai file durante la sincronizzazione.

## Licenze e attribuzioni

[MIT](LICENSE) per il solo codice originale del portale (markup strutturale, CSS, JavaScript e Python); [ambito della licenza](licenses/scope.md). Contenuti editoriali originali: [CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/). Marchio e fotografia: diritti riservati. Inter: SIL OFL 1.1. Le applicazioni collegate e le risorse di terzi conservano le proprie condizioni. Vedere [attribuzioni](licenses/third-party-notices.md) e [CHANGELOG](CHANGELOG.md).
