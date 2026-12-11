# BKL-046 · Ripetibilità dei picchi che attivano il veto di isolamento F606W

Per ciascuno dei tre puntamenti GO-11502 del Quintetto di Stephan sono state usate due nuove pose F606W da 450 s oltre alla posa originale. Ogni terna usa lo stesso bersaglio e filtro, con uno scarto massimo tra inizi esposizione da 0,12135 a 0,12193 giorni. Il limite di 0,13 giorni riguarda soltanto questa diagnosi nello stesso filtro. Il limite del protocollo fotometrico a tre bande rimane 0,05 giorni.

Il codice ha riprodotto esattamente per chip il numero di candidati e il conteggio del veto F606W. Per ogni massimo del veto con DQ zero usa il WCS dell'immagine originale e delle repliche. Richiede segnale netto di almeno 200 elettroni nella posa originale per confrontare ampiezze. Nelle repliche cerca un segnale entro 2 pixel con soglia pari al maggiore tra 70 elettroni e il 35% del segnale originale e con SNR almeno 5. Una non rilevazione è ammessa solo con fondo locale sufficiente e regione di ricerca valida e sensibile alla soglia. I picchi con DQ non nullo vengono conservati come categoria distinta e possono rendere indeterminato l'esito del veto.

| Puntamento | Veti originali | Almeno un vicino con segnale in entrambe | Almeno un vicino con segnale in una sola | Tutti i vicini sotto soglia in entrambe | Indeterminati o con flag misti | Solo vicini con flag |
|---|---:|---:|---:|---:|---:|---:|
| NGC-7318B-UVIS1 | 14.629 | 424 | 2.044 | 3.191 | 8.945 | 25 |
| NGC-7318B-UVIS3 | 22.054 | 1.081 | 3.510 | 4.164 | 13.283 | 16 |
| NGC-7318B-UVIS4 | 18.762 | 456 | 2.431 | 4.270 | 11.577 | 28 |
| Totale | 55.445 | 1.961 | 7.985 | 11.625 | 33.805 | 69 |

Per 11.625 veti, circa il 21%, tutti i massimi originari sono sotto soglia in entrambe le repliche con copertura sufficiente. Questo dimostra la mancata ripetibilità sotto il criterio strumentale applicato. La causa fisica del singolo massimo rimane indeterminata e un segnale vicino alla posizione proiettata può appartenere a un'altra sorgente.

Nelle coordinate originali, 1.002 posizioni per immagine/chip hanno segnale in entrambe le repliche, contro 238 dopo spostamento di 12 pixel lungo x. Il controllo su Gaia DR3 ha rilevato 57 e 55 delle 59 occorrenze brillanti rispettivamente nelle due repliche. Le occorrenze di uno stesso oggetto possono ricorrere in più puntamenti. I controlli non costituiscono una stima della purezza globale e non attribuiscono i massimi non ripetibili ai raggi cosmici.

La replica dell'intera diagnosi ha restituito gli stessi byte. Il pacchetto comprende le sei nuove pose e richiama tramite SHA-256 il pacchetto originale con le tre pose di riferimento, PAM, catalogo Gaia e misure di partenza. L'analisi non ha modificato il veto originale e non misura il trasferimento delle correzioni nelle tre bande. Zero chiusure scientifiche e zero esecuzioni native.

Fonti [Trattamento delle pose singole WFC3 e degli eventi transitori](https://hst-docs.stsci.edu/wfc3dhb/chapter-2-wfc3-data-structure/2-1-types-of-wfc3-files) · [Uso di pose registrate in AstroDrizzle](https://hst-docs.stsci.edu/drizzpac/chapter-5-drizzlepac-software-package/5-2-astrodrizzle-the-new-drizzle-workhorse) · [Audit DQ precedente](../bkl046-wfc3-isolation-dq-audit-v1/README.md).

