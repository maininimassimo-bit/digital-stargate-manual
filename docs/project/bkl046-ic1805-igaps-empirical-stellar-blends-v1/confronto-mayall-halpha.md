# BKL-046 · Riscontro indipendente Mayall Hα per due coppie in IC 1805

Mayall Mosaic I, posa da 50 s del 7 settembre 2007, filtro k1009. Ingressi
`tu455861.fits.fz` (scienza) e `tu455862.fits.fz` (DQM). Il rapporto è
sempre flusso della seconda componente diviso per quello della prima,
nell'ordine Gaia fissato dalla selezione IGAPS.

| Coppia | Separazione | Mayall Hα | IGAPS Hα | Pan-STARRS r |
| --- | ---: | ---: | ---: | ---: |
| 1 | 1,16″ | 0,589–0,598 | 0,650–0,667 | Riferimento a due picchi assente |
| 3 | 2,15″ | 0,325–0,344 | 0,324–0,348 | 0,290–0,305 |

Gli intervalli riportano i risultati dei tre profili analitici. Per la
coppia 3 la differenza Mayall rispetto a IGAPS resta entro l'1,2% a
parità di profilo. Per la coppia 1 Mayall risulta inferiore di circa
il 9–10%. I due strumenti e le epoche sono distinti. Le bande, il
campionamento e il trattamento del rumore differiscono. Senza
incertezze calibrate e una misura del continuo nella banda adeguata,
il riscontro non stabilisce un eccesso di emissione Hα.

La traslazione TNX stimata su stelle Gaia isolate è stata verificata
separatamente su 23 stelle nel CCD 5 e 21 nel CCD 8. L'errore mediano
è sceso rispettivamente da 1,67 a 0,59 pixel e da 1,19 a 0,58 pixel.
La posa da 5 s non ha raggiunto i criteri di segnale del controllo
astrometrico. La DQM ha zero flag nel supporto dei due fit pubblicati.
L'analisi di sensibilità alla soglia addizionale non scarta pixel del
supporto. Il fit usa pesi uniformi e tre forme circolari, Gaussian e
Moffat con beta 2,5 e 4,5.

Le misure per modello e gli SHA-256 dei due riscontri si trovano nel
[file di conoscenza](conoscenza-mayall-halpha-v1.json). Il fascicolo
`BKL046-IGAPS-coppie-Mayall-fotometria-v1.zip` conservato su H: e K:
ha SHA-256 `8681bb5949967b0b14db5c3d483c09ac6f6f4642889a2af51a2d2f91bc804159`.
Prove native e chiusure scientifiche per questo incremento: zero.

[Manuale del mosaico NOIRLab](https://noirlab.edu/science/sites/default/files/media/archives/documents/scidoc1203.pdf)

## Controllo della sovrapposizione con profili stellari osservati

Ho sovrapposto ritagli di stelle Gaia isolate della stessa posa Mayall,
selezionate tra quelle escluse dalla stima della traslazione. Il flusso
iniettato è convenzionale e fissato dopo la normalizzazione dei ritagli.

- Coppia 3, separazione simulata di circa 2,1″. Sulle 11 coppie di
  stelle, in entrambi gli ordini, le mediane dell'errore relativo
  sono da −2,6% a −9,5% secondo il profilo.
- Coppia 1, separazione simulata di circa 1,1″. Sulle 10 coppie,
  le mediane sono da +22,3% a +24,4%, con forte dispersione e
  alcuni errori superiori al 300%.

L'accordo Mayall–IGAPS dell'1,1% per la coppia 3 è inferiore alla
distorsione misurata in questi scenari. La differenza della coppia 1
è compatibile con sensibilità alla sovrapposizione. I test usano
spostamenti interi e lo stesso campo, con due ordini per ogni coppia.
Gli scarti descrivono gli scenari del test e non sono intervalli di
confidenza né correzioni per le misure osservate.

Fascicolo `BKL046-IGAPS-Mayall-iniezioni-profili-v1.zip`, SHA-256
`b6b5e7837f07d090596d841cdc08d161b6e9949e357c9cc8b884c691281263a4`.

## Profilo stellare empirico

Il profilo mediano è stato ricavato da 17 stelle isolate sul CCD 8 e
28 sul CCD 5. I ritagli usati per verificare il recupero dei rapporti
di flusso provengono da stelle tenute fuori dal calcolo del profilo.

| Coppia | Rapporto Hα nella posa da 50 s | Intervallo nei nove scenari di allineamento | Errore mediano nelle iniezioni, empirico / gaussiano |
| --- | ---: | ---: | ---: |
| 1 | 0,541 | 0,468–0,546 | +4,1% / +22,3% |
| 3 | 0,349 | 0,341–0,349 | −1,4% / −2,6% |

Per la coppia 1, anche col profilo empirico un'iniezione supera il
+220% di errore. Lo scarto tra i fit della coppia osservata rientra
nel problema della separazione dei profili. Per la coppia 3 le stime
sono più stabili, ma derivano sempre da una sola posa Mayall. Gli
intervalli rappresentano la sensibilità all'allineamento. La
calibrazione dell'incertezza e la verifica dell'emissione restano
aperte.

[File di conoscenza con valori e impronte](conoscenza-mayall-psf-empirico-v1.json).
I fascicoli H/K per le iniezioni e la posa osservata hanno SHA-256
`8e574462cce0b6881ae5333f8507db1470e624427f3ca25b849639345be7adad` e
`8811cbe2ab20b29e73ba1c35eec0f896a7795d8c404e4dba94488be468811c17`.
