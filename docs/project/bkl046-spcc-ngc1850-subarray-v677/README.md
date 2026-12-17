# BKL-046 · NGC 1850 · Fotometria PSF sui subarray del 2010

Una modifica locale del lettore Fortran gestisce il subarray effettivo GO-11923. Con questa modifica hst1pass produce cataloghi dai tre FLT originali che in v676 terminavano senza risultati. Gli header e i dati originali sono stati usati senza alterazioni. La modifica instrada solo la geometria di 1024 × 1024 verificata, spostando i pixel alle coordinate UVIS2 ricavate dai FITS. Non cambia l'algoritmo di fit né la tabella CTE.

## Controllo geometrico

Un ritaglio esatto di SCI, ERR e DQ del FLT a pieno formato ICZA01BBQ è stato misurato con il ramo subarray. Nei **1.013** rilevamenti interni al ritaglio, escluso un bordo di 32 pixel, ogni controparte nel catalogo a pieno formato è unica. Posizioni e colonne m e M coincidono per tutte le righe alla precisione del catalogo. Il test copre la collocazione, l'indicizzazione dei pixel e l'uso delle coordinate nella tabella.

## Confronto sui tre FLT originali

Per ognuno dei tre filtri sono state provate due PSF standard disponibili a lunghezze d'onda vicine. Tutte e tre le stelle Gaia DR3 hanno una corrispondenza unica entro un pixel in tutte e sei le esecuzioni. Le PSF esatte dei tre filtri mancano nella libreria consultata. Un'uscita a livello di catalogo segnala anche flag floating point aggregati. Il verificatore accetta solo righe finite.

| Rapporto per la stella più debole | Effetto differenziale della tabella nelle due configurazioni | Effetto richiesto per spiegare lo scarto v669 |
| --- | ---: | ---: |
| F502N/F656N | +0,007–0,009 mag | +0,174 mag |
| F673N/F656N | +0,004–0,007 mag | +0,123 mag |

Il risultato sostituisce la stima tabellare con fotometria d'apertura usata come ingresso in v671 con un fit PSF eseguito sui FITS. Il limite di fondo della tabella resta rilevante. Le differenze tabellari non misurano il charge trailing sul singolo pixel e non attribuiscono causalmente gli scarti dei rapporti. Nessun criterio scientifico chiuso.

## Riproduzione

Eseguire git apply con il diff pubblicato sul sorgente LF v2b fissato in v676 e compilare con i flag del manifest. Gli hash descrivono sia il sorgente LF ricostruito dal diff sia i byte usati nella compilazione di prova, con terminatori misti solo nel blocco inserito. Il testo coincide dopo normalizzazione LF. Verifica.py richiede la radice delle evidenze, la cartella v677 e le dipendenze Python. Sorgente, binario, ritaglio, cataloghi e log originali sono conservati su H. Il verificatore ha restituito risultati identici nelle ripetizioni.

[Sorgente hst1pass STScI](https://github.com/spacetelescope/hst_notebooks/blob/a797e9f000dec7cac9b66bc0ab982cc95fcf1fab/notebooks/WFC3/point_spread_function/hst1pass.2026.03.24_v2b.F) · [Controllo v676](../bkl046-spcc-ngc1850-eseguibile-cte-v676/)
