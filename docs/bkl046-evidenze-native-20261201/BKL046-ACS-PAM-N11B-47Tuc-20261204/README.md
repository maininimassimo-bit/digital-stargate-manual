# BKL-046 · Area dei pixel ACS con PAM ufficiali

Sulle otto esposizioni ACS/WFC di N11B in F658N e F660N ho sostituito soltanto il riferimento fotometrico d'ingresso dell'esperimento precedente, usando le mappe medie WFC1 e WFC2 distribuite da STScI. La ricostruzione Drizzle e i ratei di uscita sono identici al confronto precedente. Il codice verifica l'indicizzazione del rivelatore e la dimensione delle mappe. Le mappe sono conservate con impronte SHA-256 nel riscontro.

| Raggio | Confronti validi | Variazione del riferimento d'ingresso PAM rispetto a WCS | Scarto dopo Drizzle rispetto a PAM |
|---|---:|---:|---:|
| 0,10″ | 64 | +0,0155% … +0,0396% | −5,24% … +1,56% |
| 0,25″ | 64 | +0,0155% … +0,0397% | −2,53% … +2,16% |
| 0,35″ | 24 | +0,0280% … +0,0397% | −2,60% … +2,07% |

La sostituzione del riferimento sposta lo scarto al massimo di 0,041 punti percentuali nei 152 casi validi. Restano le stesse 40 esclusioni DQ a 0,35″. Gli scarti percentuali dopo Drizzle persistono con la mappa ufficiale.

Il controllo geometrico indipendente usa quattro FLC ACS/WFC di 47 Tuc, programma GO-11677, filtro F814W, quattro visite e due chip per visita. Su 2.304 posizioni interne, le aree di pamutils 1.0.12, riportate in arcsec² tramite IDCSCALE, differiscono dalle aree ottenute con il WCS completo tra −0,0818% e +0,0492%. La geometria fotometrica di N11B e il controllo di 47 Tuc usano dunque due riferimenti diversi, rispettivamente le PAM medie pubblicate e le PAM calcolate sulle specifiche esposizioni. STScI documenta che pamutils esclude le componenti non polinomiali delle tabelle NPOLFILE e D2IMFILE. I due calcoli sul campo indipendente condividono la soluzione astrometrica delle esposizioni.

Il campo di 47 Tuc qualifica il confronto geometrico. La fotometria in aperture appaiate su una seconda popolazione di sorgenti, l'incertezza degli scarti di flusso e il confronto con PixInsight dopo ammissione R4 restano aperti. Le due repliche producono gli stessi byte per entrambi i riscontri. Nessuna chiusura scientifica.

Per riprodurre, eseguire verifica.py con radice archivio, cartella delle mappe e dei wheel, cartella di uscita nuova, runtime Astropy/NumPy, cartella dei wheel STScI estratti e runtime Drizzle 2.2.0. Accanto al runtime Astropy serve la cartella BKL046-ACS11677-F814W-10s-v1 con il manifesto storico e i quattro FLC. Le impronte delle mappe, dei wheel, dei file Python usati e dei FLC vengono ricontrollate.

[Mappe di area ACS e pamutils](https://www.stsci.edu/hst/instrumentation/acs/data-analysis/pixel-area-maps) · [Confronto N11B precedente](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/ed632ee1b5217e5a02812e184081011867030d56)
