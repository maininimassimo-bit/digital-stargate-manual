# Nebulose planetarie osservate da STIS e DeMCELS

L'incrocio parte da tutti i 29 oggetti con dati G750M nel registro HST 8271 e usa le coordinate misurate nel catalogo HST. Per 13 oggetti, il servizio SIA DeMCELS restituisce nella stessa tessera sia N662 sia il prodotto Hα sottratto. I risultati SIA da soli indicano possibili abbinamenti.

Sono stati acquisiti e verificati i FITS di SMP18, SMP19 e SMP30. Per ciascuno, MAST fornisce un'immagine diretta, uno spettro lungo e uno spettro breve. Il centro cade almeno 8 pixel all'interno di tutti i ritagli NOIRLab selezionati. SMP30 condivide la tessera LMC_c35_T16 con SMP27. SMP18 e SMP19 condividono altre tessere. Questi incroci consentono di confrontare proiezioni di oggetti distinti sulla stessa tessera, controllando separatamente il contributo della morfologia intrinseca.

I FITS, le due tabelle HST e le 29 risposte SIA complete sono su H. Ripetendo il censimento sulle risposte archiviate e rileggendo i FITS si ottengono rapporti identici. Le versioni del test sono Python 3.12 e Astropy 7.2.0. Il risultato attesta l'accesso e la copertura. Misura del profilo e risposta spaziale restano da verificare.

- [Registro STIS del programma HST 8271](https://archive.stsci.edu/hst/mcpn/obs_8271.html)
- [Misure e coordinate HST](https://archive.stsci.edu/hst/mcpn/lmc_class.html)
- [DeMCELS DR1](https://datalab.noirlab.edu/data/demcels)
