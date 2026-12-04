"""Rapport quotidien par e-mail : vérifie que les posts du jour sont en ligne
(padelautourdemoi.fr et alex_basktech) et donne les chiffres Instagram.

Lancé chaque soir par GitHub Actions (rapport.yml). Lecture seule sur Instagram :
aucune publication, aucune modification.
"""
import json
import os
from datetime import datetime
from zoneinfo import ZoneInfo

import requests

API = "https://graph.instagram.com/v24.0"
TZ = ZoneInfo("Europe/Paris")
RESEND_KEY = os.environ.get("RESEND_API_KEY", "")
MAIL_TO = os.environ.get("MAIL_TO", "alex@basktech.io")
MAIL_FROM = os.environ.get("MAIL_FROM", "Padel Auto <onboarding@resend.dev>")
REPO_DIR = os.path.dirname(os.path.abspath(__file__))

COMPTES = [
    {
        "nom": "Padel (padelautourdemoi.fr)",
        "uid": os.environ.get("IG_USER_ID", "").strip() or "17841448401427396",
        "token": os.environ.get("IG_ACCESS_TOKEN", "").strip().strip("\"'"),
        "posts": "posts.json",
        "images": "posts",
    },
    {
        "nom": "BaskTech (alex_basktech)",
        "uid": "17841458411785397",
        "token": os.environ.get("IG_TOKEN_BASKTECH", "").strip().strip("\"'"),
        "posts": "basktech/posts.json",
        "images": "basktech/posts",
    },
]


def get(path, token, **params):
    """Appel GET à l'API. Retourne (données, erreur) : une erreur ne fait jamais planter le rapport."""
    params["access_token"] = token
    try:
        r = requests.get(f"{API}/{path}", params=params, timeout=60)
        data = r.json()
    except Exception as e:  # réseau ou JSON invalide
        return None, str(e)
    if r.status_code != 200 or "error" in data:
        msg = data.get("error", {}).get("message", r.text[:200]) if isinstance(data, dict) else r.text[:200]
        return None, msg
    return data, None


def paris(ts):
    return datetime.strptime(ts, "%Y-%m-%dT%H:%M:%S%z").astimezone(TZ)


def stats_post(media_id, token):
    """Chiffres d'un post. Chaque métrique est demandée à part : une métrique refusée n'empêche pas les autres."""
    out = {}
    for metric in ["reach", "saved", "shares", "total_interactions"]:
        data, err = get(f"{media_id}/insights", token, metric=metric)
        if data:
            out[metric] = data["data"][0]["values"][0]["value"] if data.get("data") and data["data"][0].get("values") else data["data"][0].get("value")
        else:
            out[metric] = None
    return out


def rapport_compte(c, aujourdhui):
    lignes = [f"## {c['nom']}", ""]
    if not c["token"]:
        lignes.append("Jeton Instagram absent : compte non contrôlé.\n")
        return lignes, [], None

    # 1. Post prévu aujourd'hui, selon le calendrier du dépôt
    posts = json.load(open(os.path.join(REPO_DIR, c["posts"]), encoding="utf-8"))
    attendu = posts.get(aujourdhui)

    # 2. Posts réellement en ligne
    media, err = get(f"{c['uid']}/media", c["token"],
                     fields="id,timestamp,permalink,caption,like_count,comments_count,media_type", limit=50)
    if err:
        lignes.append(f"Lecture des posts impossible : {err}\n")
        return lignes, [], None
    media = media.get("data", [])

    du_jour = [m for m in media if paris(m["timestamp"]).strftime("%Y-%m-%d") == aujourdhui]
    if attendu is None:
        lignes.append(f"Post du jour : aucun post prévu le {aujourdhui}.")
    elif not du_jour:
        lignes.append(f"Post du jour : NON EN LIGNE (texte prévu, mais aucun post publié aujourd'hui).")
    else:
        m = du_jour[0]
        heure = paris(m["timestamp"]).strftime("%H:%M")
        conforme = (m.get("caption") or "").strip()[:60] == attendu.strip()[:60]
        lignes.append(f"Post du jour : EN LIGNE à {heure} (texte {'conforme' if conforme else 'DIFFÉRENT du calendrier'}).")
        lignes.append(f"Lien : {m.get('permalink', '')}")
    lignes.append("")

    # 3. Chiffres du compte
    profil, _ = get(c["uid"], c["token"], fields="followers_count,media_count")
    if profil:
        lignes.append(f"Abonnés : {profil.get('followers_count', '?')} · Publications : {profil.get('media_count', '?')}")
        lignes.append("")

    # 4. Chiffres par post (30 derniers jours)
    lignes.append("Chiffres par post (30 derniers jours) :")
    lignes.append(f"{'Date':<11}{'Portée':>8}{'Likes':>7}{'Coms':>6}{'Saves':>7}  Début du texte")
    recents = []
    for m in media:
        if (aujourdhui_dt() - paris(m["timestamp"])).days > 30:
            continue
        s = stats_post(m["id"], c["token"])
        recents.append({
            "date": paris(m["timestamp"]).strftime("%d/%m"),
            "portee": s["reach"],
            "likes": m.get("like_count"),
            "coms": m.get("comments_count"),
            "saves": s["saved"],
            "texte": (m.get("caption") or "").replace("\n", " ")[:50],
            "lien": m.get("permalink", ""),
        })
    if not recents:
        lignes.append("  (aucun post sur les 30 derniers jours)")
    for r in sorted(recents, key=lambda x: x["date"]):
        f = lambda v: "n/d" if v is None else str(v)
        lignes.append(f"{r['date']:<11}{f(r['portee']):>8}{f(r['likes']):>7}{f(r['coms']):>6}{f(r['saves']):>7}  {r['texte']}")
    lignes.append("")

    # 5. Le meilleur post (portée, puis likes)
    avec_portee = [r for r in recents if r["portee"] is not None]
    if avec_portee:
        best = max(avec_portee, key=lambda r: (r["portee"], r["likes"] or 0))
        lignes.append(f"Meilleur post jusqu'ici : {best['date']} (portée {best['portee']}, likes {best['likes']}) : {best['texte']}")
        lignes.append(f"Lien : {best['lien']}")
    else:
        lignes.append("Meilleur post : pas encore de chiffres de portée disponibles.")
    lignes.append("")
    return lignes, recents, du_jour


def aujourdhui_dt():
    return datetime.now(TZ)


def envoyer(sujet, texte):
    if not RESEND_KEY:
        print("Pas de RESEND_API_KEY : e-mail non envoyé.")
        print(texte)
        return
    r = requests.post(
        "https://api.resend.com/emails",
        headers={"Authorization": f"Bearer {RESEND_KEY}"},
        json={"from": MAIL_FROM, "to": [MAIL_TO], "subject": sujet, "text": texte},
        timeout=30,
    )
    print("E-mail :", r.status_code, r.text[:200])


def main():
    # Un déclenchement planifié a eu lieu le 4 déc. à 10h30 UTC, en dehors du créneau de 21h UTC (cause non identifiée).
    # Le rapport part donc seulement de 21h à 23h59 heure de Paris ; le déclenchement de 21h UTC suffit.
    if os.environ.get("GITHUB_EVENT_NAME") == "schedule" and not (21 <= datetime.now(TZ).hour <= 23):
        print("Déclenchement hors fenêtre du soir (21h-23h59 Paris) : rapport non envoyé.")
        return
    aujourdhui = aujourdhui_dt().strftime("%Y-%m-%d")
    jour_fr = aujourdhui_dt().strftime("%d/%m/%Y")
    blocs = [f"Rapport Instagram du {jour_fr}", "=" * 40, ""]
    for c in COMPTES:
        lignes, _, _ = rapport_compte(c, aujourdhui)
        blocs += lignes
        blocs.append("")
    blocs.append("Google Analytics : non inclus pour l'instant (pas encore branché sur ce rapport).")
    texte = "\n".join(blocs)
    print(texte)
    envoyer(f"📊 Rapport Instagram du {jour_fr}", texte)


if __name__ == "__main__":
    main()
