# BKL-046 · Limite verificato sulle preferenze dello slot 221

L’intento di avvio MARS v11, l’osservazione della finestra e la ricevuta d’uscita concordano sulla stessa prenotazione e sullo stesso processo. Il comando storico usava -n e si è fermato prima del marcatore PJSR. Quel tentativo non esercita --new=221. Le evidenze storiche di finestra e uscita non qualificano le destinazioni di scrittura dello slot.

Il controllo riproduce il guard effettivo con impostazioni di prova su NTFS e lock Windows. Dopo la presa in custodia, la comparsa di core-221-pxi.settings viene respinta come slot occupato. Un altro file di preferenze inatteso viene respinto come inventario modificato. La custodia viene mantenuta quando manca la prova di uscita. I file ordinari della fixture restano identici.

Il rischio aperto è funzionale. Se PixInsight crea il file dello slot durante l’avvio, il guard corrente interrompe la qualificazione. La prima prova ammessa deve verificare con quale processo e in quale fase compaiano le scritture, conservando i file ordinari. Il test non stabilisce che questa scrittura si verifichi nella build 1719 e lascia invariato il guard.

Per riprodurre usare verifica.py con la candidata, il modulo di custodia delle preferenze, il dossier v11 della prenotazione trattenuta, il pacchetto dei lock Win32 e nuovi percorsi per fixture e rapporto. [Soggetto di revisione v343](../mars-decam-v343-fascicolo-revisione-20261203/README.md)
