# BKL-046 — Chiusura ordinaria del testimone v619

Computer Use ha letto il terminale e acquisito il frame del testimone, poi ha azionato una volta il controllo Chiudi della stessa finestra. Windows ha confermato PID, FILETIME e HWND prima dell'azione. Il padre ha osservato uscita zero sull'handle originale 704 ms dopo l'azione, prima del timer autonomo di 75 secondi. Il provider ha poi confermato la scomparsa della finestra.

Il verificatore ha respinto PID e HWND diversi, azione fuori tempo, uscita non zero e frame alterato. Il test qualifica il canale WinForms di prova. Rimangono da provare il controllo di chiusura e l'uscita dalla finestra PixInsight in una prenotazione R4 effettiva. Frame, albero e record originali sono archiviati su H:.
