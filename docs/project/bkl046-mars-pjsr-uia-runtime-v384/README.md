# BKL-046 MARS PJSR v384

Il lettore UIA avvia la copia di Windows PowerShell con impronta fissata, directory di sistema esplicita e sei sole variabili di ambiente. Il codice di interoperabilità è compilato offline. Il lettore riceve i byte verificati, ricontrolla l'impronta e li carica in memoria. Le librerie UIAutomation di Windows sono risolte per identità forte.

Nella sessione interattiva reale, la finestra testimone WPF pronta è stata accettata. Console occupata e controllo dello spazio vuoto cambiato sono stati respinti. Modificare la DLL del test impedisce l'avvio del lettore.

La prova qualifica questo componente con un testimone WPF. Mancano ancora il profilo dei controlli PixInsight e la verifica dei percorsi effettivi dei moduli caricati da PixInsight. Il componente non è ancora inserito nel launcher di produzione. Nessuna ammissione o esecuzione PixInsight.