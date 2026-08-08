# -*- coding: utf-8 -*-
"""
FiveM Natives - Plugin Flow Launcher
=====================================

Permet de rechercher les natives FiveM/GTA V (par nom, namespace, mot-clé de
description ou hash) directement depuis Flow Launcher, avec leur signature
(paramètres / valeur de retour) et leur description telle que publiée sur
https://docs.fivem.net/natives/

Source des données : https://runtime.fivem.net/doc/natives.json
(c'est le fichier JSON officiel qui alimente docs.fivem.net/natives/)

Ce plugin n'a AUCUNE dépendance externe : uniquement la bibliothèque
standard de Python (json, urllib, ctypes...), car Flow Launcher n'installe
pas automatiquement le requirements.txt des plugins Python.

Utilisation dans Flow Launcher :
    fx get entity coords          -> recherche par nom
    fx PLAYER                     -> recherche par namespace
    fx 0x1647F1CB                 -> recherche par hash
    fx routing bucket             -> recherche dans les descriptions
    fx refresh                    -> force la mise à jour du cache local

Entrée  -> ouvre la page de documentation officielle du native
Clic droit / menu contextuel -> copier le nom, le hash, ou un extrait
d'appel Lua, ou ouvrir la doc.
"""

import ctypes
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
import webbrowser

NATIVES_URL = "https://runtime.fivem.net/doc/natives.json"
DOC_BASE_URL = "https://docs.fivem.net/natives/?_"

PLUGIN_DIR = os.path.dirname(os.path.abspath(__file__))
CACHE_FILE = os.path.join(PLUGIN_DIR, "natives_cache.json")
CACHE_MAX_AGE_SECONDS = 7 * 24 * 60 * 60  # 7 jours
DOWNLOAD_TIMEOUT = 20  # secondes

MAX_RESULTS = 40

# Regex pour nettoyer un peu le markdown des descriptions avant affichage
_CODE_BLOCK_RE = re.compile(r"```.*?```", re.DOTALL)
_INLINE_CODE_RE = re.compile(r"`([^`]*)`")
_MD_LINK_RE = re.compile(r"\[([^\]]*)\]\([^)]*\)")
_WHITESPACE_RE = re.compile(r"\s+")


# ---------------------------------------------------------------------- #
# Mini client JSON-RPC (protocole utilisé par Flow Launcher pour les
# plugins Python) - aucune dépendance externe requise.
#
# Flow Launcher lance le script avec la requête JSON en argv[1] et lit la
# réponse JSON sur stdout, de la forme {"result": ...}.
# ---------------------------------------------------------------------- #
class FlowLauncher:
    def __init__(self):
        rpc_request = self._receive()
        method = rpc_request.get("method", "query")
        parameters = rpc_request.get("parameters", [])
        self.settings = rpc_request.get("settings") or {}

        func = getattr(self, method, None)
        result = func(*parameters) if func is not None else []
        if result is None:
            result = True

        json.dump({"result": result}, sys.stdout)

    @staticmethod
    def _receive():
        try:
            return json.loads(sys.argv[1])
        except (IndexError, json.JSONDecodeError):
            return {"method": "query", "parameters": [""]}


def _clean_description(desc):
    """Transforme une description markdown en texte simple sur une ligne."""
    if not desc:
        return ""
    desc = _CODE_BLOCK_RE.sub(" ", desc)
    desc = _MD_LINK_RE.sub(r"\1", desc)
    desc = _INLINE_CODE_RE.sub(r"\1", desc)
    desc = _WHITESPACE_RE.sub(" ", desc).strip()
    return desc


def _format_params(params):
    parts = []
    for p in params or []:
        ptype = p.get("type", "Any")
        pname = p.get("name", "")
        parts.append(f"{ptype} {pname}".strip())
    return ", ".join(parts)


def _build_index(raw):
    """Aplati le JSON {namespace: {hash: entry}} en une liste indexable."""
    index = []
    for ns, natives in raw.items():
        if not isinstance(natives, dict):
            continue
        for native_hash, entry in natives.items():
            name = entry.get("name") or native_hash
            params = entry.get("params", [])
            results = entry.get("results", "void")
            description = _clean_description(entry.get("description", ""))
            full_hash = entry.get("hash", native_hash)
            jhash = entry.get("jhash", "")
            aliases = entry.get("aliases", [])

            search_blob = " ".join(
                filter(
                    None,
                    [
                        name,
                        ns,
                        description,
                        full_hash,
                        jhash,
                        " ".join(aliases) if aliases else "",
                    ],
                )
            ).lower()

            index.append(
                {
                    "name": name,
                    "ns": ns,
                    "hash": full_hash,
                    "jhash": jhash,
                    "params": _format_params(params),
                    "results": results,
                    "description": description,
                    "search_blob": search_blob,
                }
            )
    return index


def _download_natives():
    req = urllib.request.Request(
        NATIVES_URL, headers={"User-Agent": "FlowLauncher-FiveMNatives/1.0"}
    )
    with urllib.request.urlopen(req, timeout=DOWNLOAD_TIMEOUT) as resp:
        raw_bytes = resp.read()
    return json.loads(raw_bytes.decode("utf-8"))


def _save_cache(raw):
    payload = {"fetched_at": time.time(), "raw": raw}
    tmp_path = CACHE_FILE + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(payload, f)
    os.replace(tmp_path, CACHE_FILE)


def _load_cache():
    if not os.path.exists(CACHE_FILE):
        return None
    try:
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return None


def _set_clipboard_text(text):
    """Copie du texte dans le presse-papiers Windows via ctypes (sans pyperclip)."""
    if not sys.platform.startswith("win"):
        return False

    CF_UNICODETEXT = 13
    GMEM_MOVEABLE = 0x0002

    text = str(text)
    data = text.encode("utf-16-le") + b"\x00\x00"

    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32

    if not user32.OpenClipboard(0):
        return False
    try:
        user32.EmptyClipboard()
        h_mem = kernel32.GlobalAlloc(GMEM_MOVEABLE, len(data))
        if not h_mem:
            return False
        p_mem = kernel32.GlobalLock(h_mem)
        ctypes.memmove(p_mem, data, len(data))
        kernel32.GlobalUnlock(h_mem)
        user32.SetClipboardData(CF_UNICODETEXT, h_mem)
    finally:
        user32.CloseClipboard()
    return True


class FiveMNatives(FlowLauncher):
    def __init__(self):
        self.natives = []
        self.last_fetched_at = None
        self.load_error = None

        self._init_data()
        super().__init__()

    # ------------------------------------------------------------------ #
    # Chargement / mise à jour des données
    # ------------------------------------------------------------------ #
    def _init_data(self):
        cache = _load_cache()
        needs_download = cache is None

        if cache is not None:
            self.natives = _build_index(cache["raw"])
            self.last_fetched_at = cache.get("fetched_at")
            age = time.time() - (self.last_fetched_at or 0)
            needs_download = age > CACHE_MAX_AGE_SECONDS

        if not needs_download:
            return

        try:
            raw = _download_natives()
            _save_cache(raw)
            self.natives = _build_index(raw)
            self.last_fetched_at = time.time()
            self.load_error = None
        except Exception as exc:  # noqa: BLE001
            # Si le téléchargement échoue mais qu'on a un cache existant
            # (même périmé), on continue avec celui-ci.
            self.load_error = str(exc)

    # ------------------------------------------------------------------ #
    # Recherche
    # ------------------------------------------------------------------ #
    @staticmethod
    def _normalize_hash(term):
        t = term.strip().lower()
        if t.startswith("0x"):
            t = t[2:]
        return t

    def _score(self, item, terms, raw_query_lower):
        name_lower = item["name"].lower()

        if name_lower == raw_query_lower:
            return 1000
        if name_lower.startswith(raw_query_lower):
            return 900
        if raw_query_lower and raw_query_lower in name_lower:
            return 800

        score = 0
        for term in terms:
            if term in name_lower:
                score += 40
            elif term in item["ns"].lower():
                score += 15
            elif term in item["search_blob"]:
                score += 5
            else:
                return -1  # un des mots ne matche nulle part -> exclu
        return score

    def _search(self, query):
        query = query.strip()
        if not query:
            return self.natives[:MAX_RESULTS]

        raw_query_lower = query.lower()
        hash_term = self._normalize_hash(query)

        # Recherche directe par hash (complet ou jhash)
        if re.fullmatch(r"[0-9a-f]{4,16}", hash_term):
            hash_matches = [
                n
                for n in self.natives
                if hash_term in n["hash"].lower() or hash_term in n["jhash"].lower()
            ]
            if hash_matches:
                return hash_matches[:MAX_RESULTS]

        terms = [t for t in raw_query_lower.split() if t]
        scored = []
        for item in self.natives:
            s = self._score(item, terms, raw_query_lower)
            if s > 0:
                scored.append((s, item))

        scored.sort(key=lambda x: (-x[0], x[1]["name"]))
        return [item for _, item in scored[:MAX_RESULTS]]

    # ------------------------------------------------------------------ #
    # API Flow Launcher
    # ------------------------------------------------------------------ #
    def query(self, query=""):
        if self.load_error and not self.natives:
            return [
                {
                    "Title": "Impossible de télécharger la liste des natives",
                    "SubTitle": f"{self.load_error} — vérifiez votre connexion, puis relancez la recherche.",
                    "IcoPath": "Images/icon.png",
                    "JsonRPCAction": {"method": "refresh_cache", "parameters": []},
                }
            ]

        q_lower = query.strip().lower()
        if q_lower in ("refresh", "actualiser", "maj", "update"):
            return [self._refresh_item()]

        results = self._search(query)

        items = []
        for n in results:
            subtitle_parts = [n["ns"]]
            signature = f"({n['params']}) -> {n['results']}"
            subtitle_parts.append(signature)
            if n["description"]:
                desc = n["description"]
                if len(desc) > 130:
                    desc = desc[:127] + "..."
                subtitle_parts.append(desc)
            else:
                subtitle_parts.append("Pas de description officielle disponible.")

            doc_url = DOC_BASE_URL + n["hash"]

            items.append(
                {
                    "Title": n["name"],
                    "SubTitle": "  •  ".join(subtitle_parts),
                    "IcoPath": "Images/icon.png",
                    "JsonRPCAction": {
                        "method": "open_url",
                        "parameters": [doc_url],
                    },
                    "ContextData": [
                        n["name"],
                        n["hash"],
                        doc_url,
                        signature,
                    ],
                }
            )

        if not items:
            items.append(
                {
                    "Title": f"Aucune native trouvée pour « {query} »",
                    "SubTitle": "Essayez un autre mot-clé, un namespace (ex: PED, VEHICLE) ou un hash (0x...).",
                    "IcoPath": "Images/icon.png",
                }
            )

        if not query.strip():
            items.append(self._refresh_item())

        return items

    def _refresh_item(self):
        if self.last_fetched_at:
            age_days = (time.time() - self.last_fetched_at) / 86400
            sub = f"Base locale de {len(self.natives)} natives, mise à jour il y a {age_days:.1f} jour(s)."
        else:
            sub = "Aucune base locale pour le moment."
        return {
            "Title": "Actualiser la base de donnees des natives",
            "SubTitle": sub,
            "IcoPath": "Images/icon.png",
            "JsonRPCAction": {"method": "refresh_cache", "parameters": []},
        }

    def context_menu(self, data):
        if not data or len(data) < 4:
            return []
        name, native_hash, doc_url, signature = data
        return [
            {
                "Title": "Ouvrir la documentation officielle",
                "SubTitle": doc_url,
                "IcoPath": "Images/icon.png",
                "JsonRPCAction": {"method": "open_url", "parameters": [doc_url]},
            },
            {
                "Title": "Copier le nom du native",
                "SubTitle": name,
                "IcoPath": "Images/icon.png",
                "JsonRPCAction": {"method": "copy_text", "parameters": [name]},
            },
            {
                "Title": "Copier le hash",
                "SubTitle": native_hash,
                "IcoPath": "Images/icon.png",
                "JsonRPCAction": {"method": "copy_text", "parameters": [native_hash]},
            },
            {
                "Title": "Copier un appel type (Lua)",
                "SubTitle": f"{name}{signature}",
                "IcoPath": "Images/icon.png",
                "JsonRPCAction": {
                    "method": "copy_text",
                    "parameters": [f"{name}({signature.split('(', 1)[-1].rsplit(')', 1)[0]})"],
                },
            },
        ]

    # ------------------------------------------------------------------ #
    # Actions
    # ------------------------------------------------------------------ #
    def open_url(self, url):
        webbrowser.open(url)
        return True

    def copy_text(self, text):
        _set_clipboard_text(text)
        return True

    def refresh_cache(self):
        try:
            raw = _download_natives()
            _save_cache(raw)
            self.natives = _build_index(raw)
            self.last_fetched_at = time.time()
            self.load_error = None
        except Exception as exc:  # noqa: BLE001
            self.load_error = str(exc)
        return True


if __name__ == "__main__":
    FiveMNatives()
