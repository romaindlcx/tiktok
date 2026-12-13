---
name: tiktok-montage
description: Produire le fichier vidéo final à partir d'un script (ffmpeg, voix IA, sous-titres).
---
- Outils : ffmpeg (montage), TTS pour voix off, sous-titres .ass incrustés (gros, centrés, mot par mot).
- Visuels : sources libres de droits, créations propres (texte animé, graphiques, écrans, facecam) ou rushs de l'utilisateur.
- Zoom/punch-in toutes 2-3 s, musique tendance sous la voix (-18 dB), pas de bord noir.
- Zones sûres : rien d'important dans les 15 % bas et 10 % droite (UI TikTok).
- Export : MP4 H.264, 1080x1920, 30 fps, AAC. Fichier → `out/AAAA-MM-JJ_sujet.mp4`.
