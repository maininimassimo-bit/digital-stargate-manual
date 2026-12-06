# Verifica PSF e fotometria su notti ZTF inedite

Sono stati scaricati e verificati i 16 FITS delle quattro coppie del [piano congelato](PIANO.md). Le nuove misure usano i pixel di otto nuove esposizioni. Dal vecchio riferimento si usa solo il WCS per proiettare l'elenco stellare congelato. Per ogni nuova esposizione il FITS scientifico e la maschera concordano per identità, epoca e geometria.

| Campo ed epoche | Stelle appaiate | Esito |
| --- | ---: | --- |
| Orion 2018-09-04 / 2018-11-25 | 152 | Due metà verificabili, 132 stelle sul supporto comune |
| Orion 2018-12-28 / 2019-01-07 | 139 | Due metà verificabili, 104 stelle sul supporto comune |
| M20 2018-06-19 / 2018-06-22 | 17 | Una metà con tre stelle sul supporto comune |
| M20 2018-07-08 / 2018-07-09 | 16 | Varianza stimata fuori dal dominio congelato del kernel compatto |

Nei quattro confronti Orion su settori esclusi, il kernel empirico riduce il P90 del residuo dei momenti rispetto a entrambe le alternative. A raggio 7 pixel il P90 del flusso migliora in tre casi rispetto alle immagini senza filtro e in due rispetto al kernel nominale. A raggio 3 pixel migliora in un solo caso rispetto al kernel nominale e in nessuno rispetto alle immagini senza filtro. Il maggiore peggioramento a 3 pixel rispetto alle immagini senza filtro è di 0,540 punti percentuali.

In entrambe le nuove coppie Orion il segno del seeing nominale è opposto al segno del momento empirico mediano. Le coppie M20 rimangono nel rapporto con le loro cause di esclusione. Questa verifica amplia il campione di notti e rimuove il vecchio frame condiviso. Restano da verificare la PSF assoluta e il confronto con l'elaborazione nativa PixInsight/MARS.

Per riprodurre usare i dossier delle prove precedenti. Eseguire acquisisci-notti.py con la cartella del piano e un nuovo percorso di acquisizione. Il ricalcolo misura-coppie.py prende la radice dei dossier, la cartella del piano e un nuovo file di uscita. Verifica gli SHA-256 dei FITS registrati nel manifest. Le due esecuzioni hanno prodotto lo stesso SHA-256 9a8328322bfe1db17a3a8766b88b96d2b2d4a0d9d7371a09b0180bc3f5df6486.
