"""Copie un texte et le relit, sans toucher au presse-papiers de l'utilisateur.

Lancé à part : il se crée une « station » de Windows à lui, qui a son propre presse-papiers.
"""

import ctypes
import sys
from ctypes import wintypes

from sillage.socle.windows import TEXTE, Windows, bureau, noyau

TOUT = 0x10000000  # GENERIC_ALL

bureau.CreateWindowStationW.argtypes = [
    wintypes.LPCWSTR,
    wintypes.DWORD,
    wintypes.DWORD,
    wintypes.LPVOID,
]
bureau.CreateWindowStationW.restype = wintypes.HANDLE
bureau.SetProcessWindowStation.argtypes = [wintypes.HANDLE]
bureau.GetClipboardData.argtypes = [wintypes.UINT]
bureau.GetClipboardData.restype = wintypes.HANDLE

station = bureau.CreateWindowStationW(None, 0, TOUT, None)
if not station or not bureau.SetProcessWindowStation(station):
    sys.exit("pas de station à part : le presse-papiers de l'utilisateur serait remplacé")
Windows().copier(sys.argv[1])
bureau.OpenClipboard(None)
sys.stdout.write(ctypes.wstring_at(noyau.GlobalLock(bureau.GetClipboardData(TEXTE))))
bureau.CloseClipboard()
