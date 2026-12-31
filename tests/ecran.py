"""Ce qui se mesure sur un écran : contraste, texte coupé, élément actif visible."""

import json
import re

from conftest import Fenetre

ENTOURE = """[document.activeElement, document.activeElement.closest('label')].some(
  (e) => e && getComputedStyle(e).outlineStyle !== 'none'
    && parseFloat(getComputedStyle(e).outlineWidth) >= 2)"""
FONDS = ("--fond-haut", "--fond-milieu", "--fond-bas")
TEXTES = """(() => {
  const lire = (nom) => getComputedStyle(document.querySelector('.page')).getPropertyValue(nom);
  const textes = [];
  const marche = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (marche.nextNode()) {
    const e = marche.currentNode.parentElement;
    if (!marche.currentNode.data.trim() || !e.getClientRects().length) continue;
    const s = getComputedStyle(e), fonds = [];
    for (let p = e; p && !p.matches('.page'); p = p.parentElement)
      fonds.push(getComputedStyle(p).backgroundColor);
    textes.push([marche.currentNode.data.trim(), s.color, fonds, parseFloat(s.fontSize),
      e.scrollWidth > e.clientWidth + 1 && s.overflowX !== 'visible']);
  }
  return { textes, page: NOMS.map(lire), large: document.documentElement.scrollWidth };
})()""".replace("NOMS", json.dumps(FONDS))


def eclat(couleur: tuple[float, ...]) -> float:
    lineaires = [
        c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
        for c in (valeur / 255 for valeur in couleur[:3])
    ]
    return 0.2126 * lineaires[0] + 0.7152 * lineaires[1] + 0.0722 * lineaires[2]


def nombres(couleur: str) -> tuple[float, ...]:
    if couleur.strip().startswith("#"):
        return tuple(int(couleur.strip()[i : i + 2], 16) for i in (1, 3, 5))
    return tuple(float(n) for n in re.findall(r"[\d.]+", couleur))


def contraste(texte: str, fonds: list[str], page: str) -> float:
    """Le contraste d'un texte sur ses surfaces, posées l'une sur l'autre depuis la page."""
    dessous = nombres(page)
    for surface in reversed(fonds):
        rouge, vert, bleu, *reste = nombres(surface)
        voile = reste[0] if reste else 1.0
        dessous = tuple(
            voile * c + (1 - voile) * d for c, d in zip((rouge, vert, bleu), dessous, strict=False)
        )
    clair, fonce = sorted((eclat(nombres(texte)), eclat(dessous)), reverse=True)
    return (clair + 0.05) / (fonce + 0.05)


def controler_l_ecran(fenetre: Fenetre, ou: str) -> None:
    for largeur in (1120, 1440, 1920):
        fenetre.outil(
            "Emulation.setDeviceMetricsOverride",
            width=largeur,
            height=900,
            deviceScaleFactor=1,
            mobile=False,
        )
        vu = fenetre.lire(TEXTES, dict)
        assert vu["large"] <= largeur, f"{ou} : dépasse à {largeur}"
        for texte, couleur, fonds, taille, coupe in vu["textes"]:
            assert not coupe, f"{ou} : « {texte} » est coupé à {largeur}"
            faible = min(contraste(couleur, fonds, page) for page in vu["page"])
            assert faible >= (3 if taille >= 24 else 4.5), f"{ou} : « {texte} » à {faible:.2f}"
