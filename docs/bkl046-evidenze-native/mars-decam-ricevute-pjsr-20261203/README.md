# BKL-046 · Ricevute SPFC e MGC consumate dal verificatore

Il componente candidato lega la ricevuta SPFC alla lettura dello XISF e al FITS atteso. Emette il record MGC con le impronte di ricevuta, console e modello e mantiene l’ordine delle osservazioni. Un esito privo di stato nativo, ambiguo o associato a un campo diverso non produce un record accettabile.

In due repliche su NTFS, il verificatore Python della sequenza ha consumato le ricevute generate per Orion e M20. Con console e stati sintetici e senza alcuna regola diagnostica approvata, l’esito di M20 è rimasto NEGATIVE_CAUSE_UNPROVEN. Sei controlli negativi hanno respinto stato incompleto, esito ambiguo e campo difforme.

Questa prova verifica il formato e la correlazione dei record. Devono ancora essere collegati l’acquisizione delle osservazioni dai callback PJSR, i pin statici della prova e la custodia nel launcher nativo. Nessuna elaborazione PixInsight, ammissione canonica o chiusura scientifica.
