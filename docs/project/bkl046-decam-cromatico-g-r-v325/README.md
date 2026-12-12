# BKL-046 · Concentrazione e colore strumentale DECam g/r (v325)

Per i 66 controlli qualificati in v324, misuro le frazioni di flusso F₂/F₅ e F₃/F₅ con raggi di 2, 3 e 5 pixel. Uso un centro da WCS Gaia e un centro ricavato dai pixel per banda. Ciascun centro è combinato con tre annuli per la stima del fondo. Il confronto primario usa il centro WCS e l'annulo 7–10 pixel. Tutti i 66 controlli sono misurabili con tutte le sei combinazioni. Le pose di NGC 1291 riusano lo stesso campione di 18 stelle.

| Campo e CCD | Controlli | Mediana g − r di F₂/F₅ (punti percentuali) | F₂/F₅ inferiore in g con tutte le combinazioni | FWHM in header g − r | Massa d'aria g − r |
|---|---:|---:|---:|---:|---:|
| NGC 1291 N27 | 18 | −7,86 | 18/18 | +0,045 | +0,01 |
| NGC 1291 N18 | 18 | −0,43 | 13/18 | +0,068 | +0,03 |
| NGC 1291 N31 | 18 | −4,98 | 18/18 | +0,112 | +0,01 |
| NGC 253 N25 | 12 | −7,68 | 12/12 | +0,677 | 0,00 |

Per F₃/F₅ il segno è negativo in tutte le combinazioni per 58 controlli, positivo per 3 e variabile per 5. Tutti i casi non negativi stabili appartengono alla coppia N18, con la maggiore distanza temporale fra le pose. Il DIMM è disponibile in due coppie, con variazioni di segno opposto. Inoltre nel confronto N27 cambia la versione della pipeline InstCal. Con quattro coppie osservate questi fattori restano confusi con il filtro.

Entro ogni coppia il colore strumentale g − r a 5 pixel è associato a Gaia BP − RP, con Pearson da 0,964 a 0,979 e pendenze da 0,576 a 0,661 mag/mag. Sono relazioni descrittive per esposizione, con residui RMS da 0,110 a 0,125 mag. La verifica di una trasformazione fotometrica richiede calibrazione indipendente, correzione di apertura e convalida su stelle e visite tenute fuori dal fit.

La replica offline ha prodotto JSON identico. Nessuna chiusura scientifica. Sette famiglie restano incomplete. Nessuna richiesta a R4 e nessun avvio di PixInsight.
