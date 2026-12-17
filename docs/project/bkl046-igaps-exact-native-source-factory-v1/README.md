# BKL-046 · Generazione dello script nativo IGAPS

Il generatore accetta solo un soggetto con impronta esatta e i dodici moduli ricostruiti da quella descrizione. Produce lo script PJSR, il descrittore della richiesta e l'ingresso Node. Il percorso è legato alla richiesta sotto la radice di lavoro attesa. Lo script richiede build 1719, assenza di immagini aperte e corrispondenza delle impronte dei due file prima di usare ExternalProcess.

L'ingresso Node rilegge descrittore, binario e moduli per impronta. Compila i moduli dai byte verificati e inizializza il worker dagli stessi byte del canale. La policy consegnata al bootstrap richiede ancora il ticket firmato e la verifica viva della prenotazione. Questi file sono generati per richiesta. Gli script installati di PixInsight non vengono aggiornati.

Due repliche verificano la ripetibilità byte per byte a parità di ingressi. Il collaudo PJSR simula l'ABI e verifica i parametri del bridge. L'ingresso Node viene eseguito realmente al confine del descriptor e dei pin, con dieci controlli negativi complessivi. La prova richiede ancora il passaggio dal launcher ammesso ai file generati e l'ABI nativa. PixInsight non è stato avviato.
