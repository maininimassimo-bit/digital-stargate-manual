# Controllo a campo ampio sui segnali sopra il fondo

Ripetere il protocollo a campo ampio con una sola variante. Prima della compressione asinh, azzerare il segnale sotto quattro volte la dispersione robusta dal fondo, stimata con MAD. Sottrarre la componente a scala di quattro pixel e applicare la stessa apodizzazione. Mantenere tutte le soglie di correlazione, dominanza del picco e controllo astrometrico del protocollo originale.

Applicare la variante prima al controllo positivo A8 contro la visita 01 da dieci secondi. Eseguire sulle due pose candidate solo se il controllo positivo soddisfa le soglie. Conservare separatamente il risultato del protocollo originale.
