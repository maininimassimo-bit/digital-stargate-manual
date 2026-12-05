# BKL-046 · ACS/WFC F814W · NGC 2808

Test di recupero della carica su due coppie breve–lunga di visite archiviate. GO‑10775 visita 47 ha fornito esposizioni di 23 e 370 s. GO‑10922 visita 11 ha fornito esposizioni di 10 e 360 s. Sono stati usati i quattro FLC già registrati nel dossier delle impronte. La ricerca delle stelle usa Gaia DR3 Lite da GAVO. Il conteggio TAP indipendente conferma 26.006 righe, di cui 17.146 con dati idonei alla propagazione e all'analisi.

Il confronto ha mantenuto il limite astrometrico P90 di 0,75 pixel su stelle escluse dal fit, l'apertura di 12 pixel, il supporto comune minimo del 97% e il confronto previsto con due riferimenti brevi per ciascuna posa lunga.

| Posa | P90 chip 1 | P90 chip 2 |
| --- | ---: | ---: |
| GO‑10775 breve | 0,981 | 1,001 |
| GO‑10775 lunga | 1,034 | 1,127 |
| GO‑10922 breve | 0,309 | 0,737 |
| GO‑10922 lunga | 0,354 | 0,776 |

Nei soli chip delle pose lunghe ammessi dall'astrometria sono stati registrati 70 candidati con saturazione al centro. Di questi, 55 non disponevano di due riferimenti brevi registrati, 14 superavano il raggio ammesso per la scia e 1 presentava un'altra componente satura nell'apertura. Il primo conteggio include il veto astrometrico e quindi non misura la mancanza di copertura geometrica. Non è rimasto alcun candidato misurabile. Il test non stima l'errore fotometrico, non produce chiusure scientifiche e non esegue PixInsight.

Il replay ha riprodotto integralmente il JSON. Gli input FLC sono custoditi nell'archivio precedente delle impronte. Il nuovo archivio conserva il catalogo, le query e le dipendenze locali usate nella misura, comprese le due mappe PAM.
