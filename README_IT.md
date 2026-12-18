# Inkling-2 Mini: un benchmark di coding da far girare in locale

[English](README.md) · **Italiano**

Questo repository contiene una piccola suite di test di programmazione per LLM che girano in locale. L'ho scritta per mettere alla prova Inkling-2 Mini sul mio portatile (RTX 5060 Laptop da 8 GB di VRAM) e la pubblico perché chiunque possa rifare la prova sul proprio hardware, o con un altro modello.

Ogni risposta del modello viene **eseguita e verificata con test automatici che il modello non vede**. Se fallisce, riceve l'errore (traceback, output del compilatore o dei test) e ha un secondo tentativo.

Il racconto completo e i commenti sui risultati sono nell'[articolo sul blog](https://entangledev.com/it/blog/inkling-2-mini-local-coding/); il resoconto tecnico è in [REPORT_IT.md](REPORT_IT.md). Ho fatto girare lo stesso benchmark anche su [Basalt](https://github.com/jesdga95/basalt), un motore più recente per le GPU NVIDIA Blackwell: il confronto con llama.cpp è in [REPORT_INKLING_BASALT_IT.md](REPORT_INKLING_BASALT_IT.md).

## Cosa misura

| Test | Contenuto | Runner |
|---|---|---|
| 1. Funzioni | 20 funzioni Python con specifiche precise, casi limite e vincoli di performance | `harness/run_t1.py` |
| 2. Bug fixing | 8 bug realistici: off-by-one, race condition in asyncio, SQL injection, UTF-8, ecc. | `harness/run_t2.py` |
| 3. Multi-file | 5 feature da aggiungere a una piccola CLI in 3 moduli, senza rompere i test esistenti | `harness/run_t3.py` |
| 4. Poliglotta | 2 problemi in Python, JavaScript, Rust e Bash | `harness/run_t4.py` |
| 5. Velocità | lettura del prompt (1k, 10k, 29k token), generazione, richieste in parallelo, recupero da contesto lungo | `harness/run_t5_perf.py`, `harness/run_t5_needle.py` |

## Requisiti

- **Python 3.10+** e **pytest** (`pip install pytest`). L'harness usa solo la libreria standard.
- **Node.js 18+**, **rustc** (Rust stable) e **Bash 5**, solo per il test 4.
- **Un server compatibile con le API OpenAI** su cui gira il modello. Io ho usato `llama-server` di [llama.cpp](https://github.com/ggml-org/llama.cpp); funzionano anche Ollama, LM Studio e vLLM (vedi sotto).

Nessuna chiamata a servizi esterni: tutto resta sulla tua macchina.

## 1. Avvia il server

Questa è la configurazione che ho usato, con il modello quantizzato `UD-Q4_K_XL`:

```bash
llama-server \
  -m /percorso/Inkling-2-Mini-UD-Q4_K_XL.gguf \
  -ngl 99 \
  -ot 'blk\.(0|1|2|3|4|5|14|15|16|17|18|19|20|21|22|23)\.ffn_.*_exps\.=CPU' \
  --no-op-offload \
  -c 32768 -fa on \
  --cache-type-k q8_0 --cache-type-v q8_0 \
  --temp 1.0 --top-p 1.0 --top-k 0 --min-p 0.0 \
  --host 127.0.0.1 --port 8080
```

Cosa fanno le opzioni principali:

- **`-ngl 99`** carica tutti i layer sulla GPU…
- **`-ot '...=CPU'`** …tranne gli expert MoE dei layer elencati, che restano in RAM e girano sulla CPU. È l'opzione da adattare alla tua scheda video. I layer 6–17 formano un loop che viene eseguito 3 volte per ogni token (lo si vede nelle chiavi `inkling2_loop.loop.*` dei metadati GGUF), quindi i loro expert sono quelli che conviene di più tenere sulla GPU: l'elenco tiene sulla GPU i layer 6–13 e sposta sulla CPU il resto degli expert. **Con più VRAM togli layer dall'elenco**, cominciando dalla coda del loop (14–17); **se ricevi errori di memoria esaurita aggiungine**. Il file del modello pesa 17,6 GB: con una GPU da 24 GB dovrebbe entrare per intero insieme al contesto, e puoi togliere l'opzione. Con meno VRAM ti serve abbastanza RAM per la parte che resta sulla CPU (io ho 32 GB).
- **`--no-op-offload`** evita che llama.cpp copi sulla GPU i pesi degli expert rimasti sulla CPU per elaborare il prompt. Con questo modello è indispensabile: senza, il loop srotolato porta il buffer di calcolo a circa 6,9 GB e la scheda da 8 GB esaurisce la memoria.
- **`-c 32768`** imposta il contesto a 32k token. Il test 3 e il test di velocità arrivano a circa 29k token, quindi non scendere sotto.
- **`--cache-type-k/v q8_0`** quantizza la cache KV a 8 bit, dimezzando la memoria richiesta dal contesto con un impatto trascurabile sulla qualità.
- **`--temp 1.0 --top-p 1.0 ...`** sono i parametri di campionamento indicati nei metadati GGUF del modello. Con temperatura 1.0 i risultati variano da un run all'altro: tienine conto quando confronti i numeri.

Il server di default apre 4 slot con la cache KV condivisa. L'harness invia 2 richieste alla volta.

Verifica che risponda:

```bash
curl -s http://127.0.0.1:8080/v1/models
```

## 2. Lancia i test

Tutto in sequenza (circa **2 ore** sul mio hardware):

```bash
./run_all.sh
```

Oppure un test alla volta:

```bash
python3 harness/run_t1.py high --jobs 2   # funzioni, con effort high e 2 richieste in parallelo
python3 harness/run_t2.py high            # bug fixing
python3 harness/run_t3.py high            # feature multi-file
python3 harness/run_t4.py high            # poliglotta
python3 harness/run_t5_perf.py            # velocità (lancialo con il server scarico)
python3 harness/run_t5_needle.py          # recupero da contesto lungo
python3 harness/summary.py                # tabella riassuntiva dei risultati
```

Il primo argomento è il **livello di ragionamento** (`none`, `low`, `medium` o `high`). Inkling-2 Mini lo legge dal suo chat template tramite `chat_template_kwargs.reasoning_effort`; il default del modello è `high`.

`run_all.sh` esegue i test 1–4 con effort `high`, poi ripete il test 1 con `none`, `low` e `medium` per confrontarli, e infine i test di velocità. Si regola con variabili d'ambiente:

| Variabile | Default | Significato |
|---|---|---|
| `LLM_BASE_URL` | `http://127.0.0.1:8080/v1` | indirizzo del server, incluso `/v1` |
| `LLM_MODEL` | (nessuno) | nome del modello; serve con Ollama, LM Studio e vLLM |
| `LLM_API_KEY` | (nessuno) | token, se il server lo richiede |
| `LLM_EFFORT` | `high` | effort per i test 1–4; `off` per non inviarlo affatto |
| `SWEEP` | `none low medium` | effort aggiuntivi per il test 1; stringa vuota per saltarli |
| `RESULTS_DIR` | `./results` | cartella dei risultati |
| `SKIP_PERF` | `0` | `1` per saltare i test di velocità |

Per esempio, per provare solo l'effort `low` senza sweep e senza test di velocità, in una cartella a parte:

```bash
LLM_EFFORT=low SWEEP= SKIP_PERF=1 RESULTS_DIR=results-low ./run_all.sh
```

### Con un altro modello o un altro server

Il parametro `reasoning_effort` è specifico del template di Inkling: con altri modelli può essere ignorato o causare un errore. Usa `LLM_EFFORT=off`:

```bash
# Ollama
LLM_BASE_URL=http://localhost:11434/v1 LLM_MODEL=nome-modello LLM_EFFORT=off RESULTS_DIR=results-nome-modello ./run_all.sh

# LM Studio
LLM_BASE_URL=http://localhost:1234/v1 LLM_MODEL=nome-modello LLM_EFFORT=off RESULTS_DIR=results-nome-modello ./run_all.sh
```

Con server diversi da llama.cpp i test 1–4 funzionano allo stesso modo. Il test di velocità, invece, è preciso solo con llama.cpp: gli altri server non restituiscono i tempi separati di lettura e generazione, quindi la velocità viene stimata dal tempo totale.

### Con Basalt

[Basalt](https://github.com/jesdga95/basalt) legge `chat_template_kwargs.reasoning_effort` e restituisce i `timings` nello stesso formato di llama.cpp, quindi l'harness funziona senza modifiche e il test di velocità è preciso. Due cose da sapere:

- **Memoria:** tiene gli expert che non stanno sulla GPU in RAM bloccata (page-locked). Con 8 GB di VRAM, Inkling-2 Mini ha bisogno di circa 19–20 GB di RAM libera; con meno, l'OOM killer del kernel lo ferma.
- **Test di velocità:** Basalt ignora `cache_prompt: false`, quindi avvia il server con `--prompt-cache 0` prima di lanciare `run_t5_perf.py`.

La configurazione che ho usato, e come allinearlo al comportamento di llama.cpp (`answer-room 0`, `thinking-loop-tokens 0`), sono in [REPORT_INKLING_BASALT_IT.md](REPORT_INKLING_BASALT_IT.md).

## 3. Leggi i risultati

```bash
python3 harness/summary.py
```

Nella cartella dei risultati trovi:

- **`t1_<effort>.json` … `t5_*.json`:** le sintesi di ogni test;
- **`*.log`:** l'avanzamento, riga per riga;
- **`transcripts/`:** una risposta per file, con il **ragionamento completo del modello**, il codice estratto, l'errore e i tempi. È la parte più interessante da sfogliare;
- **`t3_workdir_<effort>/`:** il progetto del test 3 così come l'ha modificato il modello.

La cartella `results/` di questo repository contiene i miei risultati, utili come termine di paragone:

```
1. Functions [high]    19/20 first try, 20/20 after repair
1. Functions [low]     20/20 first try, 20/20 after repair
2. Bug fixing [high]   8/8 fixed
3. Multi-file [high]   11/11 round 1
4. Polyglot [high]     5/8 first try, 7/8 after repair
5. Speed               ~26 tok/s generazione, ~165 tok/s lettura del prompt (RTX 5060 Laptop 8 GB)
```

Gli stessi test su Basalt sono in `results-basalt/` (e in `results-basalt-nospec/` il test di velocità con il drafting spento): circa 50 tok/s in generazione e circa 1.550 tok/s in lettura del prompt, sullo stesso portatile.

In `results-basalt-answerroom/` il test 4 è ripetuto due volte con `answer-room` di Basalt al valore di default (nella prova principale era spento, per allinearlo a llama.cpp): le risposte in Bash non vengono più troncate. I dettagli sono nel suo `NOTES.md`, la configurazione in `basalt_config_answerroom.json`.

Se lo rifai, mi farebbe piacere sapere come va sul tuo hardware.

## Come sono fatti i test

- **I test nascosti sono verificati.** Per i test 1–4 esiste una soluzione di riferimento che li supera tutti, così un fallimento è colpa del modello e non del test. Puoi controllarlo tu:
  ```bash
  python3 harness/run_t1.py --validate
  python3 harness/run_t3.py ref --reference suites/t3_reference.md
  ```
- **Scritti con l'aiuto di un LLM.** Problemi, test e soluzioni di riferimento sono stati preparati con l'aiuto di un LLM, poi verificati uno per uno. Esercizi scritti da un modello possono somigliare a quelli su cui i modelli si addestrano, quindi potrebbero essere un po' più facili del previsto.
- **Un solo campione per problema.** Con temperatura 1.0, differenze di 1–2 problemi tra due run non sono significative. Per numeri più solidi, ripeti i run con `RESULTS_DIR` diversi.
- **La correttezza delle spiegazioni** nel test 2 è stimata cercando parole chiave nel testo (campo `expl_kw`). È un controllo grossolano: io l'ho verificata a mano.
- **Il codice generato viene eseguito sulla tua macchina** (in file temporanei, con un timeout). Sono programmi brevi che leggono stdin e scrivono stdout, ma resta codice scritto da un modello: se ti preoccupa, lancia l'harness in un container o in una VM.

### Una nota sulla contaminazione

Ho scritto questi problemi apposta, quindi Inkling-2 Mini non può averli visti in addestramento. Ora però sono pubblici, e i modelli futuri potrebbero trovarli nei propri dati. Se usi questa suite per valutare un modello uscito dopo dicembre 2026, tienilo presente, o modifica i problemi.

## Struttura

```
harness/
  llm.py              client per il server (configurazione via variabili d'ambiente)
  run_t1.py … run_t5_needle.py   un runner per test
  summary.py          tabella riassuntiva
suites/
  t1_functions.py     problemi e test nascosti del test 1
  t1_reference.py     soluzioni di riferimento del test 1
  t2_bugs.py          bug, test visibili e nascosti del test 2
  t3_project/         il progetto di partenza del test 3
  t3_request.md       la richiesta di feature
  t3_hidden_tests.py  i test nascosti del test 3
  t3_reference.md     una soluzione di riferimento del test 3
  t4_polyglot.py      problemi, input e soluzioni di riferimento del test 4
results/              i miei risultati (llama.cpp)
results-basalt/       i miei risultati su Basalt
results-basalt-nospec/   test di velocità su Basalt con il drafting spento
results-basalt-answerroom/   test 4 su Basalt con answer-room al valore di default (2 run)
run_all.sh            l'intera pipeline
README.md / README_IT.md   questo file (inglese / italiano)
REPORT.md / REPORT_IT.md   il resoconto tecnico dei miei risultati (inglese / italiano)
REPORT_INKLING_BASALT.md / REPORT_INKLING_BASALT_IT.md   Basalt contro llama.cpp (inglese / italiano)
```

## Licenza

MIT, vedi [LICENSE](LICENSE).
