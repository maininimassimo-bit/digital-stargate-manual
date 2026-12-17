# BKL-046 — Criteri candidati per la revisione degli esiti Orion/M20

Il programma rilegge il soggetto scientifico v3, il candidato PJSR Gaia/NTFS, lo studio delle tolleranze e il riscontro sui grezzi M20. Le quattro impronte SHA-256 sono riportate in `criteri.json`.

- Orion. Si usa il primo spostamento già collaudato pari o superiore al limite di registrazione e si riportano distintamente le aperture da 3 e 7 pixel. Il risultato è un confronto con la sensibilità in replica. PSF e fondo rimangono esiti nativi separati, con soglie ancora da approvare.
- M20. Il riscontro grezzo ZTF vale come controllo del fondo. La diagnosi MARS va raccolta nella prova nativa e il terminale deve essere legato a richiesta, prenotazione, sessione, invocazione, nonce, descrittore e inizio della continuazione. La valutazione è a valle di un verificatore di custodia che deve dimostrare l’identità del processo, la rilettura, la normale uscita e il rilascio. Il valutatore offline non verifica firme o handle e non va usato come controllo di ammissione.

Il collaudo usa record sintetici e preserva gli otto esiti previsti dal terminale M20, inclusi esiti inattesi e inconcludenti. Comprende inoltre uguaglianza al limite, disaccordo fra aperture, fuori dominio, metrica non finita, ricevuta mancante, richiesta con identità non corrispondente e mancato rilascio. Due esecuzioni hanno prodotto gli stessi byte. Il pacchetto è una proposta da collegare e revisionare sul launcher scientifico esatto dopo la qualifica del servizio SCM. Nessuna autorizzazione, ammissione o esecuzione nativa.

Per riprodurre il riscontro eseguire `python -I -S -B valuta.py <nuova-directory>`, con le quattro fonti già congelate nelle cartelle adiacenti indicate nel sorgente.
