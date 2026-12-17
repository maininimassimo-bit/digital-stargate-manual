# BKL-046 N11B · Collegamento alla finestra Windows originale

L'adattatore riunisce la custodia della ricevuta numerica e della trascrizione con le operazioni Windows sulla finestra associata all'handle originale. Verifica che il lettore della console mantenga lo stesso HWND, PID, data di creazione e sessione. Rifiuta una cattura priva della variazione minima di pixel e passa la chiusura ordinaria al supervisore della finestra originale.

Due repliche in DSG-Shared hanno usato finestre WinForms reali e file su O:. Ogni replica ha verificato i marker, acquisito una BMP da 860 × 165 e osservato l'uscita a zero del testimone originale. La finestra con lo stesso titolo e PID diverso e rimasta aperta. Alterando il registro nel caso negativo, entrambe le repliche hanno fermato l'operazione prima della chiusura.

Il test usa testo e ricevuta numerica sintetici. Il controllo WinForms usa il lettore di un controllo figlio Edit. L'equivalente accessibile nella finestra Qt di PixInsight resta da verificare. La prova non avvia PixInsight, non chiede l'ammissione e non modifica il registro R4 canonico.
