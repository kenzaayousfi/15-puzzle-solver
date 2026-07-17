def manhattan(etat, taille):
    distance = 0
    
    for i in range(len(etat)):
        valeur = etat[i]
        
        if valeur != 0:
            ligne_actuelle = i // taille
            col_actuelle = i % taille

            ligne_finale = (valeur - 1) // taille
            col_finale = (valeur - 1) % taille

            distance += abs(ligne_actuelle - ligne_finale) + abs(col_actuelle - col_finale)
    
    return distance
def hamming(etat):
    compteur = 0
    
    for i in range(len(etat)):
        valeur = etat[i]
        
        # ignorer la case vide
        if valeur != 0:
            
            # position correcte attendue
            if valeur != i + 1:
                compteur += 1
    
    return compteur