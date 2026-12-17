# BKL-046 — Riparazione sotto troncamento controllato su IC 1805

Il banco parte dal mosaico diagnostico IGAPS e dalla variante con correzione di offset. Di 19 riquadri disgiunti da 96 × 96 con supporto almeno tre, ne seleziona otto lungo l’intervallo di contrasto. La riduzione a mediane 4 × 4 attenua la dipendenza dai singoli picchi. Il riferimento del banco è il mosaico prima del troncamento artificiale. La variante di offset condivide i dati e non è una posa indipendente.

Il confronto usa due soglie di troncamento e una maschera conosciuta. Guadagno e offset della guida sono stimati sui soli campioni non troncati e lontani dalla maschera, in blocchi alterni. Si confrontano campo troncato, sostituzione rigida e raccordo di un campione.

Con guida senza spostamento imposto, l’RMS mediano del gradiente al bordo, diviso per l’intervallo fra percentili 10 e 90, passa da 0,486 a 0,073 con sostituzione rigida. Con spostamento di 0,75 campioni del mosaico ridotto, la sostituzione rigida porta l’RMS a 0,760. Il raccordo riduce quel peggioramento a 0,584, che resta superiore al campo troncato. L’RMS sul supporto troncato segue lo stesso verso.

La prova usa morfologia osservata, troncamento digitale e spostamenti controllati. Non misura flussi assoluti, saturazione fisica o soglie operative. Un campione del mosaico ridotto copre 4 × 4 campioni del mosaico di partenza. Restano aperti il confronto con guida indipendente e il collaudo PixInsight per SATURATION_BLEND/4.

Riproduzione. Eseguire extended-clip.py passando lo ZIP BKL046-MARS-IC1805-mosaico-diagnostico-v2. Lo script verifica le impronte del pacchetto e del FITS.
