# AI_ARCHITECTURE.md — Guida Tecnica per AI Collaboratrici (2D Mario/Cuphead Edition)

Progetto strutturato in modo modulare e data-driven per consentire a qualsiasi altra AI di leggerlo e modificarlo senza ambiguità.

## 1. Struttura delle Directory
```
├── main.py                         # Entry point CLI (--world, --level, --headless-shot)
├── build_exe.py                    # Compila dist/ManuelDAmelia.exe via PyInstaller
├── data/
│   ├── characters.json             # I 14 personaggi, fazione Discord/Bounty, armi e palette
│   ├── worlds.json                 # I 14 Mondi (tema, eroe giocabile, sblocco, boss, mappa)
│   └── dialogues.json              # Intro Discord, lettere di Sardina, colpo di scena Predappio
├── game/
│   ├── paths.py                    # Supporto sys._MEIPASS per .exe standalone
│   ├── data_loader.py              # Dataclass tipizzate e loader JSON
│   ├── core/
│   │   ├── engine.py               # Loop 60 FPS, gestione scene, audio, salvataggio
│   │   ├── input_manager.py        # Input unificato Tastiera + Mouse + Gamepad (pygame.joystick)
│   │   ├── state.py                # Stato campagna: 14 mondi x 10 livelli (140 totali), eroi sbloccati, 3 Monete Stella/livello
│   │   ├── save_system.py          # JSON locale savegame_2d.json
│   │   ├── audio.py                # SFX retro, Soundboard e loader musica custom (assets_override/music/)
│   │   ├── assets.py               # Generatore & loader Pixel Art animato 16x16 (eroi 9 pose, nemici 4 frame, boss, stelle, piattaforme)
│   │   └── particles.py            # Dust, scintille parry rosa, stelle impatto, screen shake
│   ├── platformer/
│   │   ├── level.py                # Modello dati livello 2D (tile, ponti 'P', trampolini 'J', lame, portali, acqua/lava)
│   │   ├── level_generator.py      # Generatore con 14 Biomi x 10 Archetipi (140 livelli distinti) e Portali Minigioco
│   │   ├── player.py               # Fisica platform 2D (coyote time, stomp Mario, one-way 'P', trampolini 'J', parry/dash)
│   │   ├── enemy.py                # 4 mostri stile Super Mario 16x16 (ping_slime, ban_drone/ban_core, wall_crawler 360°, troll_turret)
│   │   └── boss.py                 # Boss di fine mondo animati (Livello 10) + Dario Finale a 3 fasi
│   ├── ui/
│   │   ├── hud.py                  # Carte HP & Super stile Cuphead, Monete Stella (3 slot), boss bar, soundboard
│   │   └── cutscene_overlay.py     # Dialoghi e lettere stile Principessa Peach / Zelda
│   └── scenes/
│       ├── title_scene.py          # Schermata titolo stile Cuphead/Mario
│       ├── world_map_scene.py      # Mappa 14 Mondi (griglia 10 livelli + Monete Stella) & selezione eroe
│       ├── level_scene.py          # Scena gameplay platformer 2D + portali warp + boss fight
│       ├── bonus_room_scene.py     # Schermata separata Stanza Segreta stile Super Mario (3 minigiochi arcade)
│       └── ending_scene.py         # Salvataggio finale di Sardina da parte di Ruggio
└── tests/
    └── test_game_integrity.py      # Test su 14 mondi, 140 livelli, 3 Monete Stella, passaggi segreti, animazioni & input
```

## 2. Regole Narrative Critiche (Non violare!)
1. **Ruggio**: non inserire MAI riferimenti al sovrappeso. È semplicemente un ragazzo molto carino e super muscoloso di Roma, ITIS, Calisthenics, editor/EditLingo, doppiatore DMAX.
2. **Plot Twist su Dario**: Dario non deve MAI essere indicato come il colpevole nei testi di UI, mappa o dialoghi prima dello scontro finale nel **Mondo 14 Livello 10** a Predappio.
3. **Progressione Personaggi**: Ogni mondo (1..12) si gioca col personaggio sbloccato nel mondo precedente. Nei mondi finali (13 e 14) Ruggio guida il salvataggio di Sardina.
4. **4 Mostri Stile Super Mario & Blocchi `!`**: I nemici in tutti i 14 mondi sono al massimo 4 (`ping_slime` 1-stomp facile, `ban_drone`->`ban_core` guscio lanciabile stile tartaruga, `wall_crawler` che gira a 360° attaccato a piattaforme e soffitti, `troll_turret` nei tubi lancia-fiamme). I blocchi `!` (`"E"`) rilasciano monete o (al 5%) la Stellina Invincibilità (immune a tutto tranne il void).

## 3. Come Estendere il Gioco
- **Filmati di sblocco (fine mondo 1..13)**: `game/scenes/world_clear_scene.py` (stage `title -> knock -> enter -> talk -> depart`). Dialoghi, camera e banner di ogni mondo sono in `data/unlock_scenes.json` (chiave = world_id; `room`, `hero`, `ally`, `squad`, `lines[{speaker, emote, text}]`). Le camere pixel art con oggetti caratteristici di ogni amico (e le loro animazioni) sono in `game/scenes/room_art.py`: per una nuova camera aggiungi builder + animator e registrali in `ROOMS`.
- **Modificare un mondo o tema**: modifica `data/worlds.json`.
- **Modificare il layout di un livello**: `game/platformer/level_generator.py` genera in modo deterministico ogni `(world_id, level_num)` partendo dal seed/tema del mondo; puoi aggiungere override manuali per specifici `(world_id, level_num)` dentro `CUSTOM_OVERRIDES`.
- **Verificare dopo ogni modifica**: `python -m unittest discover -s tests -v`.
