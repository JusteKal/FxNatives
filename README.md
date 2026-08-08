# FiveM Natives — plugin Flow Launcher

Recherchez instantanément les natives FiveM/GTA V (nom, namespace, hash,
mot-clé de description) directement depuis Flow Launcher, avec leur
signature (paramètres, valeur de retour) et leur description telle que
publiée sur https://docs.fivem.net/natives/

Les données proviennent du fichier JSON officiel utilisé par le site
(`https://runtime.fivem.net/doc/natives.json`), mis en cache localement
pendant 7 jours puis rafraîchi automatiquement en arrière-plan.

## Installation

1. Copiez le dossier `FlowLauncher.Plugin.FiveMNatives` dans :
   `%APPDATA%\FlowLauncher\Plugins\`
2. Redémarrez Flow Launcher (clic droit sur l'icône dans la zone de
   notification → **Redémarrer**, ou `Win+R` → rechercher "restart" dans
   Flow Launcher lui-même).

Le plugin n'a **aucune dépendance externe** : il n'utilise que la
bibliothèque standard de Python (`json`, `urllib`, `ctypes`...), donc rien
à installer via pip. Flow Launcher n'installe pas automatiquement le
`requirements.txt` des plugins Python, ce plugin n'en a donc pas besoin.
Seul un environnement Python doit être configuré dans Flow Launcher
(Settings → Plugins → laissez Flow Launcher télécharger l'environnement
Python embarqué si demandé).

## Utilisation

Tapez le mot-clé `fx` suivi de votre recherche :

| Recherche                     | Résultat                                      |
|--------------------------------|------------------------------------------------|
| `fx get entity coords`         | Recherche par nom de native                    |
| `fx PLAYER`                    | Recherche par namespace                        |
| `fx routing bucket`            | Recherche dans les descriptions                |
| `fx 0x1647F1CB0304C980`        | Recherche par hash                             |
| `fx refresh`                   | Force la mise à jour de la base locale         |

- **Entrée** sur un résultat → ouvre la page de documentation officielle
  du native dans votre navigateur.
- **Menu contextuel** (clic droit ou `Shift+Entrée` selon votre config) →
  copier le nom, le hash, un appel Lua type, ou ouvrir la doc.

Vous pouvez changer le mot-clé d'activation (`fx`) dans Flow Launcher :
**Settings → Plugins → FiveM Natives → Action Keyword**.

## Personnalisation

- `CACHE_MAX_AGE_SECONDS` (dans `main.py`) : durée avant rafraîchissement
  automatique du cache (7 jours par défaut).
- `MAX_RESULTS` : nombre maximum de résultats affichés (40 par défaut).
