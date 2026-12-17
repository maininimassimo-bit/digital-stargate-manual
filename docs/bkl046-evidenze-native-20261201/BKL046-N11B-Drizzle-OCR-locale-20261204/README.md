# BKL-046 N11B · OCR locale per la console Qt

DSG-Shared espone Windows.Media.Ocr con il riconoscitore it-IT. Il collaudo ha usato il motore WinRT locale, immagini sintetiche con font Consolas e confronto letterale delle righe, senza correzioni OCR. Ha provato testo da 14, 18 e 22 pixel su fondo chiaro e scuro. Le immagini erano larghe 2600 pixel, quanto necessario per i marker estesi senza taglio.

I marker completi con UUID e SHA-256 sono risultati difformi in 6 casi su 6. Le due righe con codici numerici brevi sono state riconosciute esattamente in 6 casi su 6. Un codice con una cifra diversa o una riga mancante non ha prodotto corrispondenze in nessuna delle rispettive 6 combinazioni.

Per l'eventuale impiego operativo, i codici brevi dovranno derivare in modo verificabile dai binding completi, con ruoli distinti per inizio e fine. Il registro PJSR custodito conserva i marker completi e tutte le impronte. L'OCR aggiunge una conferma visiva dopo la verifica della finestra originale. La qualifica attuale riguarda immagini sintetiche, font e profilo locali. La console Qt, la cattura reale e la validazione scientifica restano da verificare sotto ammissione.

[API Windows.Media.Ocr](https://learn.microsoft.com/en-us/uwp/api/windows.media.ocr.ocrengine)
