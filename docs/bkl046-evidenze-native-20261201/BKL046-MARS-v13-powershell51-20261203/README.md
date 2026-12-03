# BKL-046 · Compatibilità del controllo MARS v13 con Windows PowerShell 5.1

Il primo collaudo ha rilevato che lo stderr di Node diventava una NativeCommandError prima della verifica del codice di uscita. La candidata ora restituisce l'esito del verificatore in un risultato JSON strutturato. L'installatore conserva il rifiuto esplicito quando il risultato è negativo.

In Windows PowerShell 5.1.26100.9818 su DSG-Shared, entrambe le sequenze hanno superato le ispezioni firmate di prova e respinto la firma dell'operatore fatta con la chiave ARB anche dopo il ricalcolo dell'indice. Entrambi i tentativi di installazione da directory di prova sono stati respinti. La variabile NODE_OPTIONS del processo chiamante è stata ripristinata e l'impronta di active.json è rimasta quella della prenotazione v12 trattenuta.

Il collaudo ha usato una policy di esecuzione limitata al processo figlio per leggere gli script di prova. Restano da verificare l'installazione di produzione e l'ammissione R4.