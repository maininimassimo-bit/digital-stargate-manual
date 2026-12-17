# BKL-046 · Rendiconto v302

L'aggiornamento collega sei riscontri a cinque assi aperti. Il confronto sui fondi ZTF copre 14 notti. Le iniezioni di Orione distinguono fondo, rumore della sorgente e variazione di PSF. Con lo stesso profilo per iniezione e fit, l'intervallo stimato dal flusso misurato e quello invertito differiscono al massimo di 0,11 punti percentuali di copertura osservata. L'iniezione gaussiana con fit empirico mostra copertura nulla a magnitudine 16, limitatamente a questa simulazione.

Sulle stelle reali sono state confrontate 80 e 79 sorgenti appaiate, 79 comuni alle quattro visite. La calibrazione per singola visita verso PS1 riduce lo scarto della prima coppia gaussiana su tutti e quattro i semipiani riservati. Restano aperti i termini di colore, l'accuratezza assoluta, il trasferimento ad altri campi e la prova scientifica nativa.

Il costruttore verifica otto fonti, riproduce i due file finali e ricostruisce il rendiconto v301 invertendo il solo aggiornamento previsto. Restano aperti 25 assi scientifici in sette famiglie e 19 criteri Owner. Le dipendenze operative e di consegna restano legate alle evidenze previste nel rendiconto v301.

Per riprodurre, salvare in fonti/<chiave>.json i file elencati in fonti.json sotto docs/project, usando i commit indicati. Eseguire consolida.py con la cartella del pacchetto e una cartella di destinazione inesistente.