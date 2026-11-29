# BKL-046 ? Bootstrap del banco fotometrico IGAPS

Il bootstrap genera la sorgente PJSR, il descrittore e l'entry point Node per l'operazione BKL046_IGAPS_NATIVE_APERTURE_REPLAY_2003_001. La sorgente controlla build, assenza di immagini aperte e impronte dei file generati. Il bridge verifica le impronte dei runtime e dei moduli prima di leggere il ticket. Il ticket lega la richiesta, la prenotazione, il soggetto, il manifest, l'operazione e l'identita del padre.

Il bootstrap emette il marcatore con l'impronta del sigillo dopo la chiusura dello stdin e la conferma di uscita normale a codice zero. In caso di timeout, codice diverso da zero o arresto anomalo, conserva il riferimento al bridge e propaga l'errore.

Il collaudo esercita la sorgente generata con ExternalProcess emulato e custodia reale dei risultati su disco. Confronta i 562 record dei risultati con il riferimento offline, per 1.124 flussi. Esegue l'entry point Node generato in un processo separato per verificare il rifiuto di un modulo Node e di un modulo Python alterati. Le firme di test sono generate in memoria per questo collaudo.

Restano l'integrazione con il padre visibile, il confronto indipendente, il deposito verificato e il rilascio vincolato. La prova nativa richiede revisione ARB e RQ del pacchetto completo e ammissione del coordinatore canonico. Il collaudo offline non ha avviato PixInsight, usato il registro canonico o chiuso criteri scientifici.
