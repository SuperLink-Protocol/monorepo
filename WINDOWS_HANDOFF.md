# 🚀 SMART-LINK — Windows PC Handoff & Cluster Stall Setup Guide (For Thishyaketh)

All **5 physical boards** (`Arduino Uno`, `ESP32-1`, `ESP32-2`, `ESP32-3`, `NodeMCU-HQ`) are **ALREADY flashed and verified**! You do **NOT** need to re-flash any microcontroller unless modifying firmware.

---

## 1. One-Time Windows Setup (Do This BEFORE Cluster Day!)
1. **Clone / Pull Latest Code:**
   ```powershell
   git clone https://github.com/SuperLink-Protocol/monorepo.git
   cd monorepo
   ```
   *(If already cloned: `git pull origin main`)*
2. **Install C++ Compiler (Only if you don't already have Visual Studio C++):**
   ```powershell
   winget install BrechtSanders.WinLibs.POSIX.UCRT
   ```
   *(Close & reopen PowerShell after installing.)*
3. **USB Serial Drivers (Only if COM port doesn't appear when plugging in boards):**
   - **Arduino Uno:** Built into Windows / Arduino IDE.
   - **NodeMCU v3 (CH340C) / ESP32 (CP2102):** Install official CH340 & CP210x Windows VCP drivers if Device Manager shows a yellow `!`.
4. **Build & Verify Engine (`4/4 STATUS: SUCCESS 400`):**
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\smartlink.ps1 build
   powershell -ExecutionPolicy Bypass -File .\smartlink.ps1 test
   ```
5. **Allow UDP Port `5050` in Windows Defender Firewall (Run PowerShell as Admin ONCE):**
   ```powershell
   New-NetFirewallRule -DisplayName "SMART-LINK Mesh UDP 5050" -Direction Inbound -Protocol UDP -LocalPort 5050 -Action Allow
   ```

---

## 2. Physical Breadboard Power Rules (CRITICAL — DO NOT CHANGE!)
- **Power `NodeMCU-HQ` from a 5V 2A wall charger** (NOT from laptop USB!).
- NodeMCU feeds the breadboard: **`VU` $\to$ Row 1 (`+` green mark)** and **`G` $\to$ Row 2 (`-`)**.
- **`ESP32-1`, `ESP32-2`, `ESP32-3`:** Connect ONLY **`VIN` $\to$ Row 1 (`+`)** and **`GND` (next to VIN) $\to$ Row 2 (`-`)**.
  - ⚠️ **NEVER connect 5V to `3V3`!**
  - ⚠️ **NEVER power the 3 ESP32s from the Arduino Uno's 5V pin** (500 mA USB fuse causes RF brownouts).
- **`Arduino Uno`:** Plug directly into the Windows laptop's USB port (do NOT wire to breadboard `+5V`).

---

## 3. Exhibition Day Launch Sequence (30 Seconds!)
1. Plug the **5V 2A wall charger** into `NodeMCU-HQ`. Wait **10 seconds** (ESP32-1/2/3 auto-join at `2.5s`, `5.0s`, `7.5s` staggered boot and start their heartbeat blinks).
2. Connect the Windows laptop's Wi-Fi to **`SMART-LINK-HQ`** (password: **`smartlink123`**).
   - *Note:* If connecting a judge's Android phone, tap **"Stay connected without internet"** (or turn off Mobile Data) and open **`http://192.168.4.1`**.
3. Plug the **Arduino Uno** into the Windows laptop USB port.
4. **Double-click `Start-SMART-LINK-HQ.bat`**!
   - Automatically opens **`http://192.168.4.1`**, detects the Uno's `COM` port at `38400` baud, and bridges Uno $\leftrightarrow$ Laptop-HQ $\leftrightarrow$ NodeMCU-HQ $\leftrightarrow$ 3× ESP32!
