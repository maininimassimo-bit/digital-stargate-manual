# BKL-046 · Confronto di due modelli locali con controllo degli operandi

Si confrontano Qwen2.5-Instruct 1.5B e 0.5B Q4_K_M sulla stessa CPU con le medesime istruzioni byte per byte, forme della relazione, grammatica, semi e impostazioni del campionatore. Si verifica ciascun asset per SHA-256 prima dell'avvio. Il controllo degli operandi intercetta le stesse 24 richieste incomplete e le lascia fuori dal denominatore dell'inferenza. I pesi candidati restano su H:, associati alla revisione e all'impronta in modello.json.

| Forma | Modello | Corrette | Astensioni | Errori espliciti |
| --- | --- | ---: | ---: | ---: |
| JSON | 1.5B | 13/24 | 4 | 7 |
| JSON | 0.5B | 8/24 | 8 | 8 |
| Frase | 1.5B | 16/24 | 5 | 3 |
| Frase | 0.5B | 6/24 | 14 | 4 |

La sostituzione del modello cambia 10 etichette su 24 per JSON e 15 su 24 per la frase. Il candidato ha un risultato peggiore sul campione. Il confronto riguarda i due asset completi, con differenze di pesi e architettura. Non attribuisce un effetto causale al solo numero di parametri. Le richieste appartengono a casi già esaminati. I seed non costituiscono campioni indipendenti. Nessuna chiamata a pagamento o esecuzione PixInsight.

Riprodurre con misura.py, passando runtime locale congelato, verifica.py del confronto v324/v325, directory del confronto delle forme, directory del test degli operandi mancanti, directory dei pesi candidati e una nuova directory di uscita. Le due repliche del candidato producono entrambi i JSON identici e chiudono il server temporaneo. [Pesi Qwen ufficiali](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/blob/9217f5db79a29953eb74d5343926648285ec7e67/qwen2.5-0.5b-instruct-q4_k_m.gguf) · [Test di riferimento](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/ca4e58e0a24fdcdf6b3e4be2201aef745b2d5d75)
