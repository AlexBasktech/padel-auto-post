# Mémoire du projet padel-auto-post

État au 2 décembre 2026. À relire au début de chaque session.

## Ce qui tourne
- **Publication** (`publish.yml`) : 9h00, 10h00 et 13h00 heure de Paris (cron en UTC : `0 8`, `0 9`, `0 12`). Le premier déclenchement qui passe publie, les suivants ne font rien. Deux comptes : padelautourdemoi.fr et alex_basktech.
- **Rapport du soir** (`rapport.yml`) : 22h00 heure de Paris (cron `0 21 * * *`). Vérifie les posts du jour, donne les chiffres Instagram (portée, likes, commentaires, saves) et le meilleur post. Envoyé par Resend à alex@basktech.io. Testé le 2 décembre : mail envoyé (réponse 200).
- **Renouvellement des jetons** (`renouveler-jetons.yml`) : le 1er et le 15 du mois.

## Passage à l'heure d'été
Les crons sont en UTC, calés sur l'heure d'hiver. Fin mars, décaler de +1 heure les trois lignes de `publish.yml` et la ligne de `rapport.yml`.

## Secrets GitHub (noms seulement)
- `GH_PAT`, `IG_ACCESS_TOKEN`, `IG_TOKEN_BASKTECH`, `RESEND_API_KEY` (ajouté le 2 décembre).
- Clé Resend en service : `github-actions-rapport-2` (accès envoi). La clé `github-actions-rapport` a été supprimée (jamais utilisée).
- Les valeurs ne sont jamais écrites dans le dépôt ni dans le chat.

## Posts
- Décembre 2026 : posts et visuels du 3 au 31 décembre, pour les deux comptes. Poussés sur `main` (commit `a039e6a`). Le 1er et le 2 décembre n'ont pas de post.
- Visuels : générés avec `outils/gen.py` (padel) et `outils/gen_bt.py` (BaskTech), police Inter (variable, graisses Black et Medium).
- Encadré BaskTech : « Teste-le sur basktech.eus » (choix d'Alex, comme en novembre). La légende renvoie vers basktech.eus/test-visibilite-ia.

## Pièges connus
- Le token Instagram n'a pas encore été testé en conditions réelles au moment de la publication auto : à surveiller le 3 décembre à 9h00.
- L'expéditeur `onboarding@resend.dev` fonctionne tant que `alex@basktech.io` est le compte Resend.
- Google Analytics n'est pas branché sur le rapport (à faire plus tard, compte alexandre.petit1@gmail.com uniquement).
