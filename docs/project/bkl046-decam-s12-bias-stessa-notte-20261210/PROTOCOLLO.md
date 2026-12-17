# DECam S12 · bias indipendente fra le rampe opposte

Riprodurre integralmente v455. Selezionare dal catalogo pubblico,
prima della lettura dei pixel, le due esposizioni zero più vicine
prima e dopo ciascuna sequenza, dello stesso programma e notte.
Confrontare rivelatore, geometria, guadagno dichiarato, binning,
FPA e firmware. Registrare separatamente il filtro dei bias.

Sottrarre l'overscan per riga. Per ciascun bias calcolare le
mediane sui blocchi da 16 pixel e centrare la mappa sulla
mediana centrale. Nei bias i valori negativi sono ammessi.
Usare gli stessi blocchi validi per le otto pose flat e tutte le
pose zero. Stimare con la mediana delle singole mappe il bias
della sequenza in salita e di quella in discesa.

In ciascuna direzione di trasferimento stimare il guadagno
dalle quattro pose di una sequenza e prevedere le quattro
dell'altra. Confrontare, sugli stessi blocchi, solo guadagno,
bias fissato dal training e trasportato nel test, bias indipendente
locale a ogni sequenza, e offset stimato dai flat con il guadagno.
Le mappe zero non usano le pose flat di verifica. Riportare P95
dell'errore assoluto frazionario e differenze delle mappe bias
prima/dopo e fra sequenze.

Le pose zero hanno filtro diverso e sono separate dalle pose
flat nel tempo. La prova riguarda la struttura elettronica
misurata nel dominio dei blocchi. Nessuna correzione applicata
ai file scientifici e nessuna esecuzione nativa.
