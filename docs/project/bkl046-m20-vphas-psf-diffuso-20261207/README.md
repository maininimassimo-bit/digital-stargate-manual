# BKL-046 · Trasferimento della PSF stellare al confronto diffuso VPHAS+

Il controllo usa, per ogni CCD e banda, la media delle larghezze stellari stimate nelle due metà del CCD nel collaudo precedente. Il bersaglio è la banda più larga del CCD. Le altre bande sono convolute con un kernel gaussiano normalizzato e troncato a quattro sigma. Il CCD 85 viene escluso sia dal controllo nativo sia da quello convoluto per insufficienza di stelle di verifica. Ogni campione deve avere confidenza almeno 90 e dati finiti nell'intero quadrato del kernel più ampio in tutte e tre le bande.

Restano 990 delle 1.040 celle originali, con 22.157 campioni validi e 315 pixel SHASSA. I confronti nativo e convoluto usano gli stessi campioni. Sui quadranti esclusi dall'addestramento, la somma degli errori quadrati NB_659 per il modello con r passa da 561 a 347 e per il modello con r e i da 494 a 350. Su questo supporto, il vantaggio di aggiungere i osservato prima della convoluzione non si ripete dopo l'abbinamento delle PSF VPHAS+.

Con il termine r/i, la correlazione NB_659–ZTF r passa da −0,044 a −0,142 nell'apertura centrale larga e da 0,085 a 0,061 in quella periferica. NB_659–SHASSA passa rispettivamente da 0,093 a 0,052 e da 0,425 a 0,374. Le stime delle aperture strette, con meno pixel, sono conservate nel rapporto.

La prova rende più confrontabili le tre bande VPHAS+ sullo stesso mosaico. Restano da verificare la risposta angolare fra rilievi, l'incertezza spaziale e la calibrazione del continuo diffuso. Nessuna chiusura scientifica. Due esecuzioni hanno prodotto gli stessi byte. Per riprodurre usare `python -I -S -B trasferisci.py <radice-fonti-BKL046> <scratch> <cartella-FITS-VPHAS> <riscontro-nuovo.json>`.

- [Collaudo delle PSF su stelle escluse dalla stima](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/8f3a698a4b8abfb2fb17b14da5ac86d5d5e141c0)
- [Confronto delle tre immagini originali](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/3337a6005850d4436f0aac14e6d0865c57650b7b)
