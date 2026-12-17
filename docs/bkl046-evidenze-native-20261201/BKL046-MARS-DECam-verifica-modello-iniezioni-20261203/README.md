# BKL-046 · Controlli quantitativi del modello MGC con segnali iniettati

Sul FITS DECam di Orione fissato dal piano sono stati aggiunti un fondo analitico liscio e due segnali gaussiani, con sigma di 4 e 192 pixel. Si confrontano cinque modelli a valori con segno. Le misure usano la proiezione sul fondo noto, l’errore RMS del modello dopo rimozione dell’offset costante e l’ampiezza recuperata di ciascun segnale dopo sottrazione.

| Modello sintetico | Errore RMS del fondo, relativo al fondo iniettato | Ampiezza recuperata, 4 e 192 pixel |
| --- | ---: | ---: |
| Fondo esatto | 0% | 100%, 100% |
| Fondo esatto con offset costante | circa 0% | 100%, 100% |
| Modello a zero | 100% | 100%, 93,2% |
| Segno del fondo invertito | 200% | 100%, 86,4% |
| Fondo quasi esatto con assorbimento dei segnali | 2,74% | 78%, 65% |

La misura del fondo da sola non rileva la perdita dei segnali nel quinto caso. Il rapporto conserva l’offset separato dal profilo spaziale. I risultati riguardano il controllo con verità nota e non costituiscono soglie di accettazione per il risultato MGC nativo. Per applicare il criterio a MGC occorre una prova distinta con ingresso iniettato ammesso e un’uscita nativa autenticata, con convenzione di scala e segno verificata prima della sottrazione.

Riproduzione con Python 3.12, Astropy 7.2.0 e NumPy 2.3.5. Passare a verifica.py una cartella di uscita vuota, il percorso dei pacchetti e la radice dell’archivio fisico H:. Il codice fissa per SHA-256 il FITS e il precedente controllo dei campioni con segno.
