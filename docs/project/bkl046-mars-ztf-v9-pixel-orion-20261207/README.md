# BKL-046 MARS/ZTF — scrittura della sola copia Orion

L'adattatore usa le chiamate PJSR Image.getSamples e Image.setSamples per calcolare e scrivere la correzione su tre viste distinte. Controlla che la copia iniziale coincida con la baseline, conserva gli zeri di maschera, calcola la mediana superiore del modello nei pixel coperti e rifiuta il clipping prima della prima scrittura. Ricontrolla la custodia durante il lavoro e chiude sempre il blocco di modifica della vista. Se perde l'autorità dopo una scrittura, interrompe il tentativo e lascia la copia parziale alla custodia del padre.

Il banco legge il FITS Orion codificato effettivo e usa un modello simulato. L'uscita coincide byte per byte con il riferimento indipendente su 9.461.760 pixel. I controlli respingono un alias di vista, una copia iniziale diversa, il clipping e la perdita di autorità. Il banco ha verificato che baseline e modello rimanessero identici in tutti i casi. Le chiamate Image e View sono simulate. Le firme delle API sono state confrontate con la documentazione Image HTML installata su DSG-Shared, SHA-256 8d7588b78345f90c7a75211d7825635f96135ac2de9795acEE20882c205f43d0.

Restano l'apertura e la persistenza XISF della copia nel processo PixInsight effettivo, l'integrazione dell'host operativo, SCM, ARB, RQ e l'ammissione R4 per la prova scientifica. Nessun avvio PixInsight o chiusura scientifica.
