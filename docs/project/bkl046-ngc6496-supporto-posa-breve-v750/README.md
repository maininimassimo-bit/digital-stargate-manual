# BKL-046 — NGC6496, supporto dei nuclei nella posa breve A9

Le 32 sorgenti Gaia con scie in almeno due pose lunghe v749 sono state proiettate nel FLT da 30 s A9. Si usa il fit Gaia della posa breve già verificato sui tasselli esclusi. Le soglie ereditate da NGC288 richiedono un nucleo valido a 3 pixel, almeno il 97% di supporto a 10 pixel e SNR formale almeno 15. [Protocollo](protocollo.json) · [Campione bloccato](../bkl046-ngc6496-ricorrenza-saturazione-v749/README.md)

Una sorgente non ha una proiezione univoca e una cade al bordo. Le altre 30 sono tutte respinte per supporto. Per 18, l'apertura a 10 pixel da sola passerebbe la soglia del 97%, ma nessuno dei 30 nuclei è interamente utilizzabile. Nei nuclei misurabili non compaiono i bit di saturazione 256 e 2048. Al massimo si trova DQ 4096 in 29 casi e DQ 4160, pari a 4096 più 64, in un caso. [Riscontro per sorgente](riscontro.json)

La posa A9 non fornisce un nucleo di riferimento accettato per le scie ricorrenti. Il flag riguarda l'esclusione nel prodotto archiviato. Il test non ne identifica la causa fisica e non altera i bit. Nessuna misura di flusso recuperato, ammissione scientifica o esecuzione PixInsight. Due elaborazioni hanno restituito JSON identici.

Il verificatore usa il FLT e gli ingressi astrometrici già custoditi nel dossier ACS10775 tre campi, il rapporto v749 e l'archivio NGC288 contenente il metodo di controllo breve. Tutti gli ingressi consumati sono vincolati nel protocollo.