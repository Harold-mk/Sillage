# Sillage

Une application Windows pour suivre et améliorer ses candidatures : dossiers, relances, analyse
d'offres, CV et lettres adaptés, bilan. Un seul utilisateur, aucun serveur : les données restent
sur son PC.

**État : en construction.** La première version est prévue fin janvier 2027.

## Comment c'est fait

- Python pour tout ce qui décide, React et TypeScript pour l'affichage seulement.
- Un monolithe modulaire. Chaque module a quatre couches : règles, cas d'usage, adaptateurs, interface.
- Une base SQLite et du SQL écrit à la main.
- Une spécification validée avant chaque module, puis les tests, puis le code.

## Vérifier le projet

```
uv sync
cd ecrans && npm ci && cd ..
uv run python outils/verifier.py
```

Tous les exemples de ce dépôt sont fictifs.
