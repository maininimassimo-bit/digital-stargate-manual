# BKL-046 | Zero fotometrico differenziale per la larghezza della PSF

Il banco riproduce integralmente i fit e la fotometria dei due componenti sulle 29 coppie M20. Per ciascuna visita e larghezza stima la differenza mediana fra magnitudine nominale e magnitudine riscalata sulle stesse 27–30 stelle isolate, disgiunte dai membri delle coppie. Aggiunge la differenza al precedente zero PS1 nominale. Il test mantiene invariati i 287 timbri di verifica, le larghezze e i modelli.

| Separazione | Variazione dello scarto totale con zero comune, globale / locale | Variazione dopo ricalibrazione, globale / locale |
| --- | ---: | ---: |
| 2–3″ | +0,0467 / +0,0488 mag | −0,0141 / −0,0094 mag |
| 3–4,5″ | +0,0540 / +0,0557 mag | +0,0002 / +0,0002 mag |
| 4,5–6″ | +0,0583 / +0,0396 mag | +0,0019 / +0,0019 mag |

Le variazioni sono mediane degli scarti appaiati per coppia rispetto alla PSF nominale. Entrambe le larghezze da donatori passano da sei a dodici coppie su 29 con minore scarto totale rispetto a PS1. Il contrasto fra i membri è invariato. La correzione rimuove gran parte dello scarto mediano del totale, con esiti misti per coppia. Le stesse stelle isolate possono contribuire alla scelta del modello e alla sua scala; non appartengono al campione di verifica. Restano aperti la verifica su un campo indipendente, l'accuratezza assoluta e il confronto nativo.

Per riprodurre, impostare OPENBLAS_NUM_THREADS=1 ed eseguire misura.py con Python -I -S -B passando prima la cartella M20-Coppie-PS1-Donatori-Contrasto-Totale e poi tutti gli argomenti del suo misura.py, con un nuovo percorso JSON assente. [Metadati ZTF](https://irsa.ipac.caltech.edu/docs/program_interface/ztf_metadata.html)
