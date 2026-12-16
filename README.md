# Manuel D'Amelia: La Grande Salvataggio-Odyssey (2D Mario / Cuphead Edition)

Platform & Run-'n'-Gun **2D puro** pixel art (`16x16`), con **14 Mondi × 10 Livelli (140 livelli totali)**, boss fight animati di fine mondo al Livello 10, **3 Monete Stella collezionabili** e almeno **1 Passaggio Segreto** in ogni livello, sistema di Parry rosa stile Cuphead, nemici e sprite multi-frame animati (*Tiny Enemies Vol1*), Boss (*Mushroom Monarch* e *Flying Demon*), musiche `.ogg` reali e supporto completo per **Tastiera, Mouse e Gamepad**.

## La Storia
Tutti e 14 gli amici si sono conosciuti su Discord nel **Server di Manuel D'Amelia**, finché una faida non li ha divisi tra il server di Manuel e **Bounty** (di Ruggio e Nadir). Nonostante le scherzose battute tra Ruggio e Sardina, un misterioso rapitore ha rinchiuso **Sardina** in un castello a **Predappio**. Come nella Compagnia dell'Anello, **Manuel D'Amelia** riunisce i 12 amici attraverso 12 mondi a tema prima di assaltare Predappio (Mondi 13 e 14), dove **Ruggio** dovrà salvare Sardina e svelare l'identità segreta del vero colpevole!

## Controlli (Tastiera / Mouse / Gamepad 100%)
- **Movimento / Navigazione Menu**: `A / D / W / S` o `Frecce` | Stick Sinistro / D-Pad
- **Salto / Parry rosa / Conferma Menu**: `W` / `Su` / `Spazio` / `Invio` | Gamepad `A`
- **Spara (Cuphead) / Salva su Mappa**: `J` / `Z` / `Click Sinistro` (Livelli) • `F5` (Mappa) | Gamepad `X` / `RT`
- **Dash / Indietro nei Menu**: `Shift` / `K` / `Click Destro` / `Esc` | Gamepad `B` / `RB`
- **Mossa Super / Cambia Eroe su Mappa**: `L` / `Q` / `Tab` | Gamepad `Y`
- **Soundboard Manueltrack**: `1`, `2`, `3`, `4` | Gamepad `LB` (cicla 1–4)
- **Pausa / Impostazioni**: `Esc` | Gamepad `Start`

## Salvataggio & Impostazioni
- Dal menu **Impostazioni** (Menu Principale o Pausa) puoi regolare **Volume Musica**, **Volume SFX**, **Schermo Intero**, **Vibrazione Schermo** e **Mostra FPS**.
- Puoi salvare manualmente in qualsiasi momento con **`[F5 / Gamepad X]`** sulla Mappa dei Mondi o tramite **"SALVA PARTITA"** nel menu Pausa (oltre al salvataggio automatico a ogni Checkpoint e fine livello).

## Musica & Grafica Integrate
- **Tileset & Oggetti**: *Pixel Adventure 1* (`assets/pixel_adventure/`) integrato con eroi, ritratti e nemici originali 16x16 pixel art.
- **Colonna Sonora (.ogg)**: *Adventure Pack 1* (`assets/music/`) con tracce reali assegnate ai 14 mondi e ai boss. Puoi sostituire qualsiasi traccia mettendo file `.ogg`/`.mp3`/`.wav` in `assets_override/music/`.

## Avvio & Compilazione `.exe`
```powershell
python main.py
python build_exe.py   # Genera dist/ManuelDAmelia.exe
```
Leggi [`AI_ARCHITECTURE.md`](AI_ARCHITECTURE.md) per estendere il progetto con un'altra AI.
