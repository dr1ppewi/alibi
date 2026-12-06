"""Un seul thread ouvrier : sérialise les appels réseau et protège Tkinter.

Un thread par appel (version précédente) crée une rafale de requêtes
simultanées : le fournisseur répond 429. Ici, les appels font la queue.
"""
from __future__ import annotations

import queue
import threading
from typing import Any, Callable


class Executeur:
    def __init__(self) -> None:
        self._taches: queue.Queue = queue.Queue()
        self.resultats: queue.Queue = queue.Queue()
        threading.Thread(target=self._boucle, daemon=True).start()

    def soumettre(self, fonction: Callable[..., Any],
                  callback: Callable[[bool, Any], None], *args) -> None:
        self._taches.put((fonction, callback, args))

    def _boucle(self) -> None:
        while True:
            fonction, callback, args = self._taches.get()
            try:
                self.resultats.put((callback, True, fonction(*args)))
            except Exception as erreur:      # remonté tel quel à l'interface
                self.resultats.put((callback, False, erreur))
