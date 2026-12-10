# BKL-046 DECam v4 — mandati sulla named pipe del servizio ristretto

Su DSG-Shared un servizio SCM temporaneo e ristretto in Sessione 0 ha
consegnato due mandati firmati al client nella sessione interattiva 2
tramite una named pipe Win32 locale. I due lati hanno verificato il PID
fornito dal kernel e l'identita' del processo atteso tramite handle.

Prima di ogni conferma il client ha validato la catena, la firma,
la correlazione con l'azione richiesta e la continuita' di R4. Il
firmatario ha atteso la conferma del mandato di avvio prima di emettere
quello di chiusura. Una rilettura indipendente ha confermato che le impronte
dei due mandati coincidono presso il servizio e l'osservatore. La ricevuta
R4 di replica ha registrato l'uscita del padre con codice 0.

Sono state usate chiavi effimere DPAPI e approvazioni simulate. Il
mandato di avvio era dimostrativo e il testimone Qt era gia' in esecuzione
per fornire la prova grafica. I casi negativi di firma, scadenza, richiesta
estranea e riuso sono stati eseguiti nel verificatore locale. Il rapporto
attesta lo scambio reale dei due mandati validi. Il servizio temporaneo
e' stato rimosso, il registro canonico e' rimasto intatto e PixInsight
non e' stato avviato.
