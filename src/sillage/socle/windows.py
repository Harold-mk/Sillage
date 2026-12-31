"""Ce que Sillage demande à Windows : thème, message, dossier, fenêtre déjà ouverte."""

import ctypes
import hashlib
import threading
import winreg
from collections.abc import Callable
from ctypes import wintypes
from pathlib import Path

THEME = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
# Là où Microsoft dit de chercher son composant : pour tout le PC, puis pour cette session.
CLIENTS = r"Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
WEBVIEW2 = (
    (winreg.HKEY_LOCAL_MACHINE, rf"SOFTWARE\WOW6432Node\{CLIENTS}"),
    (winreg.HKEY_CURRENT_USER, rf"Software\{CLIENTS}"),
)
DEJA_LA = 183  # ERROR_ALREADY_EXISTS
SANS_LIMITE = 0xFFFFFFFF
TOUS_LES_PROGRAMMES = 0xFFFFFFFF
FENETRE_NORMALE = 1
RENDRE_SA_TAILLE = 9
ECHEC_AU_PLUS = 32  # ShellExecuteW ne lève rien : il rend 32 ou moins

noyau = ctypes.WinDLL("kernel32", use_last_error=True)
noyau.CreateEventW.argtypes = [
    wintypes.LPVOID,
    wintypes.BOOL,
    wintypes.BOOL,
    wintypes.LPCWSTR,
]
noyau.CreateEventW.restype = wintypes.HANDLE
noyau.SetEvent.argtypes = [wintypes.HANDLE]
noyau.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
bureau = ctypes.WinDLL("user32")
bureau.IsIconic.argtypes = [wintypes.HWND]
bureau.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
bureau.SetForegroundWindow.argtypes = [wintypes.HWND]
bureau.AllowSetForegroundWindow.argtypes = [wintypes.DWORD]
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
        rendu = explorateur.ShellExecuteW(
            None, "explore", str(dossier), None, None, FENETRE_NORMALE
        )
        if rendu <= ECHEC_AU_PLUS:
            raise OSError(f"Windows n'ouvre pas le dossier : code {rendu}")


class SignalDeRetour:
    """Un seul Sillage par dossier : le second lancement prévient le premier, puis s'arrête."""

    def __init__(self, dossier: Path) -> None:
        lieu = str(dossier.resolve()).casefold().encode()
        nom = f"Local\\Sillage-{hashlib.sha256(lieu).hexdigest()}"
        self._signal = noyau.CreateEventW(None, False, False, nom)
        self.deja_ouvert = ctypes.get_last_error() == DEJA_LA

    def prevenir(self) -> None:
        """Windows ne laisse passer devant que si le programme lancé par l'utilisateur l'accepte."""
        bureau.AllowSetForegroundWindow(TOUS_LES_PROGRAMMES)
        noyau.SetEvent(self._signal)

    def ecouter(self, revenir: Callable[[], object]) -> None:
        def attendre() -> None:
            while noyau.WaitForSingleObject(self._signal, SANS_LIMITE) == 0:
                revenir()

        threading.Thread(target=attendre, daemon=True).start()


def se_presenter() -> None:
    """La barre des tâches montre l'icône de Sillage, et non celle de Python."""
    explorateur.SetCurrentProcessExplicitAppUserModelID("Sillage")


def ramener_devant(poignee: int) -> None:
    """Remet une fenêtre réduite à sa taille, puis la place devant les autres."""
    if bureau.IsIconic(poignee):
        bureau.ShowWindow(poignee, RENDRE_SA_TAILLE)
    bureau.SetForegroundWindow(poignee)


def _valeur(racine: int, cle: str, nom: str) -> object:
    try:
        with winreg.OpenKey(racine, cle) as ouverte:
            return winreg.QueryValueEx(ouverte, nom)[0]
    except FileNotFoundError:
        return None
