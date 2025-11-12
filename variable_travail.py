# --- Variables de travail ---
from collections import deque
from parametres_backtest import nb_jours_a_analyser, max_paliers, montant_achat

valeur_detenue_US = 0.0
quantite_detenue = 0.0
paire_detenue = False
vente_apres_pct = 2
prix_cible_vente = None
date_achat = None
prix_achat = None
journal_trades = []         # liste de trades clôturés
nb_achats = 0
nb_ventes = 0
FRAIS_KRAKEN = 0.4
rendement_US = 0.0
cout_achat_US = 0.0
jours = deque(maxlen=nb_jours_a_analyser)  # Contient les tuples (date, ouverture, fermeture)
date_analysee = None
ouverture = fermeture = None
compteur_nb_jours_analyses = 0
prochain_palier_prix = None
prix_moyen_pondere = None
nb_paliers_effectues = 0
fin_pause_achat = None
nb_stop_loss = 0
pertes_stop_loss = 0.0
max_drawdown = 0.0
valeur_max_cumulee = 0.0
depenses_brutes_US = 0.0       # somme de TOUT ce que tu as dépensé (achats + frais achat)
max_cout_achat_US = 0.0        # capital max immobilisé simultanément (coût de la position en cours, frais achat inclus)
max_quantite_detenue = 0.0     # taille max de position (en unités)
couts_trades_total = 0.0  # somme des coûts (frais achat inclus) de chaque trade clôturé
capital_initial = (max_paliers + 1) * montant_achat
capital_disponible = capital_initial
