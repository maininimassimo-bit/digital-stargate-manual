# BKL-051 F06 · Intervallo di segnale per il gain della QHY695A

Sono stati riletti 50 flat M51 del 22 marzo, distribuiti in cinque filtri, e i dieci bias storici già fissati. Gli header dei 60 ingressi concordano per camera, gain impostato, offset, modo di lettura e binning. Tutte le 25 coppie flat sono entrate nel confronto. Gli originali su K: e le copie archiviate su H: danno un risultato identico.

A pieno campo le mediane per filtro vanno da 28.758 a 35.891 ADU netti, un intervallo pari al 22,72% della mediana delle cinque serie. Il modello a intercetta libera dà una pendenza apparente di 3,551 ADU/e⁻. Fissando il valore dell'intercetta alla varianza dei bias storici, la pendenza diventa 3,787 ADU/e⁻, circa il 6,6% più alta. Togliendo a turno un filtro, la pendenza del modello libero varia fra 3,453 e 3,636 ADU/e⁻. Il rettangolo centrale conferma la sensibilità all'intercetta. A pieno campo l'intercetta libera è circa 8.028 ADU², contro circa 360 ADU² nel bias storico.

I flat sono concentrati nella parte intermedia della scala e filtro, illuminazione ed esposizione cambiano insieme. Il bias risale a un'altra data. Questi dati quantificano la sensibilità del risultato, ma la calibrazione del gain richiede una serie dedicata a più livelli con dark appaiati e condizioni documentate. [EMVA 1288, metodo photon transfer](https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf#page=10) · [Misura precedente del bias](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/5280a6e6c4712ed3e322ec5e7fd4ebfcfa9e37d0)

I file XISF non sono pubblicati nel repository. La prova non cambia la candidata F06, non qualifica il gain e non avvia PixInsight.
