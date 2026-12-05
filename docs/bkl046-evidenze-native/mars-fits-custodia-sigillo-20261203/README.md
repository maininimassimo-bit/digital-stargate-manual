# BKL-046 · Custodia della copia FITS con checksum

La candidata riusa il verificatore del marker terminale, i blocchi di lettura Windows e il verificatore FITS. La ricevuta del produttore conserva il digest del FITS grezzo. Il riscontro lega alla stessa prenotazione un digest distinto per la copia con checksum. Un secondo processo ha osservato il diniego di scrittura su ricevuta, FITS grezzo e copia. Un marker precedente e un PID produttore estraneo al contesto sono stati respinti.

Il collaudo ha adattato una ricevuta di prova esistente con un FITS privo di checksum, in una directory temporanea. Le evidenze della ricevuta e del processo sono simulate. Il codice non è inserito nel launcher autorizzato. La copia temporanea è stata rimossa dopo il test e la prova nativa richiede ancora ammissione R4.

Per ripetere su DSG-Shared, invocare collauda.py con il runtime Astropy, lo staging MARS v12, custodia-derivato.py e sigillo.py. [Candidata checksum](../mars-fits-sigillo-candidato-20261203/README.md)
