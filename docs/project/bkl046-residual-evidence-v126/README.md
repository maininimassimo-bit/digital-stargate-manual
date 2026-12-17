# BKL-046 · Centri Gaia fuori campione in 47 Tucanae

Il controllo replica soglie, misuratore e separazione per ID Gaia del Quintetto di Stephan. Usa le due pose F606W di 47 Tucanae del programma HST 11452, da 35 e 350 secondi, e un estratto di 9.845 sorgenti Gaia DR3 dal servizio TAP di ARI. Le quattro combinazioni posa–chip raggiungono il minimo di ancore e riferimenti. Ogni ID resta nel medesimo gruppo in entrambe le pose e su entrambi i chip. [Servizio Gaia DR3 di ARI](https://gaia.ari.uni-heidelberg.de/tap.html)

| Posa | Chip | Ancore / occorrenze di verifica | Mediana grezza / traslazione / affine, px | P90 grezzo / traslazione / affine, px |
|---|---|---:|---:|---:|
| 35 s | UVIS1 | 332 / 347 | 0,157 / 0,151 / 0,159 | 0,374 / 0,372 / 0,363 |
| 35 s | UVIS2 | 272 / 277 | 0,149 / 0,151 / 0,147 | 0,381 / 0,386 / 0,382 |
| 350 s | UVIS1 | 211 / 230 | 0,190 / 0,171 / 0,189 | 0,459 / 0,458 / 0,458 |
| 350 s | UVIS2 | 182 / 194 | 0,184 / 0,173 / 0,173 | 0,469 / 0,495 / 0,483 |

La posa lunga conserva 424 riferimenti di verifica, tutti presenti anche nella breve. In quella breve si aggiungono 200 riferimenti. Sul sottoinsieme comune la differenza mediana appaiata tra i residui affini è +0,0030 px su UVIS1 e −0,0011 px su UVIS2. Il miglioramento affine rispetto al WCS grezzo dipende dall'endpoint. La coda rimane oltre 0,25 px in tutte le quattro celle.

Il risultato misura lo scarto radiale tra proiezione Gaia e centro fotometrico, condizionato ai controlli di supporto e a una ricerca locale entro 4 px. Non include un bilancio congiunto di covarianza Gaia, errore del rivelatore, posizione orbitale di HST e contaminazione sotto il limite del catalogo. Le pose condividono il campo e il puntamento. Il replay produce gli stessi byte e un programma distinto verifica gli insiemi, i percentili e le coppie. Zero esecuzioni native e zero chiusure scientifiche.
