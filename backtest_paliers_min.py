from datetime import datetime
from datetime import timedelta
from collections import deque

# --- Paramètres globaux à personnaliser pour la paire ---
max_jours = 4000               # Arrêt automatique après X jours (pour les tests)
fichier = "PYTHUS_30mai2023_30juin2025.txt"
nb_jours_a_analyser = 2     # Nombre de jours utilisés pour le calcul des rendements
signal_achat_initial_pct = -4.0
montant_achat = 50.0
palier_pct = 5.0 
max_paliers = 5
pause_apres_stop_jours = 5

# --- Variables de travail ---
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

# --- Lecture des ticks ---
with open(fichier) as historique:
    for ligne in historique:
        date, heure, prix, volume = ligne.strip().split(',')
        tick_analyse = datetime.strptime(f"{date} {heure}", "%Y-%m-%d %H:%M:%S")
        prix = float(prix)  # Cast en float, sinon erreur dans le deque

        # Premier tick rencontré → initialise la première journée
        if date_analysee is None:
            date_analysee, ouverture = tick_analyse.date(), prix
            
        # Nouveau jour détecté → on clôt la journée précédente
        elif tick_analyse.date() != date_analysee:
            compteur_nb_jours_analyses += 1
            jours.append((date_analysee, ouverture, fermeture if fermeture is not None else ouverture))

            # On démarre une nouvelle journée
            date_analysee, ouverture = tick_analyse.date(), prix

            if len(jours) >= nb_jours_a_analyser:
                rendements_pct = [((fermeture_deque - ouverture_deque) / fermeture_deque) * 100 for _, ouverture_deque, fermeture_deque in jours]
                somme_rendements_pct = sum(rendements_pct)
                #print(f"→ Rendements des {nb_jours_a_analyser} derniers jours: {[f'{r:.2f}%' for r in rendements_pct]}")
                #print(f"→ Somme des {nb_jours_a_analyser} derniers rendements : {somme_rendements_pct:.2f}%")
                
                # 🔹 Déclenchement d'achat si seuil atteint et pas déjà en position
                if (not paire_detenue) and (fin_pause_achat is None or date_analysee >= fin_pause_achat) and (somme_rendements_pct <= signal_achat_initial_pct):
                    quantite_detenue = montant_achat / ouverture
                    cout_achat_US = montant_achat * (1 + FRAIS_KRAKEN/100)
                    depenses_brutes_US += cout_achat_US
                    max_cout_achat_US = max(max_cout_achat_US, cout_achat_US)
                    max_quantite_detenue = max(max_quantite_detenue, quantite_detenue)
                    valeur_detenue_US += montant_achat
                    paire_detenue = True
                    nb_paliers_effectues = 0  # 🔹 on repart le compteur pour la nouvelle position
                    
                    nb_achats += 1
                    date_achat = date_analysee
                    prix_achat = ouverture
                    prochain_palier_prix = prix_achat * (1 - palier_pct/100)

                    # ✅ Prix cible fixé UNE SEULE FOIS à l'achat (frais multiplicatifs)
                    prix_moyen_pondere = prix_achat
                    prix_cible_vente = prix_moyen_pondere * ((1 + FRAIS_KRAKEN/100) * (1 + vente_apres_pct/100)) / (1 - FRAIS_KRAKEN/100)
                    #print(f"🎯 Prix cible de vente pour {vente_apres_pct:.2f}% net (avec frais) : {prix_cible_vente:.6f}")

                    print(f"🟢 ACHAT déclenché: {montant_achat:.2f}$ à {ouverture:.6f} ≈ {quantite_detenue:.6f} unités — {date_analysee}")
                    print(f"Portefeuille: quantite_detenue={quantite_detenue:.6f}, valeur_detenue_US={valeur_detenue_US:.2f}")
                    
                    fin_pause_achat = None

                # Condition d'arrêt (pour les tests)
                if compteur_nb_jours_analyses >= max_jours:
                    print(f"\n✅ Lecture arrêtée après {max_jours} jours.")
                    break


        # 🔹 Vérifie si le prix atteint le prix cible de vente
        if paire_detenue and prix_cible_vente is not None and prix >= prix_cible_vente:
            produit_vente_US = quantite_detenue * prix * (1 - FRAIS_KRAKEN/100)  # net après frais
            gain_US = produit_vente_US - cout_achat_US
            
            rendement_US += gain_US
            valeur_max_cumulee = max(valeur_max_cumulee, rendement_US)
            drawdown_actuel = valeur_max_cumulee - rendement_US
            max_drawdown = max(max_drawdown, drawdown_actuel)
            cout_trade = cout_achat_US
            couts_trades_total += cout_trade
            roi_trade_pct = (gain_US / cout_trade * 100) if cout_trade > 0 else 0.0
            
            nb_ventes += 1

            journal_trades.append({
                "date_achat": date_achat,
                "prix_achat": prix_achat,
                "date_vente": date_analysee,
                "prix_vente": prix,
                "quantite": quantite_detenue,
                "gain_us": gain_US,
                "cout_us": cout_trade,
                "roi_pct": roi_trade_pct
            })

            print(f"🔴 VENTE déclenchée à {prix:.6f} — vendu net: {produit_vente_US:.2f}$ — gain net cycle: {gain_US:.2f}$ — cumul: {rendement_US:.2f}$ — {date_analysee}")

            # reset position
            valeur_detenue_US = 0.0
            quantite_detenue = 0.0
            paire_detenue = False
            prix_cible_vente = None
            cout_achat_US = 0.0
            date_achat = None
            prix_achat = None
            prochain_palier_prix = None
            nb_paliers_effectues = 0
            
        if paire_detenue and (prochain_palier_prix is not None) and (prix <= prochain_palier_prix):
    
            # 🔹 Stop Loss par paliers : si on s'apprête à dépasser la limite -> liquidation immédiate
            if nb_paliers_effectues >= max_paliers:
                produit_vente_US = quantite_detenue * prix * (1 - FRAIS_KRAKEN/100)
                gain_US = produit_vente_US - cout_achat_US
                
                rendement_US += gain_US
                valeur_max_cumulee = max(valeur_max_cumulee, rendement_US)
                drawdown_actuel = valeur_max_cumulee - rendement_US
                max_drawdown = max(max_drawdown, drawdown_actuel)
                cout_trade = cout_achat_US
                couts_trades_total += cout_trade
                roi_trade_pct = (gain_US / cout_trade * 100) if cout_trade > 0 else 0.0
                                
                nb_ventes += 1
                journal_trades.append({
                    "date_achat": date_achat,
                    "prix_achat": prix_achat,
                    "date_vente": date_analysee,
                    "prix_vente": prix,
                    "quantite": quantite_detenue,
                    "gain_us": gain_US,
                    "cout_us": cout_trade,
                    "roi_pct": roi_trade_pct
                })
                print(f"⛔ Stop Loss (max paliers atteint) — VENTE à {prix:.6f} — gain net: {gain_US:.2f}$ — cumul: {rendement_US:.2f}$ — {date_analysee}")
                
                nb_stop_loss += 1
                if gain_US < 0:
                    pertes_stop_loss += abs(gain_US)
                    
                # reset position
                valeur_detenue_US = 0.0
                quantite_detenue = 0.0
                paire_detenue = False
                prix_cible_vente = None
                cout_achat_US = 0.0
                date_achat = None
                prix_achat = None
                prochain_palier_prix = None
                nb_paliers_effectues = 0
                fin_pause_achat = date_analysee + timedelta(days=pause_apres_stop_jours)
                continue  # ✅ on sort du tick courant, aucun DCA derrière

            else:
                # 🔸 DCA (1 seul achat de palier sur ce tick)
                q = montant_achat / prix
                quantite_detenue += q
                valeur_detenue_US += montant_achat
                cout_achat_US += montant_achat * (1 + FRAIS_KRAKEN/100)
                depenses_brutes_US += (montant_achat * (1 + FRAIS_KRAKEN/100))
                max_cout_achat_US = max(max_cout_achat_US, cout_achat_US)
                max_quantite_detenue = max(max_quantite_detenue, quantite_detenue)
                nb_achats += 1

                # 🔸 Mise à jour PMP et cible de vente basée sur la PMP
                prix_moyen_pondere = ((quantite_detenue - q) * prix_moyen_pondere + q * prix) / quantite_detenue
                prix_cible_vente = prix_moyen_pondere * ((1 + FRAIS_KRAKEN/100) * (1 + vente_apres_pct/100)) / (1 - FRAIS_KRAKEN/100)

                print(f"🟡 DCA: {montant_achat:.2f}$ à {prix:.6f} (≈ {q:.6f} u) — palier atteint: {prochain_palier_prix if prochain_palier_prix is not None else 'N/A'}")
                prochain_palier_prix *= (1 - palier_pct/100)
                nb_paliers_effectues += 1


        # Mise à jour de la fermeture (dernier tick du jour en cours)
        fermeture = prix

print("\n" + "="*50)
print("===== RÉSUMÉ BACKTEST =====")
nb_trades = len(journal_trades)
wins = sum(1 for t in journal_trades if t["gain_us"] > 0)
losses = nb_trades - wins
taux_reussite = (wins / nb_trades * 100) if nb_trades else 0.0
gain_total = rendement_US
gain_moyen = (gain_total / nb_trades) if nb_trades else 0.0
roi_sur_depenses = (gain_total / depenses_brutes_US * 100) if depenses_brutes_US > 0 else 0.0
roi_sur_capital_max = (gain_total / max_cout_achat_US * 100) if max_cout_achat_US > 0 else 0.0
roi_global_pct = (gain_total / couts_trades_total * 100) if couts_trades_total > 0 else 0.0

print(f"Transactions (achats): {nb_achats}")
print(f"Transactions (ventes): {nb_ventes}")
print(f"Trades clôturés     : {nb_trades}")
print(f"Taux de réussite    : {taux_reussite:.2f}%")
print(f"Gain total (US$)    : {gain_total:.2f}$")
print(f"Gain moyen / trade  : {gain_moyen:.2f}$")
print(f"Max Drawdown (US$)  : {max_drawdown:.2f}$")
print(f"Stop Loss déclenchés: {nb_stop_loss}")
print(f"Pertes via StopLoss : {pertes_stop_loss:.2f}$")
print(f"Capital max immobilisé: {max_cout_achat_US:.2f}$")
print(f"Taille max position   : {max_quantite_detenue:.6f} unités")
print(f"ROI sur capital max   : {roi_sur_capital_max:.2f}%")
print(f"ROI global (sur coût) : {roi_global_pct:.2f}%")
print("="*50)

# (facultatif) petit tableau des trades
if nb_trades:
    print("\nDÉTAIL DES TRADES\n")

    # Largeurs des colonnes (peuvent être ajustées si tu veux plus d'espace)
    w_date = 12
    w_prix = 12
    w_date_vente = 14
    w_prix_vente = 12
    w_quantite = 12
    w_gain = 12

    header = (
        f"{'Date achat':^{w_date}} "
        f"{'Prix achat':^{w_prix}} "
        f"{'Date vente':^{w_date_vente}} "
        f"{'Prix vente':^{w_prix_vente}} "
        f"{'Quantité':^{w_quantite}} "
        f"{'Gain ($US)':^{w_gain}}"
    )
    print(header)
    print("-" * len(header))

    for t in journal_trades:
        print(
            f"{str(t['date_achat']):^{w_date}} "
            f"{t['prix_achat']:^{w_prix}.6f} "
            f"{str(t['date_vente']):^{w_date_vente}} "
            f"{t['prix_vente']:^{w_prix_vente}.6f} "
            f"{t['quantite']:^{w_quantite}.6f} "
            f"{t['gain_us']:^{w_gain}.2f}"
        )


