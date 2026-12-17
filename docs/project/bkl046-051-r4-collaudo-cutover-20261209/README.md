# R4 · Arresto imprevisto durante il passaggio al nuovo coordinatore

Il replay riproduce su NTFS un’installazione interrotta dopo la sostituzione del file del coordinatore. Con il solo handle esclusivo, l’istanza storica già caricata è respinta finché il publisher vive. Dopo il suo arresto imprevisto acquisisce invece il lock della replica e scrive una prenotazione di prova. Il nuovo coordinatore respinge l’ingresso privo del binding di registro prima di consultare il processo testimone.

In una seconda replica il publisher imposta temporaneamente l’attributo di sola lettura sullo stesso file di lock mentre ne detiene l’handle. Dopo l’arresto del publisher, l’istanza storica resta bloccata. La prova ha anche verificato il recupero con accesso di lettura e modifica degli attributi sotto apertura esclusiva. Una prima prova con accesso ai soli attributi non garantiva l’esclusività dopo il ripristino dell’attributo. L’identità del file di lock resta la stessa in entrambi i casi.

Questo controllo riguarda i client esatti presenti nel test e va sottoposto a revisione prima di una transizione autorizzata. L’assenza di ingressi storici va verificata prima di riaprire l’accesso. Nessun file o valore canonico è stato modificato.
