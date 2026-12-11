# BKL-046 · Varianza assoluta con coppie Canon IC 1805 escluse

Il test replica il disegno ASI2600MC su due serie Canon indipendenti, mantenendo la selezione EXIF ISO 800 e tempi esatti da 1 s e 60 s. Cinque coppie brevi e otto coppie lunghe sono valutate escludendo di volta in volta l’intera coppia dalla stima della varianza e della maschera. Le somme di quattro uscite bilineari hanno supporti nativi 3×3 disgiunti. Gli esiti comprendono 2.340 combinazioni di coppia, riquadro, parità e fase.

| Serie a mezzo pixel sui due assi | Escursioni oltre 1,96 sigma con diagonale | Con propagazione dei pesi condivisi | Varianza empirica dalle altre coppie |
| --- | ---: | ---: | ---: |
| Pose scure 1 s | 17,53% | 5,60% | 5,06% |
| Dark 60 s | 17,58% | 5,52% | 5,06% |

Con propagazione dei pesi condivisi, l’errore mediano della varianza è 7,43% e 7,54%, mentre il P95 è 21,04% e 20,48%. Entrambe le serie confermano l’importanza dei pesi condivisi già rilevata su ASI2600MC. I riquadri e le fasi riusano le stesse acquisizioni. Il risultato riguarda pose scure ricampionate offline e lascia aperto NOISE_FLUX/3.

Eseguire `verifica.py` con runtime NumPy, kit Canon `BKL046-CFA-IC1805-v1`, directory del runtime Microsoft con DLL verificata, `protocollo.json` e nuova directory di uscita. Le due repliche hanno prodotto rapporti e dettagli compressi identici.