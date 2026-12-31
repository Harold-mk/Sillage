"""Ce que Sillage demande à Windows : thème, message, dossier, site, copie, fenêtre ouverte."""

import ctypes
import hashlib
import threading
import time
import winreg
from collections.abc import Callable
from ctypes import wintypes
from pathlib import Path

import webview

from sillage.socle import fenetre

THEME = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
# Là où Microsoft dit de chercher son composant : pour tout le PC, puis pour cette session.
CLIENTS = r"Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
WEBVIEW2 = (
    (winreg.HKEY_LOCAL_MACHINE, rf"SOFTWARE\WOW6432Node\{CLIENTS}"),
    (winreg.HKEY_CURRENT_USER, rf"Software\{CLIENTS}"),
)
SANS_LIMITE = 0xFFFFFFFF
LA_PLACE = {0, 0x80}  # libre, ou laissée par un Sillage arrêté brutalement
REVENUE = 1
DEMANDES, ATTENTE = 60, 500  # 60 fois une demi-seconde
TOUS_LES_PROGRAMMES = 0xFFFFFFFF
FENETRE_NORMALE = 1
RENDRE_SA_TAILLE = 9
ECHEC_AU_PLUS = 32  # ShellExecuteW ne lève rien : il rend 32 ou moins
TEXTE = 13  # le seul format que Sillage met dans le presse-papiers
DEPLACABLE = 2  # ce que Windows exige pour la mémoire qu'on lui confie
ESSAIS_DE_COPIE, ENTRE_DEUX = 20, 0.05  # un autre programme tient parfois le presse-papiers

noyau = ctypes.WinDLL("kernel32", use_last_error=True)
noyau.CreateEventW.argtypes = [
    wintypes.LPVOID,
    wintypes.BOOL,
    wintypes.BOOL,
    wintypes.LPCWSTR,
]
noyau.CreateEventW.restype = wintypes.HANDLE
noyau.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
noyau.CreateMutexW.restype = wintypes.HANDLE
noyau.ReleaseMutex.argtypes = [wintypes.HANDLE]
noyau.SetEvent.argtypes = [wintypes.HANDLE]
noyau.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
noyau.WaitForMultipleObjects.argtypes = [
    wintypes.DWORD,
    ctypes.POINTER(wintypes.HANDLE),
    wintypes.BOOL,
    wintypes.DWORD,
]
noyau.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
noyau.GlobalAlloc.restype = wintypes.HGLOBAL
noyau.GlobalLock.argtypes = [wintypes.HGLOBAL]
noyau.GlobalLock.restype = wintypes.LPVOID
noyau.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
bureau = ctypes.WinDLL("user32")
bureau.IsIconic.argtypes = [wintypes.HWND]
bureau.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
bureau.SetForegroundWindow.argtypes = [wintypes.HWND]
bureau.AllowSetForegroundWindow.argtypes = [wintypes.DWORD]
bureau.OpenClipboard.argtypes = [wintypes.HWND]
bureau.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
bureau.SetClipboardData.restype = wintypes.HANDLE
explorateur = ctypes.WinDLL("shell32")
explorateur.ShellExecuteW.restype = ctypes.c_ssize_t


class Windows:
    """Le vrai Windows. Les tests en donnent un autre."""

    def en_sombre(self) -> bool:
        return _valeur(winreg.HKEY_CURRENT_USER, THEME, "AppsUseLightTheme") == 0

    def webview2_present(self) -> bool:
        versions = [_valeur(racine, cle, "pv") for racine, cle in WEBVIEW2]
        return any(version not in {None, "", "0.0.0.0"} for version in versions)  # noqa: S104

    def dire(self, titre: str, texte: str) -> None:
        """Un message de Windows, quand Sillage ne peut pas ouvrir sa fenêtre."""
        bureau.MessageBoxW(None, texte, titre, 0)

    def ouvrir_dossier(self, dossier: Path) -> None:
        _lancer("explore", str(dossier), "le dossier")

    def ouvrir_site(self, adresse: str) -> None:
        """Dans le navigateur habituel. Celui qui appelle garantit que c'est un site."""
        _lancer("open", adresse, "le site")

    def choisir_fichier(self) -> Path | None:
        """Rien si l'utilisateur renonce."""
        return fenetre.demander_un_fichier(webview.FileDialog.OPEN)

    def choisir_ou_enregistrer(self, nom: str) -> Path | None:
        return fenetre.demander_un_fichier(webview.FileDialog.SAVE, nom)

    def fichier_depose(self) -> Path | None:
        """Le dernier fichier lâché sur la page."""
        return fenetre.fichier_depose()

    def copier(self, texte: str) -> None:
        """Dans le presse-papiers. La page ne le peut pas : elle n'a pas d'adresse sûre."""
        contenu = ctypes.create_unicode_buffer(texte)
        for _ in range(ESSAIS_DE_COPIE):
            if bureau.OpenClipboard(None):
                break
            time.sleep(ENTRE_DEUX)
        else:
            raise OSError("un autre programme tient le presse-papiers")
        try:
            bureau.EmptyClipboard()
            memoire = noyau.GlobalAlloc(DEPLACABLE, ctypes.sizeof(contenu))
            ctypes.memmove(noyau.GlobalLock(memoire), contenu, ctypes.sizeof(contenu))
            noyau.GlobalUnlock(memoire)
            if not bureau.SetClipboardData(TEXTE, memoire):  # la mémoire est alors à Windows
                raise OSError("Windows refuse la copie")
        finally:
            bureau.CloseClipboard()


class SignalDeRetour:
    """Un seul Sillage par dossier : le second lancement ramène sa fenêtre, ou prend sa place."""

    def __init__(self, dossier: Path) -> None:
        lieu = str(dossier.resolve()).casefold().encode()
        nom = f"Local\\Sillage-{hashlib.sha256(lieu).hexdigest()}"
        self._place = noyau.CreateMutexW(None, False, nom)
        self._demande = noyau.CreateEventW(None, False, False, f"{nom}-demande")
        self._reponse = noyau.CreateEventW(None, False, False, f"{nom}-reponse")

    def prendre_la_place(self) -> bool:
        """Faux si la fenêtre déjà ouverte est revenue. Si elle se ferme, attend sa fin."""
        if self._attendre(0) in LA_PLACE:  # sinon, efface une ancienne réponse restée là
            return True
        # Windows ne laisse passer devant que si le programme lancé par l'utilisateur l'accepte.
        bureau.AllowSetForegroundWindow(TOUS_LES_PROGRAMMES)
        for _ in range(DEMANDES):
            noyau.SetEvent(self._demande)
            rendu = self._attendre(ATTENTE)
            if rendu in LA_PLACE or rendu == REVENUE:
                return rendu != REVENUE
        raise TimeoutError("le Sillage déjà ouvert ne répond pas")

    def rendre_la_place(self) -> None:
        noyau.ReleaseMutex(self._place)

    def ecouter(self, revenir: Callable[[], bool]) -> None:
        """« revenir » rend faux si la fenêtre est fermée : le second lancement attend alors."""

        def attendre() -> None:
            while noyau.WaitForSingleObject(self._demande, SANS_LIMITE) == 0:
                if revenir():
                    noyau.SetEvent(self._reponse)

        threading.Thread(target=attendre, daemon=True).start()

    def _attendre(self, millisecondes: int) -> int:
        """Ce qui arrive en premier : la place, la réponse de la fenêtre ouverte, ou rien."""
        deux = (wintypes.HANDLE * 2)(self._place, self._reponse)
        return int(noyau.WaitForMultipleObjects(2, deux, False, millisecondes))


def se_presenter() -> None:
    """La barre des tâches montre l'icône de Sillage, et non celle de Python."""
    explorateur.SetCurrentProcessExplicitAppUserModelID("Sillage")


def ramener_devant(poignee: int) -> None:
    """Remet une fenêtre réduite à sa taille, puis la place devant les autres."""
    if bureau.IsIconic(poignee):
        bureau.ShowWindow(poignee, RENDRE_SA_TAILLE)
    bureau.SetForegroundWindow(poignee)


def _lancer(verbe: str, quoi: str, nom: str) -> None:
    rendu = explorateur.ShellExecuteW(None, verbe, quoi, None, None, FENETRE_NORMALE)
    if rendu <= ECHEC_AU_PLUS:
        raise OSError(f"Windows n'ouvre pas {nom} : code {rendu}")


def _valeur(racine: int, cle: str, nom: str) -> object:
    try:
        with winreg.OpenKey(racine, cle) as ouverte:
            return winreg.QueryValueEx(ouverte, nom)[0]
    except FileNotFoundError:
        return None
