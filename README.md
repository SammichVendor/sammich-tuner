<div align="center">

# 🥪 Sammich Tuner

**A graphics tuning companion for the VODKA and Larp More Better GTA VI runners on Windows**

![Platform](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-0078D6)
![Python](https://img.shields.io/badge/python-3.10%2B-3776AB)
![VODKA](https://img.shields.io/badge/VODKA-0.9.1-8A2BE2)
![Status](https://img.shields.io/badge/status-work%20in%20progress-orange)
![Updates](https://img.shields.io/badge/updates-signed-success)

[**⬇ Download the latest version**](https://github.com/SammichVendor/sammich-tuner/releases/latest/download/Sammich-Tuner.zip) · [Release notes](https://github.com/SammichVendor/sammich-tuner/releases) · [Report an issue](https://github.com/SammichVendor/sammich-tuner/issues)

</div>

---

> [!NOTE]
> **Sammich Tuner is a work in progress.** The runners it supports change often, and every PC is different. The tuner gets most setups to a good place on its own, but expect to make an occasional manual adjustment, especially right after a runner update. Feedback and bug reports are welcome.

## What it does

VODKA's launcher picks good starting settings. Sammich Tuner is for what comes after: when the game stutters, crashes or looks wrong, and you want to know which setting is to blame.

It reads your hardware, VODKA's settings file and VODKA's own session logs. It explains what each setting does and what it can break, judges how your sessions actually ran, suggests fixes one change at a time, and keeps a way back to a setup that worked.

## Features

### Tuning
- **Every setting, explained:** all of VODKA's settings, including the untested ones its launcher doesn't show, with plain-language descriptions, when each change takes effect, and warnings for values that crash, look wrong, need a missing download or do nothing on your card.
- **Auto preset:** scans your GPU, CPU and RAM, then tunes over a few play sessions. *Climb up* raises quality one step at a time; *Start at max* begins high and backs off whatever causes trouble. Settings you mark *keep as is* are never touched.
- **Learns from your sessions:** judges each session from VODKA's logs (frame rate, video memory, system RAM, stutter, crashes) and tells CPU-side stutter from GPU-side stutter, so it lowers the right settings.
- **🎯 Frame rate target:** pick the real fps you want. Auto tunes toward it (including the frame rate cap it needs), and the Tune tab lists the changes most likely to get you there, biggest first, with one-click apply.
- **DLSS mode and frame gen:** pick your own mode (Native, Quality and so on) and multiplier in the toolbar, and everything else is tuned around it.
- **💾 Saves**: find each launcher's save folder, and copy your progress between launchers with both sides backed up first and one-click undo.
- **Video memory estimate:** uses VODKA's own model, the same one its launcher shows, updated live as you change settings. Next to it is what your last session really used, because the measurement beats any estimate.
- **Stable snapshots:** remembers setups that ran well and restores one in a click.

### Fixing problems
- **🩺 Troubleshooter:** pick what you saw, such as blocky shadows, shimmering trees, flickering car windows, ghosting, pop-in, out of video memory, stutter or crashes. The tuner suggests the most likely setting to change; choose how far to lower it. After your next session it asks whether it helped, keeps what worked and undoes what didn't.
- **Confirmed fixes stick:** Auto never undoes a fix you confirmed, and the tuner warns you if one gets changed back.
- **Live session view:** real-time frame rate, video memory and hitches while you play, plus VODKA's own performance warnings.
- **Compare sessions:** tick two sessions to see side by side what changed and how it ran.
- **📤 Share report:** turns your sessions, crashes and fixes into a ready-to-post GitHub issue, with nothing that identifies you.

### Keeping up with VODKA
- **Update check:** when VODKA updates, the tuner reads its source to find new, changed or removed settings and checks that your first session on the new version can be read.
- **Update notes in plain words:** VODKA's release notes summarized, with settings worth revisiting because of the update.

### Convenience
- **Graphics driver settings:**
  - **NVIDIA:** anisotropic filtering, texture filtering quality, power mode and more, applied only to the game's profile and fully reversible.
  - **AMD and Intel (experimental):** Anti-Lag, Chill, sharpening and similar. AMD settings apply to all games, so the tuner asks first, shows your previous values, and puts them back when VODKA closes.
- **📋 Settings codes:** copy your whole setup as a short code and paste one from a friend.
- **Open and close VODKA** from the tuner, with prompts so the launcher never overwrites your changes.
- **Backups before every change**, named profiles, and a full change history.
- **Guided tours** for every tab, and a short tour of what's new after each update.

## Supported runners

Sammich Tuner was designed around **VODKA**, and VODKA is where it works best. Every feature is built and tested against it.

| Runner | Status |
|---|---|
| **VODKA** 0.8.x | ✅ **Fully supported.** The focus of the project: every feature above. |
| **Larp More Better** 0.8.x | 🧪 **New.** Settings (all of `lmb.toml`), launcher, session history, Auto, the Troubleshooter and the frame rate target. Its logs don't include video memory or stutter details, so sessions are judged by frame rate and crashes. |
| **LarpCity Community** and other larp-based runners | ⚠️ **Experimental.** The tuner can find them and change their settings, but this has only been tried briefly to confirm it works. It hasn't been tested in regular play, so problems are unknown. |

> [!WARNING]
> Using Sammich Tuner with runners other than VODKA is **at your own discretion**. Settings, log formats and behavior differ between runners, so advice, Auto preset decisions and problem fixes may be wrong or have no effect. Your settings file is still backed up before every change.

The tuner finds installed runners automatically; you can switch between them at the top of the window.

## Requirements

- Windows 10 or 11
- [Python](https://www.python.org/downloads/) 3.10 or newer (nothing else to install)
- VODKA installed and set up (other runners are experimental; see above)
- A graphics card VODKA supports. NVIDIA RTX cards are tested most. AMD and Intel cards work, and their driver tab is experimental.

## Installation

1. **Download** [Sammich-Tuner.zip](https://github.com/SammichVendor/sammich-tuner/releases/latest/download/Sammich-Tuner.zip). This link always gives the newest version.
2. **Extract** it to a folder of your choice, for example `Desktop\Sammich Tuner`.
3. **Install Python** if you don't have it. Open PowerShell and run:
   ```powershell
   winget install Python.Python.3.13
   ```
4. **Run** `Start Sammich Tuner.bat`. If Windows says the publisher couldn't be verified, choose **Run** (or **More info → Run anyway**).

The tuner opens in its own window and offers a short tour the first time. To make a desktop and Start menu shortcut, go to **Backups & profiles → Shortcut**.

## Getting started

1. Press **Auto preset** and choose an approach. Your current settings are backed up first.
2. Play for at least **5 minutes**.
3. Press **Auto preset** again. The tuner judges the session and adjusts.
4. If something looks wrong, open **🩺 Troubleshooter** instead of guessing.
5. Once you're happy, the setup is saved under **Stable settings** for safekeeping.

A real frame rate of **30 fps or more** (60 shown with 2x frame generation) is treated as stable for these runners.

## Updates

The tuner checks this page once a day. When a new version is out, a banner shows what's new and an **Update** button installs it and restarts. Your settings, history and notes are kept, and the previous version is saved in case you need it.

Every update is **cryptographically signed**. The tuner verifies the signature and the file before installing, and refuses anything that wasn't published by this project.

The full source is in this repository: [`sammich_tuner.py`](sammich_tuner.py) is the same file the release zip contains.

## Privacy

- Everything stays on your PC: your settings, session history, notes and backups.
- The tuner contains nothing that identifies you, and on screen your user folder is shown as `~`.
- It only goes online to read public GitHub pages: this page for tuner updates, and VODKA's public repository for its release notes, settings list and video memory model. None of these requests send anything about you or your PC.
- **Share report** sends nothing by itself. It opens a pre-filled GitHub issue that you can read and edit before posting.
- It runs as a small local web page in its own window, reachable only from your own PC.

## Known limitations

- **Still in progress:** suggestions are educated guesses that improve with each session. Some settings still need a manual touch, particularly after a runner update changes how they behave.
- **Other runners are untested:** only VODKA is fully supported. Other runners have had brief trials only, so issues with them are unknown.
- **New VODKA settings:** the update check finds new settings and puts them on the Tune tab, but Auto leaves them alone until the tuner is updated to understand them.
- **Video memory estimates run low:** VODKA's model counts only the big features (resolution, upscaler, Ray Reconstruction, frame generation), not shadows, reflections or streaming. Real sessions often use more, which is why the tuner shows both.
- **AMD and Intel driver settings are experimental:** they were built from the vendors' official documentation, not tested on every card. Check your driver app after the game closes.
- **Driver texture overrides** don't always take effect in DirectX 12 games, and the runners render through DirectX 12. Compare before and after.
- **Older GPUs:** cards without hardware ray tracing or mesh shaders (such as the GTX 10 series) are below what the runners need.
- **16 GB of system RAM is tight:** the game alone can use 15 GB or more. Close other apps and keep Windows' page file on.

## Disclaimer

Sammich Tuner is an unofficial, fan-made tool. It is not affiliated with or endorsed by Rockstar Games, Take-Two Interactive, NVIDIA, AMD, Intel, or the VODKA or LarpCity projects. It only changes the runners' own settings files and your graphics driver settings, and it backs up the settings file before every change. Use it at your own risk.
