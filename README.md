# Maison — la maison pilotée depuis Vocea et Prunel

Logiciel de domotique basique sur Windows, pilotable avec Prunel et Vocea : un petit service
local (un « mini Home Assistant ») qui pilote les appareils de la maison.
Vocea (la voix) et Prunel (le regard) lui envoient leurs ordres.

```
Vocea (voix)     ─┐
Prunel (regard)  ─┼─►  Maison (http://127.0.0.1:8765)  ─►  prises et ampoule Tuya (réseau local)
                  ┘                                    └─►  imprimante K1 (état, lecture seule)
```

- **Tout reste local.** Une seule fois, pour récupérer les clés des appareils, l'outil
  `recuperer_cles` passe par le nuage Tuya. Ensuite, tout se fait sur le réseau de la maison.
- **Service séparé de Vocea** : s'il plante, la dictée continue.
- **Personne d'autre ne peut l'utiliser** : il n'écoute que sur 127.0.0.1, c'est-à-dire sur
  ce PC seulement.

## Installer et lancer

1. `installer.ps1` (déjà fait sur ce PC).
2. Clés des appareils : page http://127.0.0.1:8765/reglages, rubrique « Compte Tuya » (ou
   `outils\recuperer_cles.bat`, la même chose dans une fenêtre à part). Il faut le « code
   utilisateur » de l'application Tuya ou Smart Life (Moi → ⚙ Paramètres → Compte et
   sécurité → Code utilisateur), puis scanner le QR code avec l'application. Cela écrit
   `config\appareils.yaml`. À refaire si un appareil est réappairé (sa clé change alors).
3. `lancer.bat` (en arrière-plan) ou `lancer_console.bat` (avec le journal à l'écran).
   Journal : `logs\maison.log`.
4. Démarrage avec Windows : `demarrage_windows.ps1` (déjà fait sur ce PC ; `-Retirer` pour
   l'enlever). Il lance `demarrer_maison.pyw`, sans fenêtre. Une seule instance : une seconde
   s'arrête d'elle-même.

## Ce qu'il comprend (phrases de Vocea)

| Exemple | Effet |
|---|---|
| « allume la lumière », « éteins la télé » | allume ou éteint un appareil |
| « lumière à 30 % », « baisse la lumière », « lumière au maximum » | luminosité de l'ampoule |
| « lumière en bleu », « lumière blanche », « blanc chaud » | couleur de l'ampoule |
| « combien consomme la télé » | consommation en watts |
| « est-ce que la télé est allumée » | état |
| « où en est l'impression » | état de la K1 |

Le mot-clé « maison » au début de la phrase est accepté et retiré. Un nom mal entendu est
comparé de façon approchée (« télévisions » → télévision).

## Pages web

Dans le navigateur, sur ce PC seulement. Rien n'est chargé d'ailleurs ; grands boutons pour
le regard ; thème sombre.

- http://127.0.0.1:8765/ : la page **Maison**, les mêmes fonctions que la page Maison de
  Prunel. Les appareils, regroupés par pièce. Une prise est un interrupteur (bord vert =
  allumée, watts dessous). Une ampoule ouvre sa page : Allumer / Éteindre, 5 luminosités,
  12 couleurs. Une imprimante donne son état (bord vert pendant une impression). Un appareil
  qui ne répond pas, ou protégé (`interdit`), est grisé. Les questions de Maison s'affichent
  avec « Oui » à gauche et « Non » à droite. Boutons vers la consommation et les réglages.
- http://127.0.0.1:8765/reglages : la page des **réglages**, pour ne plus modifier le
  fichier à la main.
  - **Appareils** : nom, autres noms (alias), genre, pièce, prise mère (`alimente_par`),
    protection (et seuil en watts pour « si elle consomme »), phrase d'avertissement. En
    direct : réglage de l'ampoule, consommation de la prise et lien vers son historique.
  - **Pièces** : créer, renommer, ordonner, supprimer.
  - **Compte Tuya** : code utilisateur, QR code, puis « Ajouter » pour chaque nouvel
    appareil trouvé. Les appareils déjà connus reçoivent leur nouvelle clé et adresse.
    Le bouton « Chercher les appareils qui ne répondent pas » retrouve, sans le nuage, un
    appareil rebranché dont l'adresse a changé (ou qui était débranché lors des clés).

  Maison recharge la configuration aussitôt, sans redémarrer. Seuls les champs réglés sont
  changés : clés, points de données et vos ajouts sont gardés ; l'ancien fichier est copié
  dans `config\appareils.precedent.yaml`. Les clés ne sont jamais envoyées au navigateur.
  La protection de la prise « ordinateur » est **verrouillée** (`verrou: true`) : la page ne
  peut pas la changer, seulement le fichier, à la main. Retirer « interdit » d'un autre
  appareil demande une confirmation (« Oui » actif après 2 secondes et demie).
  Renommer une prise garde son historique de consommation.

## Protections (`config\appareils.yaml`)

- `protection: interdit` : refuse « éteindre ». C'est le réglage par défaut de la prise
  « ordinateur », qui alimente peut-être le PC lui-même.
- `protection: si_consomme` : pose une question Oui / Non avant d'éteindre, seulement si la
  prise consomme plus de `seuil_w` watts (4 par défaut) ou si sa consommation est inconnue.
  C'est le réglage par défaut de la prise « 3D ».
- `protection: confirmer` : pose toujours la question avant d'éteindre.
- `verrou: true` : la protection ne se change pas depuis la page de réglages.
- Une imprimante liée à une prise (`prise: 3D`) qui est en train d'imprimer : on demande
  toujours confirmation avant de couper cette prise.

### Appareils imbriqués

`alimente_par: 3D` indique la prise qui alimente un appareil ou une imprimante. Ici, la
prise 3D alimente la K1 et l'Ender. L'Ender a `type: sans_reseau` : on ne peut pas
l'interroger, son boîtier Wi-Fi ne marche qu'avec Creality Cloud.
- « allume l'Ender » allume la prise 3D.
- « éteins la K1 » coupe la prise 3D, après une question, car l'Ender est coupée aussi.
- Couper la 3D pendant une impression de la K1 demande toujours confirmation.
- « combien consomme la K1 » donne la consommation de la prise 3D.
- Un appareil branché sur une prise éteinte : on allume d'abord la prise.

Le nom, les `alias`, le `genre` (f/m, pour accorder « allumée » / « allumé ») et la `piece`
se règlent dans la page de réglages (ou à la main). Ils sont gardés quand on relit le compte
Tuya.

## Adresses (pour Vocea et Prunel)

Voir l'en-tête de `maison/serveur.py`. En bref :
- `GET /etat` donne l'état de tous les appareils (relevé toutes les 15 s) ;
- `POST /phrase` avec `{"texte": "…"}` exécute une phrase dite ;
- `POST /comprendre` dit si une phrase est un ordre pour la maison, sans rien exécuter ;
- `GET /listes` donne les noms des appareils, des ampoules, des imprimantes et des couleurs ;
- `POST /appareils/<nom>/<ordre>` exécute un ordre venant d'un bouton ;
- `GET /historique` : la page de l'historique de consommation (voir plus bas) ;
- `GET /` et `GET /reglages` : les pages web (voir plus haut).

Chaque `POST` doit avoir l'en-tête `X-Maison: 1` (les pages de Maison l'ajoutent elles-mêmes ;
un en-tête `Origin` d'un autre site est refusé). Quand la réponse contient `confirmation`,
il faut poser la question, puis renvoyer le même ordre avec `"confirme": true`.

## Historique de consommation

À chaque relevé (toutes les 15 s), Maison enregistre la puissance des prises qui la mesurent,
dans `donnees\historique.sqlite3` (personnel, hors de git) : moyenne et maximum par minute
(gardés 31 jours) et par heure (gardés toujours, environ 1 Mo par prise et par an).

La page http://127.0.0.1:8765/historique (navigateur, rien d'extérieur) montre un graphique
par prise, chacun à sa propre échelle, et un tableau : énergie de la période, moyenne,
maximum. Grands boutons : Heure, Jour, Semaine, Mois, Année ; Avant / Après pour reculer ou
avancer d'autant ; Maintenant ; ou deux dates. Un bouton par prise pour la montrer ou la
cacher. La page se met à jour seule toutes les 30 s quand elle montre « jusqu'à maintenant ».
`/historique?prise=télé` ne montre au départ que cette prise (un nom dit suffit ; une
imprimante donne sa prise).

On l'ouvre depuis Prunel (page Maison, bouton « Historique de consommation ») ou avec Vocea
(commandes personnelles « historique de la consommation », « historique de la télé »,
action « lancer » vers cette adresse).

## Tests

```
.venv\Scripts\python.exe -m pytest tests
```

Ces tests utilisent de faux appareils : ils n'ont besoin ni du réseau ni des clés.

## Feuille de route

Fait :
1. ~~Service, phrases, protections, état de la K1.~~
2. ~~Clés des appareils (QR code) et essai réel des prises et des ampoules.~~
3. ~~Vocea : commandes à partie variable et action « domotique » (son + vignette).~~
   Réponse dite à voix haute : plus tard, avec la synthèse vocale de Vocea.
4. ~~Prunel : bouton « Maison » (colonne de raccourcis), page de grands boutons.~~
5. ~~Démarrage avec Windows~~ (corrigé le 04/12/2026 : entrée « activée » de Windows 11).
6. ~~Historique graphique de la consommation (page web, Prunel, Vocea).~~
7. ~~Page web « Maison » (mêmes fonctions que la page Maison de Prunel).~~
8. ~~Page web de réglages : compte Tuya, ajout des appareils, pièces, prise mère,
   protections, édition des appareils.~~ D'autres marques et protocoles un jour.

À faire :
9. **Mode musique des ampoules** (couleur et intensité qui suivent la musique). Les ampoules
   n'ont pas de micro : c'est l'application qui écoute et leur envoie les couleurs. Maison le
   ferait à partir du son joué par l'ordinateur (capture « loopback » de Windows) ; il faut
   une bibliothèque de capture audio (nouvelle dépendance, à décider).
10. Caméra de la K1. Automatismes (couper la prise 3D quand l'impression est finie et la buse
    refroidie). Sonnette lumineuse.
11. Ender-3 V3 (boîtier Creality Wi-Fi) : trouver ce que le boîtier permet en local.

## Licence

MIT : voir `LICENSE`.
