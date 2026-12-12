# BKL-046 · Valutatore differenziale per tre modelli MGC

Il valutatore lega per SHA-256 il manifest, i tre ingressi FITS e il lettore XISF congelati. Rilegge tre modelli Float32 o Float64 non compressi, controlla l’impronta fornita dal chiamante e confronta 1.089 coordinate WCS. Misura l’offset, il guadagno sul gradiente e l’errore RMS spaziale. Sulla differenza delle immagini corrette misura separatamente le ampiezze recuperate delle sorgenti con sigma di 4 e 192 pixel.

| Modelli sintetici riletti da XISF | Errore RMS spaziale relativo | Segnale recuperato a 4 e 192 pixel |
| --- | ---: | ---: |
| Risposta attesa, con offset del modello | circa 0% | 100%, 100% |
| Stessa risposta sul gradiente, con perdita di sorgente | circa 0% | 65%, 65% |
| Modello piatto comune ai tre ingressi | 100% | 100%, 100% |

Il collaudo respinge una SHA-256 errata, un modello con WCS traslato anche se la sua nuova SHA-256 è valida, e un insieme incompleto. La verifica del prodotto è indipendente dai numeri riportati nella console. Il chiamante deve attestare separatamente provenienza, orientamento, unità e identità delle impostazioni native. Il test copre XISF sintetici non compressi con WCS conservato. Per un eventuale modello nativo in un formato diverso serve una rilettura qualificata prima della misura. Non sono state usate uscite PixInsight.

Riproduzione con Python 3.12. Eseguire valuta.py con cartella di uscita vuota, directory Astropy/NumPy, radice H: dell’archivio coordinatore e radice O: che contiene il decoder. Differential.evaluate accetta separatamente i byte e le impronte delle tre uscite.
