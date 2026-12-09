# BKL-046 MARS DECam · errore prima o durante la creazione Windows

Il processo proprietario indica quando entra nella chiamata di creazione Windows. Un rifiuto precedente, come l'impronta difforme dell'immagine, fa terminare il padre con errore. Un errore durante la creazione, quando non c'è ancora un handle attestato, mantiene il padre e i blocchi di lettura in custodia. L'operatore R4 richiede un'uscita riuscita del padre prima di consultare il mandato di rilascio.

Su DSG-Shared, R4 in replica ha conservato la prenotazione in entrambi i casi. Il test di impronta difforme non è entrato nella creazione. Il test di errore di creazione ha iniettato il guasto prima di generare un figlio: dopo un intervallo di attesa il padre era ancora vivo, la scrittura era bloccata e non risultava alcun riscontro di uscita. Il collaudo ha fermato solo quel padre di prova e ha confermato che R4 conservava la prenotazione. Il caso con un processo vero e il canale interrotto ha continuato a rilevare l'uscita del testimone con il suo handle e a impedire il rilascio.

Le decisioni di ammissione e rilascio del test erano simulate. Il registro R4 canonico è rimasto privo di ammissione e PixInsight chiuso.
