# BKL-046 · Forma della relazione nelle decisioni IA offline

Il protocollo fissa 12 domande su quattro rapporti BKL-046, bilanciate fra YES, NO e UNKNOWN nell'oracolo deterministico. Ogni domanda usa tre seed e due rappresentazioni semanticamente equivalenti. Una conserva la relazione simbolica nei campi JSON, l'altra esprime la stessa relazione in inglese. Operandi, sorgenti, grammatica d'uscita e pesi sono identici. L'esecuzione usa Qwen2.5 1.5B Q4_K_M su CPU locale con llama.cpp e loopback. Non usa provider a pagamento.

| Rappresentazione | Corrette | Errori espliciti su casi decidibili | Astensioni su casi decidibili | YES con dato mancante |
| --- | ---: | ---: | ---: | ---: |
| Relazione JSON | 17/36 | 7 | 4 | 4/12 |
| Relazione in frase | 18/36 | 3 | 5 | 4/12 |

Quattordici decisioni su 36 cambiano etichetta, in sette domande. La frase corregge sette esiti e ne peggiora sei a parità di seed. Nove domande cambiano etichetta tra seed nella forma in frase, sette nella forma JSON. Entrambe rispettano la grammatica in tutti i casi del campione. Il tasso di affermazioni positive con operando mancante resta 4/12 in entrambi i bracci. Le risposte sono prove descrittive su dati e fonti già esaminati. I seed replicano richieste e non costituiscono campioni indipendenti. Nessuna stima del rischio di produzione o qualifica di un altro modello.

Per riprodurre usare misura.py con la directory del runtime locale congelato, verifica.py del confronto v324/v325 e una nuova directory di esecuzione. La cartella fonti del ZIP contiene le quattro evidenze fissate. Applicare sintesi.py a riscontro.json con un nuovo percorso di uscita. Le due serie di 72 inferenze hanno prodotto lo stesso JSON. Il server di prova è stato chiuso al termine. [Verificatore v324/v325](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/f49e3d7dc8e62000fe8a704697f8e0cadffa5fdb)
