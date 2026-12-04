"""Serveur web local : Vocea et Prunel envoient leurs ordres ici.

N'écoute que sur 127.0.0.1 : aucun autre ordinateur du réseau ne peut s'en servir.

Adresses (réponses en JSON) :
  GET  /sante                         -> {"ok": true, "version": …}
  GET  /etat                          -> tous les appareils et imprimantes (dernier relevé)
  GET  /appareils/<nom>               -> état lu à l'instant sur l'appareil
  POST /appareils/<nom>/<ordre>       -> ordre : allumer, eteindre, basculer, luminosite,
                                         couleur, blanc, consommation, etat
                                         corps : {"valeur": …, "confirme": false}
  GET  /imprimantes/<nom>             -> état de l'imprimante
  POST /phrase                        -> corps : {"texte": "allume la lumière", "confirme": false}
  POST /comprendre                    -> {"compris": bool, "intention"} SANS rien exécuter
  GET  /listes                        -> noms des appareils, ampoules, imprimantes, couleurs

Chaque POST doit porter l'en-tête « X-Maison: 1 » : une page web ouverte dans le navigateur ne
peut pas l'ajouter sans autorisation, elle ne peut donc pas piloter la maison à votre place.
Réponse d'un ordre : {"ok", "reponse" (phrase à dire), "confirmation" (question, si une
confirmation est demandée : renvoyer le même ordre avec "confirme": true), "etat"}.
"""

from __future__ import annotations

import json
import logging
import socket
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse

from . import __version__
from .maison import Maison

log = logging.getLogger("maison.serveur")

HOTES_AUTORISES = {"127.0.0.1", "localhost"}
TAILLE_MAX = 10_000


def creer_serveur(maison: Maison, port: int, hote: str = "127.0.0.1") -> ThreadingHTTPServer:
    class Gestionnaire(BaseHTTPRequestHandler):
        server_version = f"Maison/{__version__}"

        def log_message(self, format, *args):      # noqa: A002 (nom imposé)
            log.debug("%s - %s", self.address_string(), format % args)

        # -------------------------------------------------- réponses
        def _json(self, code: int, donnees: dict):
            corps = json.dumps(donnees, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(corps)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(corps)

        def _hote_correct(self) -> bool:
            # Protection contre le « DNS rebinding » : une page web qui se ferait passer pour
            # 127.0.0.1 garderait son propre nom dans l'en-tête Host.
            hote_demande = (self.headers.get("Host") or "").rsplit(":", 1)[0].strip("[]")
            return hote_demande in HOTES_AUTORISES

        def _chemin(self) -> list[str]:
            return [unquote(p) for p in urlparse(self.path).path.split("/") if p]

        def _corps(self) -> dict:
            taille = int(self.headers.get("Content-Length") or 0)
            if taille > TAILLE_MAX:
                raise ValueError("corps trop grand")
            if not taille:
                return {}
            donnees = json.loads(self.rfile.read(taille).decode("utf-8"))
            if not isinstance(donnees, dict):
                raise ValueError("objet JSON attendu")
            return donnees

        # -------------------------------------------------- GET
        def do_GET(self):
            if not self._hote_correct():
                return self._json(403, {"ok": False, "reponse": "Hôte refusé."})
            p = self._chemin()
            if p == ["sante"]:
                return self._json(200, {"ok": True, "version": __version__})
            if p == ["etat"]:
                return self._json(200, {"ok": True, **maison.etat_general()})
            if p == ["listes"]:
                return self._json(200, {"ok": True, **maison.listes()})
            if len(p) == 2 and p[0] == "appareils":
                a = maison.trouver(p[1])
                if a is None:
                    return self._json(404, {"ok": False, "reponse": "Appareil inconnu."})
                return self._json(200, {"ok": True, "etat": a.etat()})
            if len(p) == 2 and p[0] == "imprimantes":
                imp = maison.imprimantes.get(p[1])
                if imp is None:
                    return self._json(404, {"ok": False, "reponse": "Imprimante inconnue."})
                return self._json(200, {"ok": True, "etat": imp.etat()})
            return self._json(404, {"ok": False, "reponse": "Adresse inconnue."})

        # -------------------------------------------------- POST
        def do_POST(self):
            # Le corps est lu avant tout refus : sinon Windows coupe parfois la connexion
            # avant que le client ait lu la réponse.
            try:
                corps = self._corps()
                illisible = False
            except (ValueError, UnicodeDecodeError):
                corps, illisible = {}, True
            if not self._hote_correct():
                return self._json(403, {"ok": False, "reponse": "Hôte refusé."})
            if self.headers.get("X-Maison") != "1":
                return self._json(403, {"ok": False, "reponse": "En-tête X-Maison manquant."})
            if illisible:
                return self._json(400, {"ok": False, "reponse": "Demande illisible."})
            confirme = corps.get("confirme") is True
            p = self._chemin()
            if p == ["phrase"]:
                texte = str(corps.get("texte") or "")
                return self._json(200, maison.phrase(texte, confirme).en_dict())
            if p == ["comprendre"]:
                texte = str(corps.get("texte") or "")
                return self._json(200, {"ok": True, **maison.comprendre(texte)})
            if len(p) == 3 and p[0] == "appareils":
                if maison.trouver(p[1]) is None:
                    return self._json(404, {"ok": False, "reponse": "Appareil inconnu."})
                r = maison.executer(p[2], p[1], corps.get("valeur"), confirme)
                return self._json(200, r.en_dict())
            if len(p) == 3 and p[0] == "imprimantes" and p[2] == "etat":
                return self._json(200, maison.executer("impression", p[1]).en_dict())
            return self._json(404, {"ok": False, "reponse": "Adresse inconnue."})

    serveur = ServeurMaison((hote, port), Gestionnaire)
    serveur.daemon_threads = True
    return serveur


class ServeurMaison(ThreadingHTTPServer):
    # Sous Windows, SO_REUSEADDR permettrait à un 2e Maison d'écouter le même port :
    # on demande au contraire l'usage exclusif, pour qu'un 2e lancement échoue proprement.
    allow_reuse_address = False

    def server_bind(self):
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()
