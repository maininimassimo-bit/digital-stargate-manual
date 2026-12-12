# Corrispondenza tra esposizioni grezze e InstCal per DECam S12

Per ciascuno dei tre programmi di v519 è stato acquisito il grezzo della stessa esposizione di riferimento. Le ricerche per finestra oraria non avevano restituito prodotti. La ricerca per nome d'archivio ha identificato un solo grezzo pubblico per posa e l'estrazione S12 ha superato DATASUM e CHECKSUM. Le identità FITS di esposizione coincidono con InstCal.

La ricerca fra 36 ritagli e ribaltamenti, su quattro quadranti e tre esposizioni, seleziona sempre la stessa trasformazione. In coordinate array a base zero, il campione InstCal (y, x) corrisponde al grezzo nell'area attiva (y+1, x+1), senza ribaltamenti. Il grezzo attivo misura 4096 × 2048 e InstCal misura 4094 × 2046. Le correlazioni delle caratteristiche locali sono tra 0,9958 e 0,9976, con margine minimo 0,499 rispetto al migliore tra secondo candidato e controllo traslato. Due esecuzioni hanno prodotto lo stesso JSON.

Il controllo identifica la corrispondenza nelle regioni interne delle tre esposizioni e supera il limite della diagnosi basata sui soli header. La verifica presso il bordo e sulle tre pose bersaglio resta aperta. Nessun flat è stato applicato e non è stata effettuata alcuna prova PixInsight.
