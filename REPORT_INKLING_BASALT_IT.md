# Inkling-2 Mini su Basalt: stesso benchmark, motore diverso

[English](REPORT_INKLING_BASALT.md) · **Italiano**

**Data:** 9 dicembre 2026

**Modello:** `Inkling-2-Mini-NVFP4-MX8.basalt` (19,6 GB, da [jesdga/Inkling-2-Mini-Basalt](https://huggingface.co/jesdga/Inkling-2-Mini-Basalt), SHA-256 verificato), servito da [Basalt](https://github.com/jesdga95/basalt) v0.7.2 su `127.0.0.1:8080`.

**Hardware:** lo stesso portatile di [REPORT_IT.md](REPORT_IT.md): RTX 5060 Laptop con 8 GB di VRAM, 32 thread, 30 GB di RAM.

**Confronto con:** la prova con llama.cpp di [REPORT_IT.md](REPORT_IT.md) (`Inkling-2-Mini-UD-Q4_K_XL.gguf`, 1 dicembre). Stesso harness, stessi problemi, stessi test nascosti. I risultati di Basalt sono in `results-basalt/`; il test di velocità con il drafting spento è in `results-basalt-nospec/`.

**Durata:** circa 1 ora per i test 1–4 e il confronto tra livelli di effort, contro circa 1 ora e 45 minuti con llama.cpp.

## Sintesi

| Test | llama.cpp | Basalt |
|---|---|---|
| 1. Funzioni Python, effort high | 19/20 al primo tentativo, 20/20 dopo la correzione, 21,3 min | **20/20** al primo tentativo, 20/20 dopo la correzione, **11,6 min** |
| 2. Bug fixing | 8/8 corretti, 4,9 min | 8/8 corretti, **3,7 min** |
| 3. Feature su progetto multi-file | 11/11 al primo giro, 6,5 min | 11/11 al primo giro, **3,0 min** |
| 4. Poliglotta | 5/8 al primo tentativo, 7/8 dopo la correzione, 34,5 min | **7/8** al primo tentativo, 7/8 dopo la correzione, **18,6 min** |
| 5. Velocità di generazione (una richiesta) | 26,5 tok/s | **50,5 tok/s** (45 con il drafting spento) |
| 5. Lettura del prompt (28,8k token) | 162 tok/s, circa 3 minuti prima della risposta | **1.546 tok/s, circa 19 secondi** |
| 5. Needle a 1,2k, 9,6k e 28,8k token | trovato | trovato |

**In breve:** sullo stesso portatile Basalt fa girare Inkling-2 Mini **circa due volte più veloce in generazione** e **circa 9 volte più veloce nella lettura del prompt**, con risultati della stessa qualità. L'intero benchmark ha richiesto poco più della metà del tempo. Il prezzo è la memoria: Basalt tiene gli expert che non stanno sulla GPU in **RAM bloccata** (page-locked), circa 15 GB che il sistema non può recuperare. Al primo avvio, con i browser aperti, la memoria è finita e l'OOM killer del kernel l'ha fermato (dettagli più sotto).

Le differenze di accuratezza tra le due prove (per esempio 19/20 contro 20/20) rientrano nel rumore del sampling: un solo campione per problema con temperatura 1.0. Non vanno lette come un motore "più intelligente" dell'altro.

## Configurazione

Ho impostato Basalt in modo da avvicinarmi il più possibile alla prova con llama.cpp:

```json
{
  "version": 2,
  "models": [
    {
      "model": "../models/basalt/Inkling-2-Mini-NVFP4-MX8.basalt",
      "max-context": 32768,
      "kv": "int8",
      "max-running": 4,
      "temperature": 1.0,
      "top-p": 1.0,
      "top-k": 0,
      "min-p": 0.0,
      "answer-room": 0,
      "thinking-loop-tokens": 0
    }
  ],
  "server": { "host": "127.0.0.1", "port": 8080 }
}
```

L'avvio è `bin/basalt serve --config basalt_config.json --python venv/bin/python`, con la release precompilata per Linux (runtime CUDA 13.1, driver 595, compute capability 12.0).

- **Contesto di 32k, cache KV a 8 bit, 4 slot, temperatura 1.0 e top-p 1.0:** come con llama.cpp.
- **`answer-room 0`:** di default Basalt limita il ragionamento in modo da lasciare libero per la risposta un quarto di `max_tokens`. llama.cpp non fa niente del genere, quindi l'ho disattivato.
- **`thinking-loop-tokens 0`:** di default Basalt chiude il ragionamento quando lo stesso token si ripete 256 volte di fila. Disattivato per lo stesso motivo.
- **Drafting:** lasciato attivo, come da default di Basalt. Il pack contiene un piccolo modello di bozza (DSpark) che propone diversi token alla volta, poi verificati dal modello principale. L'output segue la distribuzione del modello principale; cambia solo la velocità. Il test di velocità l'ho ripetuto anche con il drafting spento (`--spec 1`).
- **Cache del prompt:** Basalt ignora il `cache_prompt: false` di llama.cpp, quindi il test di velocità è girato su un server avviato con `--prompt-cache 0`. I test 1–4 sono girati con la cache attiva, come su llama.cpp.
- **Effort:** Basalt legge `chat_template_kwargs.reasoning_effort` come llama.cpp, quindi l'harness non ha avuto bisogno di modifiche. Ho verificato che l'effort venga davvero applicato: il prompt cambia di 2 token tra `none` e `high`, e cambia anche la lunghezza del ragionamento.

**Cosa è diverso e non si può allineare:**

- **I pesi.** Il pack di Basalt conserva bit per bit gli expert della release ufficiale (NVFP4 nei layer 0–19, MXFP8 nei layer 20–23) e salva l'attention e le altre proiezioni in Q8_0. Anche il GGUF di Unsloth usa NVFP4 per gli expert dei layer 0–19, ma Q8_0 per quelli dei layer 20–23 e una sua quantizzazione per il resto. I due file sono vicini, non identici.
- **La posizione degli expert.** In llama.cpp ho scelto a mano quali layer restano sulla GPU (`-ot`). Basalt decide da solo, expert per expert (vedi sotto).

## Memoria: dove va il modello

È la differenza più importante tra i due motori, e il motivo per cui il primo avvio è fallito.

| | llama.cpp | Basalt |
|---|---|---|
| Expert sulla GPU | quelli dei layer 6–13, circa 4,6 GB | 107 su 3.072 all'avvio, più circa 380 copie riportate sulla GPU durante il servizio, circa 3 GB in tutto |
| Expert sulla CPU | letti dal file con `mmap`: il sistema può recuperare quella memoria | **copiati in RAM bloccata: 14–15 GB** che il sistema non può recuperare |
| Altra RAM bloccata | nessuna | checkpoint delle conversazioni, circa 3 GB (`--prompt-cache`, 6 per conversazione di default) |
| VRAM usata | circa 7,3 GB | circa 6,7 GB, con 1 GB lasciato libero di proposito |

Su 8 GB di VRAM Basalt riserva molto per sé: circa 3,2 GB per i suoi buffer e il margine di sicurezza, più 1 GB di staging per la lettura dei prompt. Per questo tiene sulla GPU molti meno expert di llama.cpp. Per compensare sceglie **quali** tenerci: i più usati, in base a un profilo di routing fornito con il modello e aggiornato mentre serve le richieste. Il log del server mostra che **circa il 50% delle ricerche di expert** ha trovato l'expert già sulla GPU, anche se lì ce n'è solo circa il 15%.

**L'OOM.** Il primo avvio è avvenuto con Brave, Edge e l'app di Claude aperti, che lasciavano circa 12 GB di RAM disponibile. Basalt ha provato a bloccare 14,1 GB di expert e l'OOM killer del kernel l'ha fermato (`Out of memory: Killed process (basalt) ... shmem-rss:14662080kB`). Basalt ha una protezione per la RAM (`--ram-reserve-mib`, 2 GB di default), ma non ha evitato il problema. Con i browser chiusi (25,6 GB disponibili) l'avvio è andato bene, e durante il benchmark la RAM disponibile è rimasta tra 4,5 e 6 GB. Per precauzione, uno script fermava Basalt se la RAM disponibile scendeva sotto i 3 GB; non è mai dovuto intervenire.

**In pratica:** con 8 GB di VRAM, per questo modello Basalt ha bisogno di **circa 19–20 GB di RAM libera**, molto più di llama.cpp, che con `mmap` è molto più tollerante. Su una macchina da 32 GB funziona, ma non insieme a un paio di browser.

## 1. Funzioni Python e confronto tra livelli di effort

Stessi 20 problemi, stessi test nascosti, 2 richieste alla volta.

| Effort | Motore | pass@1 | Dopo la correzione | Token generati | Token per problema (mediana / massimo) | Tempo |
|---|---|---|---|---|---|---|
| none | llama.cpp | 20/20 | 20/20 | 25,9k | 923 / 5.437 | 13,7 min |
| none | Basalt | 19/20 | 20/20 | 29,6k | 765 / 5.204 | **10,2 min** |
| low | llama.cpp | 20/20 | 20/20 | 14,6k | 710 / 1.505 | 7,7 min |
| low | Basalt | 18/20 | 20/20 | 17,3k | 632 / 1.706 | **5,9 min** |
| medium | llama.cpp | 18/20 | 20/20 | 26,8k | 850 / 2.765 | 14,0 min |
| medium | Basalt | 19/20 | 20/20 | 27,7k | 927 / 5.994 | **9,1 min** |
| high | llama.cpp | 19/20 | 20/20 | 40,0k | 1.227 / 5.553 | 21,3 min |
| high | Basalt | **20/20** | 20/20 | 35,5k | 1.262 / 5.649 | **11,6 min** |

Fallimenti al primo tentativo su Basalt, tutti corretti al secondo e tutti errori di logica (nessuna risposta troncata):

- **none, `semver_compare`:** la funzione di parsing restituiva quattro valori dove il chiamante se ne aspettava due (`ValueError: too many values to unpack`).
- **low, `flatten_dict`:** `flatten({})` non restituiva `{}`.
- **low, `spiral`:** ordine sbagliato su una matrice 3×3.
- **medium, `flatten_dict`:** lo stesso caso limite del dizionario vuoto visto con low.

Osservazioni:

- **La classifica tra i livelli di effort si è invertita.** Su llama.cpp low era, insieme a none, l'unico livello con 20/20, e high aveva un fallimento. Su Basalt high ha fatto 20/20 e low ha avuto due fallimenti. È proprio il rumore di cui avverte [REPORT_IT.md](REPORT_IT.md): 1–2 problemi su 20 con temperatura 1.0 non sono significativi. Considerando entrambe le prove, l'accuratezza è equivalente a ogni livello.
- **Il costo in token è coerente tra i due motori.** Low resta di gran lunga il livello più economico: 17,3k token contro 35,5k a high, circa la metà. Il consiglio di partire da `low` regge, per il costo più che per l'accuratezza.
- **Anche qui `none` spende più token di `low`:** 29,6k contro 17,3k. Su llama.cpp erano 25,9k contro 14,6k. Ripetuto su un secondo motore con pesi diversi, non sembra più il caso di una singola prova. Con `none` il modello ragiona comunque, e a quanto pare in modo meno efficiente che con `low`.
- **Gli stessi problemi fanno ragionare a lungo su entrambi i motori:** `calc`, `semver_compare`, `csv_line` e `business_days` superano i 3–5k token in tutti e due i casi.

## 2. Bug fixing

| Bug | Corretto | Causa identificata |
|---|---|---|
| Ricerca binaria off-by-one (`lo < hi`) | ✅ | ✅ |
| Default mutabile `tags=[]` | ✅ | ✅ |
| Race condition in asyncio (read, `await`, write) | ✅ | ✅ |
| SQL injection / `O'Brien` | ✅ | ✅ |
| Troncamento UTF-8 a metà carattere | ✅ | ✅ |
| Late binding nelle lambda in un ciclo | ✅ | ✅ |
| Divisione di un conto con i float (centesimi persi) | ✅ | ✅ |
| Generatore consumato due volte | ✅ | ✅ |

**Risultato: 8/8**, con 10,2k token in 3,7 minuti (llama.cpp: 9,2k token in 4,9 minuti). Questa volta il controllo automatico per keyword ha riconosciuto tutte e 8 le spiegazioni; su llama.cpp gli era sfuggita quella della ricerca binaria, che avevo poi verificato a mano.

## 3. Feature su un progetto multi-file

**Risultato: 11/11 test passati al primo giro**, come su llama.cpp. Ha modificato `models.py`, `storage.py` e `cli.py`, con un prompt di 2,4k token e una risposta di 10,7k token. Ci ha messo **3,0 minuti** contro 6,5: come richiesta singola con un ragionamento lungo, circa 59 tok/s contro 24. Il codice prodotto è in `results-basalt/t3_workdir_high/`.

## 4. Poliglotta

| | Python | JavaScript | Rust | Bash |
|---|---|---|---|---|
| leaderboard, llama.cpp | 9/9 | 6/9 → 9/9 | 0/9 → 9/9 | 6/9 → 2/9 ❌ |
| leaderboard, Basalt | 9/9 | **9/9** | **9/9** | 2/9 → 2/9 ❌ |
| brackets, entrambi i motori | 8/8 | 8/8 | 8/8 | 8/8 |

Il formato è casi superati al primo tentativo → casi superati dopo la correzione.

- **JavaScript e Rust giusti al primo tentativo**, mentre su llama.cpp avevano avuto bisogno di una correzione (verso dell'ordinamento e un import mancante). Con un solo campione può benissimo essere fortuna, ma è da qui che viene il 7/8 al primo tentativo.
- **Bash ha fallito nello stesso modo, solo peggio.** Entrambi i tentativi hanno esaurito tutto il budget di 12.000 token mentre ancora ragionavano (`finish=length`) e non hanno mai scritto lo script. Da qui il 2/9: sono i casi in cui un output vuoto è per caso quello giusto. Non era un loop: il ragionamento passava in rassegna casi limite e modi di togliere gli spazi in Bash, circa 40.000 caratteri per tentativo. Su llama.cpp lo stesso problema aveva prodotto uno script al primo tentativo e aveva sforato il limite durante la correzione.
- 52,3k token in 18,6 minuti, contro 61,4k in 34,5 minuti.

Sono le uniche 2 risposte troncate su 102 (llama.cpp: 1 su 103), e sono sullo stesso problema. Lo script leaderboard in Bash è il punto debole di questo modello, qualunque sia il motore.

## 5. Velocità

Misure fatte con una richiesta alla volta e la cache del prompt disattivata (`--prompt-cache 0`), con il drafting attivo (il default di Basalt) e spento (`--spec 1`).

| Prompt | llama.cpp: prompt / generazione | Basalt, drafting attivo: prompt / generazione | Basalt, drafting spento: prompt / generazione |
|---|---|---|---|
| 1,2k token | 170 / 25,9 tok/s | 660 / 40,5 tok/s | 721 / 40,2 tok/s |
| 9,6k token | 169 / 24,7 tok/s | 1.479 / 48,5 tok/s | 1.595 / 38,4 tok/s |
| 28,8k token | 162 / 23,4 tok/s | 1.546 / 47,1 tok/s | 1.641 / 40,2 tok/s |

Tempo prima che inizi la risposta con un prompt di 28,8k token: **circa 3 minuti su llama.cpp, circa 19 secondi su Basalt.**

| | llama.cpp | Basalt, drafting attivo | Basalt, drafting spento |
|---|---|---|---|
| Generazione lunga (1.500 token, contesto corto) | 26,5 tok/s | **50,5 tok/s** | 44,9 tok/s |
| 2 richieste in parallelo, in totale | 34,2 tok/s | 49,8 tok/s | **56,6 tok/s** |
| 4 richieste in parallelo, in totale | 43,5 tok/s | 56,7 tok/s | **59,2 tok/s** |
| Needle a 1,2k / 9,6k / 28,8k token | trovato | trovato | (non eseguito) |

- **Gran parte del guadagno viene dal motore, non dal drafting.** Con il drafting spento Basalt genera comunque 45 tok/s, 1,7 volte llama.cpp. Il drafting aggiunge circa il 12% con una richiesta sola, con il 64% delle bozze accettate (mediana sul benchmark).
- **Con più richieste in parallelo il drafting non aiuta.** Con 2–4 richieste contemporanee Basalt è più veloce con il drafting spento: la GPU è già occupata da più sequenze, e verificare le bozze toglie tempo.
- **La lettura del prompt è il guadagno più grande.** Basalt legge i prompt a blocchi sui tensor core e porta sulla GPU gli expert necessari per ogni blocco, quindi anche con circa l'85% degli expert in RAM legge 1.500–1.600 tok/s. E la velocità sale con la lunghezza del prompt, al contrario di llama.cpp. Per l'uso agentico, dove prompt di decine di migliaia di token sono normali, è questa la differenza che conta.
- **Durante il benchmark** (2 richieste alla volta, ragionamenti lunghi) la velocità mediana di generazione per richiesta è stata di 25,8 tok/s su Basalt contro 16,3 su llama.cpp.

I numeri della documentazione di Basalt (circa 350 tok/s su una RTX 5090) presuppongono una scheda che contiene tutti gli expert. Qui circa l'85% degli expert sta sulla CPU, quindi il limite lo fissano la CPU e la banda della memoria.

## Consigli pratici

1. **Se hai la RAM, Basalt è nettamente più veloce** per questo modello su una GPU Blackwell da 8 GB: circa 2 volte in generazione, circa 9 volte nella lettura del prompt. Controlla prima la RAM libera: per questo modello ne servono circa 19–20 GB disponibili, molto più che con llama.cpp.
2. **Chiudi i browser, o proteggi il sistema.** La RAM bloccata di Basalt non si può recuperare: se non c'è posto, interviene l'OOM killer. Un watchdog che ferma Basalt sotto una soglia di RAM disponibile non costa niente.
3. **Regola `answer-room` e `thinking-loop-tokens` in base allo scopo.** Per un confronto alla pari con llama.cpp li ho disattivati. Per l'uso quotidiano i default hanno senso: evitano proprio il fallimento visto sul problema in Bash, dove il modello esaurisce i token mentre ancora ragiona.
4. **Spegni il drafting (`--spec 1`) quando fai girare più richieste insieme.** Tienilo attivo per una sessione interattiva singola.
5. **Tutto quello che [REPORT_IT.md](REPORT_IT.md) dice sul modello vale ancora:** `low` come effort di default, un `max_tokens` ampio, un ciclo di correzione con l'output dell'errore, e niente Bash complesso.

## Limiti di questo confronto

- Un solo campione per problema e per effort, con temperatura 1.0: differenze di 1–2 problemi tra i due motori **non sono significative**.
- **Pesi diversi**: il pack ufficiale NVFP4/MXFP8 per Basalt, il GGUF di Unsloth per llama.cpp. Un'eventuale differenza di accuratezza potrebbe venire dai pesi o dal motore.
- **Una sola macchina**: una GPU da 8 GB con quasi tutti gli expert in RAM è proprio lo scenario per cui Basalt è pensato, ma il suo vantaggio dipende molto da CPU, banda della RAM e quantità di VRAM.
- Basalt è giovane (v0.7.2, rilasciata l'8 dicembre 2026) e cambia in fretta: i numeri si riferiscono a questa versione.

## Struttura della cartella

```
results-basalt/          JSON di sintesi, log, transcript (ragionamento incluso), workdir del test 3, test di velocità e needle
results-basalt-nospec/   test di velocità con il drafting spento (--spec 1)
```

Per rifare la prova su Basalt: avvia il server con la configurazione qui sopra, poi `SKIP_PERF=1 RESULTS_DIR=results-basalt ./run_all.sh`. Poi riavvialo con `--prompt-cache 0` ed esegui `RESULTS_DIR=results-basalt python3 harness/run_t5_perf.py` e `RESULTS_DIR=results-basalt python3 harness/run_t5_needle.py`.
