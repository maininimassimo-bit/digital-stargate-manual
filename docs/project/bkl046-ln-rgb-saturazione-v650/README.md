# BKL-046 — LocalNormalization RGB e soglia di saturazione

La rilettura di due archivi PixInsight build 1706 ha verificato lo SHA-256 di 61 artefatti, letto 10 XISF e confrontato bit per bit le otto immagini di uscita con gli export delle ricevute.

## RGB

Con la sola correzione di posizione, PSF e Multiscale producono gli stessi campioni bit per bit. La stima affine diretta dei campioni conferma i guadagni R/G/B di 0,7 / 0,9 / 1,1. Con la correzione di scala attiva, entrambi i metodi riportano i guadagni entro 2e-7 da uno e l'errore massimo rispetto al riferimento è 2,54e-8.

## Soglia di saturazione

Le coppie relativo/assoluto riusano lo stesso input con soglia 0,75. I massimi degli input sono 0,33 e 0,24, quindi nessun pixel raggiunge 0,75. Nel log di stima globale, la modalità relativa riporta 13 e 5 stelle e restituisce falso con il messaggio di scala non stimabile. I campioni salvati dopo il ritorno falso coincidono con l'ingresso. La modalità assoluta riporta 56 e 35 stelle e restituisce vero. Il rapporto include gli errori separati sui pixel con riferimento sotto 0,20 e su quelli da 0,20 in su.

Il test sulla soglia stabilisce un comportamento sulle due coppie di quel campo sintetico. La qualifica con clipping effettivo, morfologie e rumore indipendenti, e flusso fotometrico operativo resta aperta. Nessuna nuova prova PixInsight.

Il verificatore usa Python e la libreria standard. Richiede la directory degli archivi storici, il [verificatore affine v648](../bkl046-ln-consumatore-v648/verifica.py) e il percorso di un nuovo JSON.

[Riscontro](riscontro.json) · [Verificatore](verifica.py)
