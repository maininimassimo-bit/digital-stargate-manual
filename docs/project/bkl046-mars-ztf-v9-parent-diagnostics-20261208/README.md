# BKL-046 · Diagnostica del processo figlio nel banco Qt

Nel tentativo v4 il riepilogo riporta ZTF_QT_INSTALL_PYTHON_RESULT. Il sorgente v4 raccoglie stderr del processo padre del testimone e lo scarta quando lo traduce in ZTF_QT_RUN_PARENT_RESULT. La variante candidata conserva il codice di uscita, la lunghezza di stderr e, se corrispondono alla lista consentita, il componente, la riga e il codice dell'errore. Percorsi completi, righe sorgente e messaggi sconosciuti sono omessi.

Il test esegue la funzione effettiva estratta dal candidato e controlla traceback riconosciuto, input con dati sconosciuti e stderr vuoto. La variante non è installata, il banco non è stato rilanciato e la causa specifica della v4 resta da verificare sul suo log protetto.