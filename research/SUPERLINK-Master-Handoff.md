# SUPERLINK — Master Handoff Record (carry this forward)

> **Last updated:** 2026-12-04 18:56 IST · **Owner:** Cosmic (GitHub `Cosmicatalyst`, id `322092988`)
> **Purpose:** Single source of truth so any new session/agent can continue instantly with zero context loss.

---

## 0. TL;DR — Current Status
| Item | Status |
| :--- | :--- |
| Project name | **SUPERLINK** (renamed from SMART-LINK on 2026-12-03 — use SUPERLINK everywhere) |
| Competition | KVS **RSBVP** (24th RSBVP 2027) · Theme: *Science, Technology & Innovation for a Sustainable & Viksit Bharat* · Sub-themes **(3) Mathematical Modelling & Computational Thinking**, **(7) Disaster Management** |
| Stage | Cluster/stall presentation **2026-12-05** (Thishya presenting; he said "chance we get selected") |
| Team (6) | **Thishyaketh Abimalla** (Thishya), **Abhayavarman B**, **S. Madhavan**, **V E Ilam Barathi**, **Shiddeesh K**, **R. Jai Prajen** — Cosmic builds the code/hardware |
| Competitors seen | Mist maker, some kind of dashboard (others unknown — see `SUPERLINK-Pitch-and-Ideation.md`) |
| Next priorities (user-set) | ① this record ✅ ② **posters** ③ **5-min pitch script + ideation vs competitors** |
| Later / personal | Cooler `fastfetch` config (deferred) |

---

## 1. Git Identity Rule (CRITICAL)
```bash
git config user.name  "Cosmicatalyst"
git config user.email "322092988+Cosmicatalyst@users.noreply.github.com"
```
**Never** use `thishyakethabimalla@gmail.com` (it attributes commits to Thishya). No `gh` CLI installed → new repos must be created in browser at github.com/new; `git push` works via cached `credential.helper=store` (needs network → run outside sandbox).

---

## 2. Repositories & Every Commit

### 2.1 `SuperLink-Protocol/monorepo` — main code
**Remote:** `https://github.com/SuperLink-Protocol/monorepo.git`

> [!WARNING]
> There are **two local clones with diverged history**:
> - **Host clone** `/home/cosmic/monorepo` → matches GitHub (`4ae95f8`, pushed).
> - **Scratch clone** `/home/cosmic/.gemini/antigravity/scratch/monorepo` → based on old `20637f2`, has **5 NEW unpushed commits** (papers rebrand, write-up, posters, cheat sheet) + uncommitted engine/firmware edits.
> **To sync safely:** copy the new `research/SUPERLINK-*` files + `research/build_poster.py` into `/home/cosmic/monorepo/research/`, commit there, push. Do NOT force-push the scratch clone.

**Host clone history (pushed to GitHub):**
| Commit | Date | Author | Message |
| :--- | :--- | :--- | :--- |
| `4ae95f8` | 12-03 | Cosmicatalyst | Seamless Infinite-Canvas Cinema Video Studio (Hadwiger–Nelson 3D untilt + Hyprland pill + 60fps recorder), Monochrome 1080p MP4 B-Roll & NodeMCU Auto Storm Sim |
| `ce8cfa7` | 11-28 | Cosmicatalyst | RSBVP Cluster Suite: CELF+DSU O(1) bypass, DSATUR, Hamming(7,4) FEC, Air-Gap TUI, ESP32 BOOT-SOS & awake RX, NodeMCU Captive Portal fix + Live Phones + Unicast UDP + Judge Chat/Triage, Cluster Lab & Addendum |
| `70ca54e` | 11-27 | Cosmic | RSBVP Cluster Upgrade (CELF+DSU, DSATUR, Cluster Lab, Air-Gap TUI, Captive Portal, µs telemetry, Stall QR cards) |
| `0a49e58` | 11-26 | Cosmic | (same as above, earlier pass) |
| `a7384d2` | 11-26 | Cosmic | Windows transfer polish: Uno boot-guard & 16B TX pacing on Win32, COM auto-detect, MinGW fallback, 1-click launcher, `WINDOWS_HANDOFF.md` |
| `df060d8` | 11-20 | Cosmic | NodeMCU-HQ Catppuccin dashboard, 8-client AP, live SVG topology, carrier spectrum, Crypto X-Ray |
| `c8ba4a1` | 11-20 | Cosmic | 3-burst synchronized UDP broadcast on NodeMCU-HQ + AP peer targeting in chat |
| `cf2c106` / `c98bcc8` | 11-20 | Cosmic | NodeMCU v3 Wi-Fi Web Dashboard AP (`SMART-LINK-HQ`) + non-blocking ESP32 mesh sync |
| `566e4d0` | 11-18 | Cosmic | Fix AVR PROGMEM decoder bug, POSIX serial DTR/pacing for Uno, chat/flash helpers |
| `4ee0699` | 11-18 | Thishyaketh | Use `SL_BROADCAST` for off-grid FM-to-FM without Wi-Fi |
| `42ef087` | 11-18 | Thishyaketh | Interactive two-way FM mesh chat mode |
| `36e9def` | 11-18 | Cosmic | ESP32 ACK + LED blinks, Uno RX confirmation, `flash_board.sh` |
| `20637f2` | 11-18 | Thishyaketh | Initial: C++17 inference engine, FM modem, ESP32/Uno firmware, setup scripts |

**Scratch clone — unpushed commits (on top of `20637f2`):**
| Commit | Date | Message |
| :--- | :--- | :--- |
| `0b60d03` | 12-04 | Add Thishya's complete SUPERLINK RSBVP presentation cheat sheet |
| `3963566` | 12-03 | Add all 6 team contributor names to SUPERLINK exhibition poster |
| `c21384c` | 12-03 | Redesign poster: "Try it out yourself" layout, flanking art, QR, one-liners, editable credits |
| `3a8c034` | 12-03 | Add print-ready vector SUPERLINK 24th RSBVP 2027 exhibition poster |
| `9bb9e36` | 12-03 | Rebrand research papers to SUPERLINK + add "Inquisitive Minds" write-up |

### 2.2 `Cosmicatalyst/Superlink-videostudio` — standalone video studio
- **Remote:** `https://github.com/Cosmicatalyst/Superlink-videostudio.git` · **Local:** `/home/cosmic/.gemini/antigravity/scratch/superlink-video-studio`
- `60ee4cf` (12-03) Initial commit — pushed ✅. Files: `index.html` (GitHub Pages-ready), `SUPERLINK-Video-Studio.html`, `README.md`, `publish_studio.sh`.
- Optional: enable **Settings → Pages → main** → `https://cosmicatalyst.github.io/Superlink-videostudio/`

### 2.3 `Cosmicatalyst/3D-superlink-enclosure` — 3D printed towers
- **Remote:** `https://github.com/Cosmicatalyst/3D-superlink-enclosure.git` · **Local:** `/home/cosmic/.gemini/antigravity/scratch/smartlink-3d-enclosures`
- `0041556` (11-28) GLB/OBJ assemblies, Blender script, Print Shop ZIP · `ec8799c` (11-28) Initial 6-board STL kit. (Filenames still say SMART-LINK — cosmetic.)
- Friend already printed white PLA hollow towers + 2-ribbed ESP32 trays (no screw holes → friction/zip-tie/hot-glue mounting; guide in artifact `tower_assembly_guide.html`).

### 2.4 `43PR/dotfiles` — Cosmic's personal Hyprland rice (not project)
- **Local:** `/home/cosmic/dotfiles` (symlinked into `~/.config`). Updated to **v1.3.0** (`8a6f529`) on 12-04.
- Safety: branch `backup-before-v1.3.0` + `stash@{0} cosmic-custom-before-v1.3.0` + patch `brain/.../scratch/dotfiles_local_backup.patch`.
- Re-applied custom edits (uncommitted, intentional): `.zshrc` (+87 lines: study/lockin/jarvis/wall/tv/ngen/cosmic-search/PATH), `43pr/targets.toml` (`[obsidian]`), `hypr/keybinds.lua` (Jarvis binds + `ALT + Space` → `vicinae toggle`), `hypr/rules.lua` (jarvis-hud float), `hypr/hyprland.lua` (autostart `vicinae server`), `quickshell/shell.qml` (`JarvisSubtitles {}`), `~/.config/quickshell/Theme.qml` → symlinked to v1.3.0 (old saved as `Theme.qml.bak`).
- Fixes done: `monitors.lua` perms (emergency-mode Lua error), `"SPACE"`→`"Space"` key name, Vicinae needed `pacman -Syu` (libcrypto.so.4), Quickshell crashed after Qt 6.12.0→6.12.1 → fixed by `yay -S quickshell-git` ✅ (all binds working now).
- **Vicinae** installed (`vicinae-bin`), works on Hyprland; for KDE add shortcut `vicinae toggle` → `Alt+Space` manually.

---

## 3. Technical Facts (the numbers — keep consistent everywhere)
| Claim | Value | Source |
| :--- | :--- | :--- |
| O(1) failover `bypass[e]` | **0.54 µs** vs **3,746.9 µs** Dijkstra (n=3,000) → ~6,900× | `research/cluster_lab_results.json` |
| CELF + DSU speedup | **6.42×** at n=5,000 (203.93 ms vs 1,308.48 ms); slope **n^1.042** vs **n^1.37**; 100% bit-exact | same |
| Submodular guarantee | ≥ **(1−1/e) ≈ 63.2%**; exact optimum in **96.78% (871/900)** | papers |
| Fiedler λ₂(L) | **0.04103 → 0.14885 (3.6×)**, n=20, k=8 | Eq. 16 |
| Cycle reliability | R_cycle = p^ℓ + ℓp^(ℓ−1)(1−p) (Eq. 17); p=0.9 → 72.9% (tree) vs 94.8% (cycle) | Eq. 17 |
| Hamming(7,4) FEC | **15/15** single-bit flips healed (C++), 12/12 in TUI | Eq. 18 |
| DSATUR + Kempe | **13.1–30.6%** fewer unassigned links under jamming (n=300) | Addendum §3 |
| Spectrum | 6 FM subcarriers **75/84/95/108/120/135 kHz**, s = 9 kHz; χ(ℝ²) ≤ 7, Eisenstein `(q+3r) mod 7` | |
| Crypto | SHA-256 CTR + cumulative 128-bit HMAC-SHA256 hop chain → `TAMPER 401`; 1,600-trial attack matrix | |
| Self-tests | `./smartlink.sh test` **5/5 PASS**; `./chat-tui --self-test` PASS | |
| Seed-42 baseline | n=10, k=3: backups (4,6),(5,7),(0,9) gains 4,3,2 → 9/9 protected | |
| Cost per node | ~₹500–700 (ESP32 + PLA tower + power bank) — estimate | |

**Hardware (5 boards + HQ):** ID0 Arduino Uno (75 kHz, UART 38400) · ID1 ESP32 Adyar (84) · ID2 ESP32 T.Nagar (95) · ID3 ESP32 Velachery (108) · ID5 NodeMCU v3 HQ AP (120) · ID4 Laptop/Pi C++17 engine (all 6, 48 kHz FM FSK air-gap). Shared header `firmware/common/smartlink_core.h`.
**Wi-Fi:** SSID `SMART-LINK-HQ`, pass `smartlink123`, portal `http://192.168.4.1` (SSID intentionally NOT renamed — boards already flashed; QR codes depend on it).
**Firmware state:** NodeMCU compiled 45% RAM / 29% Flash; ESP32 70% Flash / 15% RAM; ESP32 `WiFi.setSleep(false)`, GPIO 0 BOOT SOS, GPIO 13 tamper; NodeMCU: captive-portal `localStorage` try/catch fix, `HTTP_ANY`, `Connection: close`, `PhoneClient` live phones, unicast+broadcast UDP, Judge chat, Hacker Wiretap, SOS triage, **Auto Storm Sim (Video Mode)**.

---

## 4. Every Deliverable File (where it lives)

### 4.1 `/home/cosmic/Downloads/SUPERLINK-Papers/` (the one folder to send)
| File | What |
| :--- | :--- |
| `SUPERLINK-Final.pdf` | 13-pg LaTeX main paper (rebranded, 9/9 replacements) |
| `SUPERLINK Companion (Clean).pdf` | 14-pg visual companion with all 6 names (32/32) |
| `SUPERLINK - RSBVP v2 (Clean).pdf` | 14-pg RSBVP v2 (32/32) |
| `SUPERLINK-Cluster-Addendum.html` | Cluster-level technical addendum (Eqs 16–18, SVG charts) |
| `SUPERLINK-Cluster-Lab.html` | 100% offline interactive lab (CELF race, K₁,₃, DSATUR, Chennai map) |
| `SUPERLINK-RSBVP-Writeup.html` / `.md` | 891-word "Inquisitive Minds" write-up (Intro/Description/References) |
| `SUPERLINK-Exhibition-Poster.html` | Stall poster (colour, "Try it out yourself!!", 6 names) — user wanted **B&W** → see posters v2 |
| `SUPERLINK-Thishya-Cheat-Sheet.html` / `.md` | Presenter cheat sheet (definitions, examples, demo flow, 10 Q&A) |
| `Stall-QR-Cards.html` | Printable Wi-Fi + portal QR cards |
| (also) `/home/cosmic/Downloads/SUPERLINK_ WRITE UP.pdf` | Cosmic's own Google-Docs export of the write-up |

### 4.2 Other locations
- Video studio: `/home/cosmic/Downloads/SUPERLINK-Video-Studio/SUPERLINK-Video-Studio.html`
- Rendered videos: `/home/cosmic/Downloads/SMART-LINK_Seamless_60fps.mp4/.webm`, `SMART-LINK_Monochrome_60fps.webm` (pre-rename names)
- 3D assets: `/home/cosmic/Downloads/SMART-LINK-3D/` (GLB/OBJ/STL zip/Arena HTML)
- Originals (untouched): `/home/cosmic/Documents/Project Papers/` and `/home/cosmic/Desktop/Projects/Project Papers/` (`RSBVP v1/v2`, `SMART-LINK-Final.pdf`, Companion). Rebranded PDFs were also copied into `Documents/Project Papers/`.
- PDF rebrand script: `brain/984d015a-.../scratch/pdf_rebrand/rebrand_pdfs.py` (pdftocairo SVG → Rsvg/Cairo + Pango overlay; re-usable)
- Poster generator: `scratch/monorepo/research/build_poster.py`
- Artifacts dir: `/home/cosmic/.gemini/antigravity/brain/984d015a-98b1-4605-a98d-e05c21dfc20c/` (cheat sheet md, poster html, tower assembly guide, 3-min video script, math masterclass, cluster blueprint, exam speedruns)

---

## 5. Design Preferences & Colour Palette (Don't Mix Up!)
- **Master Organized Folder:** `/home/cosmic/Projects/Project-SUPERLINK/` (set this as active workspace in future sessions — contains all papers, posters, pitch, video, 3D assets, and symlinks to all 3 git repos).
- **Table Hanging Exhibition Posters:** **Use Colour!** Both Thishya & Cosmic love **`https://www.sarvam.ai/brand`** as the primary visual inspiration — **Indian cultural warmth × high-tech sovereign precision** (huge fit for RSBVP *Viksit Bharat*!). Key Sarvam-inspired design tokens to follow:
  - *Visual Philosophy:* Architectural symmetry & "gateway/bridge" geometry (pairs naturally with SUPERLINK's 3D lattice towers + hexagonal Eisenstein tiling), generous whitespace/isolation padding, refined wide-proportioned wordmark (`SUPERLINK`), clean modern typography.
  - *Palette:* **Terracotta / Heritage Orange** (e.g. `#EA580C` / `#E85D2A`, human warmth & emergency beacon) + **Sovereign Indigo / Deep Tech Blue** (e.g. `#1E1B4B` / `#312E81` / `#4338CA`, deep infrastructure & math rigor) + **Warm Ivory / Cream Parchment Canvas** (`#FAF8F5`) + **Rich Multi-Stop Gradients** (soft warm-orange $\leftrightarrow$ deep-indigo atmospheric washes rather than flat boxy fills!) + **Deep Charcoal Ink** (`#111827`).
  - *Semantic Accents (sparingly):* Emerald `#059669` for `REROUTED 206` / healthy bypass, Crimson `#DC2626` for cut links / `TAMPER 401`.
- **B&W Print Set (`SUPERLINK-Posters-BW.html`) & Video Studio (`SUPERLINK-Video-Studio.html`):** Keep **strict monochrome Black & White** (cheap crisp prints + cinema aesthetic).
- **Poster Layout Cosmic Loves:** Title `SUPERLINK` → quote `"Try it out yourself!!"` → art left & right → QR in centre → punchy one-liners (Used For / How It's Done) → 6-name Credits footer.
- **Video:** Single continuous infinite-canvas camera, circular iris wipe, top Hyprland pill only, no bottom dock.
- **Tone:** Casual, hype, concise. Arch Linux (KDE Plasma + Hyprland `43PR v1.3.0` + Vicinae).

---

## 6. Day-of Troubleshooting (also sent to Thishya)
1. Power NodeMCU HQ **first**, wait 5 s, then ESP32s.
2. Phone joined but no page → "Keep Wi-Fi without internet", disable mobile data, open `http://192.168.4.1`.
3. ESP32 stuck → tap EN/RST after HQ is up; BOOT (GPIO 0) only after boot.
4. Power bank auto-sleep → use laptop USB/wall adapter.
5. Hardware fails → portal **Auto Storm Sim (Video Mode)** or open `SUPERLINK-Cluster-Lab.html` offline.

---

## 7. Open TODOs
- [ ] Sync scratch-clone research files into host monorepo & push (see §2.1 warning)
- [ ] Posters v2 (B&W) — `SUPERLINK-Posters-BW.html` (created 12-04, see Downloads)
- [ ] 5-min pitch + competitor ideation — `SUPERLINK-Pitch-and-Ideation.md`
- [ ] Optional: rename SSID to `SUPERLINK-HQ` (requires reflashing ALL boards + regenerating QR) — **don't do before competition**
- [ ] Optional: commit scratch engine/firmware uncommitted diffs after review
- [ ] Personal: cooler `fastfetch` (config at `~/.config/fastfetch/config.jsonc`)
