# BKL-046 — Trasporto e marcatore terminale CAL-9560

Il componente riutilizza bootstrap, client ExternalProcess e protocollo storage del fascicolo IGAPS. Per CAL-9560 il marcatore terminale contiene richiesta, prenotazione, soggetto, binding di ammissione e SHA-256 del rapporto numerico. Esce solo dopo verifica degli esiti e la chiusura ordinaria del processo ponte.

Il collaudo emula ExternalProcess e PJSR, frammenta tutte le risposte e usa file reali. Il caso valido percorre 356 scambi e produce un solo marcatore. Binding e sequenza alterati vengono respinti. Un’uscita incerta conserva il processo e il sigillo numerico, senza marcatore. La prova non comporta ammissione di produzione. Trasporto su pipe con il processo effettivo, invio nella sessione grafica, revisione e qualifica nativa restano da verificare insieme.
