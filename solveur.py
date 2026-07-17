from heuristiques import manhattan
from heuristiques import hamming
import heapq

class Noeud:
    def __init__(self, etat, parent, g, h):
        self.etat = etat
        self.parent = parent
        self.g = g
        self.h = h
        self.f = g + h

def generer_voisins(etat, taille):
    voisins = []
    
    index_zero = etat.index(0)
    ligne = index_zero // taille
    col = index_zero % taille

    mouvements = [(-1,0),(1,0),(0,-1),(0,1)]

    for dl, dc in mouvements:
        nl = ligne + dl
        nc = col + dc

        if 0 <= nl < taille and 0 <= nc < taille:
            nouvel_index = nl * taille + nc

            nouvel_etat = etat.copy()
            nouvel_etat[index_zero], nouvel_etat[nouvel_index] = nouvel_etat[nouvel_index], nouvel_etat[index_zero]

            voisins.append(nouvel_etat)

    return voisins



def calcul_heuristique(etat, heuristique, taille):
    if heuristique == "manhattan":
        return manhattan(etat, taille)
    elif heuristique == "hamming":
        return hamming(etat)
    else:
        raise ValueError("Heuristique inconnue")

def reconstruire_chemin(noeud):
    chemin = []
    while noeud:
        chemin.append(noeud.etat)
        noeud = noeud.parent
    return chemin[::-1]


def resoudre_taquin(etat_initial, taille, heuristique):

    ETAT_FINAL = list(range(1, taille*taille)) + [0]

    open_list = []
    closed_set = set()
    compteur = 0  # pour éviter bug heapq

    h = calcul_heuristique(etat_initial, heuristique, taille)
    noeud_initial = Noeud(etat_initial, None, 0, h)

    heapq.heappush(open_list, (noeud_initial.f, compteur, noeud_initial))
    compteur += 1

    while open_list:
        _, _, courant = heapq.heappop(open_list)

        # ✅ solution trouvée
        if courant.etat == ETAT_FINAL:
            return reconstruire_chemin(courant)

        closed_set.add(tuple(courant.etat))

        for voisin in generer_voisins(courant.etat, taille):

            if tuple(voisin) in closed_set:
                continue

            g = courant.g + 1
            h = calcul_heuristique(voisin, heuristique, taille)

            nouveau = Noeud(voisin, courant, g, h)

            heapq.heappush(open_list, (nouveau.f, compteur, nouveau))
            compteur += 1

    return None