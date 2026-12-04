# BKL-051 F06 · Limiti del monitor luminoso con incertezza di sincronizzazione

Il controllo usa DATE-OBS ed EXPTIME dagli stessi header XISF dell’ingresso di calibrazione. Amplia ciascuna finestra del margine massimo attestato fra gli orologi e richiede copertura continua su tutto l’intervallo. Calcola i due estremi della media integrata considerando gli spostamenti di inizio compatibili con quel margine. Gli estremi si trovano ai limiti del margine o quando un estremo della posa attraversa un cambio di intervallo nel registro.

Ogni riga del registro V2 deve riportare un limite inferiore e superiore validi durante tutto l’intervallo. I limiti devono includere rumore, calibrazione, risposta fra campioni e gli altri contributi stabiliti dalla qualifica del monitor. Il margine temporale deve coprire lo scarto fra l’inizio effettivo e quello indicato dall’header. La durata EXPTIME è assunta valida alla precisione del piano. Le soglie su singola posa, coppia e sessione sono applicate a stime conservative, mantenendo distinte le attestazioni di calibrazione, orologio e inviluppo.

Il banco ha confrontato il calcolo con 161 verifiche a risultato noto, validato 24 header XISF sintetici e le finestre dei 12 flat, e respinto 11 casi. Il caso con copertura solo nominale viene respinto appena si applica il margine dell’orologio. I due rapporti finali coincidono con SHA-256 DB35BE0505B65F875DC24A76ACF20567FA0367125B51A3CA410DD0F8C4B7A5E5.

I valori numerici di collaudo sono sintetici. Per il piano operativo servono gli originali della camera e registri, limiti e attestazioni autentici del monitor. Nessuna prova PixInsight è stata eseguita.

Per il collaudo usare collauda.py con Python 3.12, la directory corrente nel percorso di importazione e un nuovo output JSON. Richiede il lettore XISF e la fixture dell’ingresso di calibrazione, nelle directory adiacenti su K, con le impronte fissate dal verificatore.
