# 30 Dor A826 — controllo del formato LSF e della larghezza attorno a H-alfa

Il log della riduzione ESO 1.6.1 documenta che il caricatore a cubi non ha accettato il profilo LSF della posa cielo. La ricetta ha invece letto le tabelle dei parametri per slice in formato accorpato. La stessa sequenza compare per i profili delle quattro pose scientifiche. Il candidato della posa cielo con data 1 dicembre 2014 e il FITS archivistico delle pose scientifiche presentano entrambe le 24 estensioni CHANnn.SLICE_PARAM attese da quel percorso. I profili dei kit 1.6 e 1.6.2 hanno invece estensioni di tipo immagine. Le release 1.6 e 1.6.2 contengono la stessa implementazione della funzione per i parametri LSF.

Per ogni coppia IFU/slice sono stati associati i coefficienti del parametro di larghezza. Il replay valuta il polinomio registrato nel FITS con riferimento 7000 Å, secondo le release adiacenti alla versione della riduzione. Il confronto non usa i residui del cubo.

| Campione | Lunghezza d’onda in aria | Mediana dello scarto con segno (candidato cielo meno profilo scientifico) | Mediana dello scarto percentuale assoluto |
|---|---:|---:|---:|
| Tutti i 1152 slice | 6568,74 Å | −0,00498 Å | 1,40% |
| I 48 slice dell’IFU 24 | 6568,74 Å | −0,01283 Å | 2,51% |
| Tutti i 1152 slice | 7000 Å | −0,00450 Å | 1,37% |
| I 48 slice dell’IFU 24 | 7000 Å | −0,01341 Å | 2,54% |

Lo scarto quantifica la differenza tra i due file dei parametri. La larghezza del polinomio è uno degli ingressi del kernel e non ne rappresenta direttamente la FWHM. Restano da riprodurre il modello completo del cielo, il ricampionamento e il residuo sul cubo. L’identità byte per byte del candidato con il file storico della posa cielo resta priva di riscontro. Due esecuzioni hanno prodotto lo stesso JSON.

[Provenienza del candidato storico](../bkl046-30dor-a826-lsf-cielo-storico-20261204/README.md)
