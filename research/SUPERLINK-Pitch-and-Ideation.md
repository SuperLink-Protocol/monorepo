# SUPERLINK — 5-Minute Pitch Script + Competitor Ideation

> Speak slowly. ~140 words/min → this script is ~700 words ≈ **5:00**. **[Bold brackets]** = action cues. Practise once with a timer tonight.

---

## Part A — The 5-Minute Pitch (timed)

### 0:00 – 0:30 · The Hook (no slides, just look at the judge)
> "Sir/Ma'am, quick question — when Cyclone Michaung hit Chennai in 2023, what was the first thing that stopped working?
> *(pause)*
> Phones. Cell towers lost power, the internet went down, and for hours people on rooftops could not even send an SOS.
> We asked one question: **what if the network could heal itself — with no internet at all?** This is **SUPERLINK**."

**[Point at the 3D towers]**

### 0:30 – 1:15 · The Problem (two real engineering failures)
> "Emergency mesh networks already exist, but they fail in two ways.
> **One — interference.** Put many radio relays close together and they shout over each other on the same channel. Messages get lost.
> **Two — fragility.** A normal network is a tree. Cut *one* link — a fallen pole, a dead battery — and half the city is cut off. Re-calculating a new route takes time, and in a disaster, time is lives.
> SUPERLINK solves both — with mathematics."

### 1:15 – 2:45 · The Solution (3 layers — point to Poster 2)
> "**Layer 1 — no clashing channels.** We modelled interference as a famous open maths problem, the **Hadwiger–Nelson problem**: how many colours does it take to paint an infinite plane so no two points exactly one unit apart share a colour? The answer is proven to be at most **seven**. Think of each colour as a radio frequency — so a small, fixed set of frequencies is always enough. Our algorithm, **List-T-DSATUR**, assigns six FM channels and drops **up to 30% fewer links** when someone jams the airwaves.
>
> **Layer 2 — every link has a backup, chosen by maths.** We start from the cheapest possible network — a minimum spanning tree — then add backup links using **submodular optimisation**. That has a mathematical guarantee: our choice is **at least 63% as good as the perfect answer**, and in testing it found the *exact* best answer **97% of the time**. With a technique called **CELF**, planning is **6.4 times faster** at five thousand towers.
> And here's the key trick — we save every backup *before* the disaster. So when a link breaks, we don't search. We look it up. **Failover takes 0.54 microseconds** — about **6,900 times faster** than recalculating the route.
>
> **Layer 3 — messages that heal and can't be faked.** **Hamming codes** fix corrupted bits mid-air. Every message is **SHA-256 encrypted**, and every tower signs it, so if anyone edits a message, the system raises a **401 tamper alarm**."

### 2:45 – 4:00 · Live Demo (let THEM do it)
> "But don't trust us — **try it yourself**."

1. **[Hand judge the QR]** "Scan this. No app, no internet — your phone is now on our disaster network." *(10 s)*
2. **[Judge types SOS]** "Look at the Hacker Wiretap screen — that's what a hacker sees: gibberish. But HQ reads it perfectly." *(15 s)*
3. **[Press BOOT on a tower]** "This is a physical panic button — the whole mesh lights up." *(10 s)*
4. **[Ask the judge to unplug ESP32-3 Velachery]** "Now — you be the cyclone. Pull that tower's power." → *point to* **REROUTED 206** "Healed. Instantly." *(20 s)*
5. **[If time]** "And if Wi-Fi is completely gone? It switches to **sound** — a 48 kHz audio modem." *(10 s)*

### 4:00 – 4:40 · Impact & Cost
> "Each tower costs about **₹500 to ₹700** — an ESP32 chip, a 3D-printed body, a power bank. A real cell tower costs lakhs and takes weeks to restore. SUPERLINK can be dropped in by a rescue team in **minutes**: flood relief camps, landslide zones, forest search-and-rescue, rural villages with no coverage. And it even runs on a tiny **8-bit Arduino** — so it works on the cheapest hardware that exists."

### 4:40 – 5:00 · Close
> "So — interference solved with graph colouring, cuts healed in half a microsecond, and messages nobody can fake. Built by six students, on real hardware, on this table.
> **When everything else goes dark — SUPERLINK stays connected.** Thank you. We'd love your questions."

**Who says what (suggested split if teammates present):**
| Segment | Speaker |
| :--- | :--- |
| Hook + Problem | Thishya |
| Layer 1–2 (maths) | Thishya / strongest maths speaker |
| Layer 3 + Demo | Teammate who knows the hardware (Abhayavarman / Madhavan) |
| Impact + Close | Ilam Barathi / Shiddeesh / Jai Prajen |

### Short versions (if the judge is in a hurry)
**30 seconds:** "When cyclones kill cell towers, people can't send SOS. SUPERLINK is a zero-internet emergency mesh on five real microcontrollers. Graph colouring stops radio interference, submodular maths picks backup links, and failover takes 0.54 microseconds. Pull any tower — it heals. Scan this and try it yourself."

**1 minute:** 30-second version + "It's encrypted with SHA-256, every hop is signed so tampering raises a 401 alarm, Hamming codes fix corrupted bits, and if Wi-Fi dies it falls back to sound. Each node costs about ₹600."

---

## Part B — What Other Teams Are Probably Making (and how we beat each)

| Likely project | What judges will think | Our edge — say this naturally |
| :--- | :--- | :--- |
| **Mist maker** (cooling / dust suppression / humidifier / smart irrigation) | Useful, simple physics (ultrasonic atomiser) | Ours is a **system with proven maths**, not a single device. Mention: "Sensors like theirs could *report through* SUPERLINK when the internet is down." |
| **Dashboard** (weather / air quality / flood / IoT data) | Nice UI, but needs internet/cloud | "Our dashboard works with **zero internet** — try it on your phone." Every dashboard depends on a network; **we are the network**. |
| Flood / water-level alarm | Common, effective | Their alarm needs to reach someone → SUPERLINK is the **delivery layer** |
| Earthquake detector (accelerometer/piezo) | Common | Same — detection is useless if the alert can't be sent |
| Landslide / gas leak / fire alarm | Common | Same angle |
| Smart dustbin / smart irrigation (soil moisture) | Very common, low novelty | We have original algorithms + benchmarks + proofs |
| Solar tracker / piezo energy floor | Energy theme | Mention towers can run on a power bank/solar |
| AI crop disease / AI camera | Buzzword-heavy | Ours is explainable maths with **guaranteed bounds**, not a black box |
| Drone for rescue | Flashy | Drones need a comms link — drones could carry a SUPERLINK node as a flying relay |
| Smart stick for blind / smart helmet | Social impact | Fine — we lead on depth + live hardware |
| Rainwater harvesting / water purifier models | Static model | Ours is live and interactive |
| LoRa / walkie-talkie style comms | Direct competitor! | LoRa = only a radio. SUPERLINK = the **brain on top**: channel colouring, pre-computed failover, encryption, works over Wi-Fi/UART/sound |

**Golden line for any judge who compares:** *"Most projects here detect a disaster. SUPERLINK makes sure the warning actually gets through."*

---

## Part C — How Judges Score (typical RSBVP criteria) & our proof for each
| Criterion | Our evidence |
| :--- | :--- |
| Creativity / originality | Hadwiger–Nelson → radio channels; pre-computed O(1) bypass |
| Scientific thought / principle | Graph theory, submodularity proof (K₁,₃), Fiedler λ₂, Hamming codes |
| Technical skill / workmanship | 5 heterogeneous boards, C++17 engine, 3D-printed towers, 5/5 self-tests |
| Utility / societal relevance | Cyclone Michaung, flood camps, ₹600/node, minutes to deploy |
| Presentation | Interactive judge demo, posters, QR, offline lab |
| Scalability | Benchmarks up to n = 5,000–10,000 |

---

## Part D — Upgrade Ideas (ranked)

### Tonight / before tomorrow (zero risk)
1. **Print B&W Poster 1 + Poster 2 + tabletop card** (`SUPERLINK-Posters-BW.html`). Even A4 prints taped together work.
2. **Label every tower** with paper flags: "ADYAR · 84 kHz", "T. NAGAR · 95 kHz", "VELACHERY · 108 kHz", "HQ · 120 kHz".
3. **Laptop on loop:** run `SUPERLINK-Video-Studio.html` full-screen (or the MP4) so the stall looks alive when nobody's presenting.
4. **A printed "Before vs After" card:** Tree (cut → city split) vs SUPERLINK (cut → rerouted). Judges get it in 2 seconds.
5. **Rehearse the unplug demo 3 times** — it's the jaw-dropper.

### Before the next round (1–3 days, cheap)
6. **Sensor-to-SOS integration** (beats mist-maker/dashboard teams by *absorbing* them): add a ₹50 **water-level sensor** or **tilt/vibration sensor** to one ESP32 tower → auto-sends "FLOOD RISING @ Velachery" through the mesh. One GPIO + a few lines in `esp32_node.ino`.
7. **Buzzer + LED SOS beacon** on every tower (already partly there) — louder, more visual.
8. **Solar-powered tower** (₹150 mini solar panel + TP4056) → sustainability theme tick.
9. **Map wall:** printed Chennai map with LED/sticker at each tower location.
10. **Counter on the dashboard:** "Messages delivered: 47 · Reroutes: 6 · Tampers blocked: 3" — judges love live numbers.

### Stretch (if selected for district/state)
11. **LoRa module (SX1278) on one node** → 2–5 km range real radio, while keeping the SUPERLINK brain.
12. **Drone/balloon relay** concept: one tower on a pole/helium balloon to show "aerial node".
13. **Offline voice notes** (record → compress → send in chunks with FEC).
14. **Phone-to-phone mode** via Web Bluetooth / Wi-Fi Direct.
15. **Field test video**: walk 3 towers across school ground, unplug one, record the reroute.

---

## Part E — Extra Tough Questions (beyond the cheat sheet)
- **"Is this actually used anywhere?"** → "Mesh networks are used by disaster agencies (e.g. goTenna, Serval Project). Our contribution is the maths layer — guaranteed channel colouring and pre-computed O(1) failover — tested on real hardware."
- **"What's the range?"** → "Wi-Fi ESP32 ≈ 50–100 m per hop outdoors; more hops = more range. The algorithm is radio-independent — with LoRa it becomes kilometres."
- **"Battery life?"** → "ESP32 runs at 80 MHz low-power; a 10,000 mAh bank lasts roughly a day per node (estimate — say 'we're measuring this')."
- **"What did YOU do vs the internet?"** → Point to the commits, the benchmarks, the 3D prints, the proofs: "We built and tested every piece — here's the code and the data."
- **"Why 6 channels if the bound is 7?"** → "7 guarantees any arrangement of the *infinite* plane; real deployments are finite graphs, and DSATUR + Kempe recolouring handles them with 6 — and tells us exactly which links can't be served."
