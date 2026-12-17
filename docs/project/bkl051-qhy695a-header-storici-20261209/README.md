# BKL-051 F06 · Riscontro degli header storici QHY695A

Sono state rilette le impronte e gli header congelati di 50 flat M51 e 10 bias. Tutti gli XISF riportano lo stesso identificativo della camera, modello 695A-M, gain 15, offset 132, modalità Normale, binning 1×1 e una matrice UInt16 da 2752 × 2160. La temperatura registrata varia da −10,046 a −9,871 °C. Dieci flat e tutti i bias riportano L-Pro.

Su tutti i 60 file, DATE-OBS coincide come ora scritta con la proprietà XISF Observation:Time:Start. Entrambi i campi sono privi di offset orario. Nessuno degli header XISF incorpora l'intero gruppo di schede strutturali del FITS primario. Il confronto storico conferma le impostazioni da cercare nel pilota Eagle. Il pilota deve ancora verificare l'intestazione FITS reale e la fonte dell'ora UTC prima di usare i timestamp per separare le due sessioni.

Il riscontro non contiene l'identificativo della camera. Il confronto usa soltanto immagini storiche e non comporta acquisizioni o prove PixInsight.
