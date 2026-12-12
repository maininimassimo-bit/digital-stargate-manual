# Replica della diagnostica ZTF/Gaia XP

Con Python 3 e NumPy installato, eseguire dalla cartella del fascicolo il comando qui sotto con un nome di output nuovo.

    python -B verifica.py replica.json

La tabella di ingresso contiene le misure effettivamente usate per 566 stelle in due campi. Per ogni stella riporta identificativo Gaia, lunghezza d'onda efficace, flusso sintetico, settore e le tre misure ZTF. Il codice controlla lo SHA-256 della tabella prima di eseguire il calcolo. Il rapporto archiviato ha SHA-256 EFD70C780952E8D21E4E4568234F1EAFF26210F894E3F1CCE670963BD78CF2D3. Il confronto con il rapporto dell'analisi originale ha restituito lo stesso contenuto dopo aver escluso il solo campo con l'impronta di ingresso.

Nel dominio di colore comune, il trasferimento della pendenza PSF da M20 a Orione peggiora il P90 dell'errore assoluto in tutti e quattro i quadranti, da 0,19 a 0,46 punti percentuali. Nel verso opposto, le variazioni spaziano da −0,73 a +0,65 punti percentuali. Il comportamento nei quadranti descrive la variabilità interna ai due campi. La validazione nativa di MARS e la generalizzazione ad altre osservazioni restano aperte.
