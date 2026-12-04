# BKL-046 — Custodia degli oggetti v571 e v1.146

La capsula locale del publisher contiene 32 file. Il confronto ha calcolato l’identificativo blob Git dai byte di ciascun file e ha verificato quattro alberi Git completi, fissati a commit immutabili. Per ogni corrispondenza sono stati scaricati i blob e confrontati dimensione e SHA-256 con la capsula.

Nove oggetti GaiaXPy sono stati riletti con corrispondenza byte per byte nel ramo della PR #659. Per gli altri 23 file, fra cui il JSON della conoscenza v1.146, non è emerso un blob identico negli alberi esaminati. Il riscontro riguarda i file diretti della capsula. Gli archivi interni, eventuali rappresentazioni in più parti e la storia completa dei rami sono fuori dal perimetro del confronto.

La capsula resta recuperabile dallo storage fisico. La verifica registra zero chiusure scientifiche.
