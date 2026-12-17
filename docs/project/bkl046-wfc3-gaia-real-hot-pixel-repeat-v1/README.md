# BKL-046 · Gestione diagnostica dei pixel caldi reali nelle aperture WFC3

Il confronto riparte dalle 72 misure su otto sorgenti Gaia nel Quintetto di Stephan. Per aperture con il solo DQ 16, si calcolano in memoria omissione, mediana locale e mediana radiale. I metodi vengono dal collaudo su maschere simulate. FLC, DQ, centro e fondo originali restano invariati. Il test richiede dati SCI finiti, ERR finito e positivo, distanza dal centro Gaia entro due pixel e crescita positiva tra 5 e 10 pixel. Mantiene i veti del nucleo, della saturazione e degli altri flag DQ. Come nel rapporto di ripetibilità, l'isolamento è trattato in un ramo esplorativo separato.

| Terna | Aperture pulite in banda singola | Aperture con solo DQ 16 | Misure complete prima del trattamento | Misure complete dopo il trattamento, per ciascun metodo |
|---|---:|---:|---:|---:|
| Riferimento | 24 | 0 | 8 | 8 |
| Replica precedente | 0 | 17 | 0 | 2 |
| Replica successiva | 13 | 11 | 3 | 8 |

Nella replica precedente restano esclusi tre nuclei e quattro altri casi in banda singola. Sulle dieci misure a tre bande ottenute nelle repliche, la scelta fra i tre metodi cambia al massimo 4,86 mmag nella replica precedente e 0,57 mmag nella successiva. Con omissione, soltanto una delle dieci misure nelle repliche resta entro 10 mmag dal riferimento in tutti e tre i colori. Le differenze mediane assolute della replica successiva sono 130,53, 91,00 e 14,59 mmag rispettivamente per F438W−F606W, F438W−F814W e F606W−F814W.

La misura di riferimento proviene da un'altra esposizione della stessa sorgente ed è un confronto di ripetibilità. Non offre il valore vero dei pixel caldi. Il recupero aumenta il numero di misure diagnostiche. Gli scarti tra pose restano molto maggiori della sensibilità al metodo di trattamento. Il test non attribuisce la causa degli scarti e non qualifica il trattamento per la fotometria scientifica. Le due esecuzioni hanno prodotto rapporti identici. Zero chiusure scientifiche.

Fonti [Collaudo con maschere simulate](../bkl046-wfc3-gaia-hot-pixel-mask-injection-v1/README.md) · [Audit dei veti DQ](../bkl046-wfc3-gaia-dq-aperture-audit-v1/README.md).

