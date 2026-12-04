# Inkling-2 Mini: benchmark di coding in locale

[English](REPORT.md) · **Italiano**

**Data:** 1 dicembre 2026

**Modello:** `Inkling-2-Mini-UD-Q4_K_XL.gguf`, servito da `llama-server` (llama.cpp) su `127.0.0.1:8080`.

**Hardware:** RTX 5060 Laptop con 8 GB di VRAM, 32 thread, 30 GB di RAM disponibile. Gli expert MoE dei layer 0–5 e 14–23 girano sulla CPU (`-ot ... =CPU`).

**Configurazione del server:** contesto di 32k (KV unificato, 4 slot), cache KV q8_0, temperatura 1.0, top-p 1.0.

**Durata:** circa 2 ore di generazione in totale. Le richieste di ogni suite girano 2 alla volta, salvo dove indicato.

## Sintesi

| Test | Risultato | Note |
|---|---|---|
| 1. Funzioni Python (20 problemi, test nascosti) | **19/20** al primo tentativo, **20/20** dopo una correzione | effort high, il default del modello |
| 2. Bug fixing (8 bug realistici) | **8/8** corretti, **8/8** cause spiegate correttamente | |
| 3. Feature su progetto multi-file | **11/11** test (4 esistenti + 7 nascosti) **al primo giro** | 3 file modificati, circa 9.4k token, 6,5 minuti |
| 4. Poliglotta (2 problemi × 4 linguaggi) | **5/8** perfetti al primo tentativo, **7/8** dopo una correzione | Bash è il punto debole |
| 5. Velocità | circa 26 tok/s in generazione, circa 165 tok/s in lettura del prompt | needle trovato anche a 29k token |

**In breve:** per un modello che gira su un portatile con 8 GB di VRAM, sul coding Python di livello medio è molto solido: algoritmi, edge case, bug classici e modifiche coerenti su più file. Gli errori sono pochi e li corregge quasi sempre quando riceve il traceback. Due limiti pratici:

- **Ragiona tanto.** Servono da 500 a 10.000 token di ragionamento per ogni risposta, che a 26 tok/s significano da 20 secondi a 6 minuti.
- **Debole sugli script Bash non banali.** Il dettaglio è nel test 4.

## 1. Funzioni Python e confronto tra livelli di effort

Il test usa 20 problemi con specifiche precise e test nascosti: edge case, eccezioni attese, vincoli di performance e divieti come "niente `eval`" o "niente modulo `csv`". Tutti i test nascosti sono stati prima validati con soluzioni di riferimento. Se un problema fallisce, il modello riceve il traceback e ha un secondo tentativo.

L'effort si imposta con `chat_template_kwargs.reasoning_effort` (none, low, medium o high; il default del template è 0.9, cioè high).

| Effort | pass@1 | Dopo la correzione | Token generati (totale) | Token per problema (mediana / massimo) | Tempo |
|---|---|---|---|---|---|
| none | **20/20** | 20/20 | 25,9k | 961 / 5437 | 13,6 min |
| low | **20/20** | 20/20 | **14,6k** | 723 / 1505 | **7,7 min** |
| medium | 18/20 | 20/20 | 26,8k | 871 / 2765 | 14 min |
| high | 19/20 | 20/20 | 40,0k | 1250 / 5553 | 21,3 min |

Fallimenti al primo tentativo, tutti corretti al secondo:

- **high, `semver_compare`:** ha messo `1.0.0-alpha` sopra `1.0.0-alpha.1`. Ha sbagliato la regola SemVer per cui, a parità di identificatori, vince quello con più identificatori.
- **medium, `longest_palindrome`:** su `"cbbd"` non trova `"bb"`, perché manca il caso del palindromo di lunghezza pari.
- **medium, `edit_distance`:** bug di logica nella programmazione dinamica.

Osservazioni:

- **L'effort non spegne il ragionamento.** Anche con `none` il modello ragiona sempre: nessuna risposta è uscita senza ragionamento, e la lunghezza mediana è circa il 75% di quella a high. L'impostazione modula la lunghezza, non la elimina.
- **Su problemi di questa difficoltà, più effort non porta più correttezza.** Con temperatura 1.0, un fallimento in più o in meno su 20 rientra nel rumore del sampling. Low è stato il più efficiente: stessa accuratezza, circa un terzo dei token e un terzo del tempo rispetto a high.
- **I problemi difficili fanno ragionare di più a qualunque effort.** Spendono più di 5k token: `semver_compare`, `calc` (parser senza `eval`), `business_days` (O(1)) e `csv_line`.

## 2. Bug fixing

Il modello riceve il codice con il bug e un test visibile che fallisce. La sua correzione viene poi verificata su test nascosti più ampi.

| Bug | Corretto | Causa identificata |
|---|---|---|
| Ricerca binaria off-by-one (`lo < hi`) | ✅ | ✅ (il controllo automatico per keyword l'aveva mancata; verificata a mano) |
| Default mutabile `tags=[]` | ✅ | ✅ |
| Race condition in asyncio (read, `await`, write) | ✅ | ✅ (ha mantenuto l'`await` simulato, come richiesto) |
| SQL injection / `O'Brien` | ✅ | ✅ (query parametrizzata) |
| Troncamento UTF-8 a metà carattere | ✅ | ✅ |
| Late binding nelle lambda in un ciclo | ✅ | ✅ |
| Divisione di un conto con i float (centesimi persi) | ✅ | ✅ |
| Generatore consumato due volte | ✅ | ✅ |

**Risultato: 8/8.** In totale 9,2k token e 4,9 minuti, cioè tra 450 e 2.300 token per bug. È stato il test più veloce: dato un traceback concreto, il modello è preciso e conciso.

## 3. Feature su un progetto multi-file

Il progetto di partenza è una CLI per gestire una todo list, in 3 moduli: `models`, `storage` e `cli`, con storage JSON e 4 test esistenti. Il modello doveva aggiungere 5 feature:

- tag ripetibili con deduplica;
- filtri `--tag` e `--status`;
- ordinamento `--sort due` con regole di tie-break;
- comando `remove` senza riuso degli id;
- comando `export --csv` con escaping corretto.

Doveva anche restare compatibile con i file JSON scritti dalle versioni precedenti.

**Risultato: 11/11 test passati al primo giro**, senza bisogno di correzioni. Il prompt era di 2,4k token e la risposta di 9,4k token, in 6,5 minuti. Ha modificato `models.py`, `storage.py` e `cli.py` rispettando l'architettura esistente. Il codice prodotto è in `results/t3_workdir_high/`.

## 4. Poliglotta

I problemi sono due, in 4 linguaggi:

- **leaderboard:** parsing con molti input malformati, massimo per nome, ordinamento a chiave multipla, interi a 64 bit;
- **brackets:** validazione delle parentesi con la posizione dell'errore.

| | Python | JavaScript | Rust | Bash |
|---|---|---|---|---|
| leaderboard | 9/9 | 6/9 → 9/9 | 0/9 → 9/9 | 6/9 → **2/9** ❌ |
| brackets | 8/8 | 8/8 | 8/8 | 8/8 |

Il formato è casi superati al primo tentativo → casi superati dopo la correzione.

- **Rust:** il primo tentativo non compilava perché mancava `use std::io::BufRead`. Con l'errore del compilatore l'ha corretto in 840 token. È l'errore tipico di un modello piccolo in Rust: logica giusta, import sbagliato.
- **JavaScript:** al primo tentativo ordinava in modo crescente invece che decrescente. Corretto al secondo.
- **Bash:** al primo tentativo non toglieva lo spazio iniziale nei nomi. Nella correzione ha esaurito il budget di 12k token mentre ragionava ancora (`finish=length`), e lo script estratto era peggiore del primo. È l'unico caso del benchmark in cui il ragionamento lungo ha fatto danni.

In totale 61k token e circa 35 minuti. Questa suite è la più costosa: il modello ragiona molto sui linguaggi meno comodi, con 8–20k token per lo script Bash.

## 5. Velocità

Le misure sono fatte con una richiesta alla volta e la cache del prompt disattivata.

| Prompt | Lettura del prompt | Generazione | Tempo prima della risposta |
|---|---|---|---|
| 1,2k token | 170 tok/s | 25,9 tok/s | circa 7 s |
| 9,6k token | 169 tok/s | 24,7 tok/s | circa 57 s |
| 28,8k token | 162 tok/s | 23,4 tok/s | circa 178 s |

- **Generazione lunga** (1.500 token, contesto corto): 26,5 tok/s, stabile.
- **Richieste in parallelo:** con 2 richieste, 17,3 tok/s ciascuna, cioè **34 tok/s in totale**; con 4 richieste, 11 tok/s ciascuna, cioè **43,5 tok/s in totale**.
- **Recupero da contesto lungo (needle):** la costante nascosta in un file di codice sintetico è stata trovata correttamente a 1,2k, 9,6k e 28,8k token. Serve però un budget di token sufficiente: con `max_tokens=64` tutto finisce nel ragionamento e la risposta esce vuota.

La lettura del prompt è il collo di bottiglia per l'uso agentico. Con circa 30k token di contesto servono 3 minuti prima che inizi la risposta, se la cache del prompt non aiuta. In una sessione agentica normale la cache di llama.cpp riusa il prefisso, quindi conta soprattutto il primo turno.

## Consigli pratici

1. **Usa `reasoning_effort: "low"` come default per il coding.** In questi test ha avuto la stessa accuratezza di high con circa un terzo dei token.
2. **Dai sempre un `max_tokens` ampio** (almeno 8–16k). Le risposte troncate durante il ragionamento sono il principale modo in cui fallisce.
3. **Fai iterare il modello con i test e il compilatore.** Al primo tentativo sbaglia dettagli (import in Rust, verso dell'ordinamento), ma con l'output dell'errore li corregge quasi sempre in pochi token.
4. **Evita di affidargli Bash complesso**, o chiedigli di usare `awk` o Python.
5. **Con più richieste in parallelo** il throughput complessivo sale fino a circa 43 tok/s con 4 slot. È utile per i batch, non per la latenza della singola richiesta.

## Limiti di questo benchmark

- Un solo campione per problema e per effort, con temperatura 1.0: differenze di 1–2 problemi tra un effort e l'altro **non sono significative**.
- Le difficoltà sono "medie": problemi da colloquio tecnico avanzato e bug classici. Non ci sono task agentici con tool calling né repository grandi.
- Il punteggio delle spiegazioni nel test 2 è stato ricontrollato a mano solo dove il controllo automatico per keyword dava esito negativo.

## Struttura della cartella

```
harness/      client (llm.py) e runner dei test (run_t1.py … run_t5_needle.py)
suites/       problemi, test nascosti, soluzioni di riferimento, progetto todo
results/      JSON di sintesi, log, transcript completi (ragionamento incluso), workdir del test 3
run_all.sh    riesegue l'intera pipeline
```

Per rieseguire un singolo test, per esempio: `python3 harness/run_t1.py low --jobs 2`.
