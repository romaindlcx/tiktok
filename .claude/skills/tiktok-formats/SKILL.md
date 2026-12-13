---
name: tiktok-formats
description: Choisir et produire le format vidéo (anti-look IA). Utiliser après le script, avant le rendu.
---
Règle : jamais 2 vidéos d'affilée dans le même format. Priorité à ce qui paraît fait main.
| Format | Quand | Commande JSON `format` |
|---|---|---|
| facecam | meilleur pour confiance + monétisation ; l'utilisateur filme le script (prompteur) | `facecam` + `rush: rushs/x.mp4` → coupe silences + zooms auto |
| notes | budgets, listes, "ce que je…" : ressemble à un écran filmé | `notes` + `titre`, `lignes` |
| graph | chiffres, comparaisons, intérêts composés : effet "waouh" | `graph` + `series`, `mensuel`, `annees` |
| texte | astuces rapides, faute de mieux | `texte` + `scenes` |
- Ajouter dans TikTok un son tendance (volume bas) : il booste la diffusion.
- Chiffres exacts et vérifiés ; mention "non garanti" sur tout rendement.
- Rendu : `bash pipeline/run.sh` (toute la file `scripts/queue/`).
