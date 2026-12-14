<div align="center">

# 🥪 Sammich Tuner

**A graphics tuning companion built for the VODKA GTA VI runner on Windows**

![Platform](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-0078D6)
![Python](https://img.shields.io/badge/python-3.10%2B-3776AB)
![Status](https://img.shields.io/badge/status-work%20in%20progress-orange)
![Updates](https://img.shields.io/badge/updates-signed-success)

[**⬇ Download the latest version**](https://github.com/SammichVendor/sammich-tuner/releases/latest/download/Sammich-Tuner.zip) · [Release notes](https://github.com/SammichVendor/sammich-tuner/releases) · [Report an issue](https://github.com/SammichVendor/sammich-tuner/issues)

</div>

---

> [!NOTE]
> **Sammich Tuner is a work in progress.** The runners it supports change often, and every PC is different. The tuner gets most setups to a good place on its own, but expect to make an occasional manual adjustment, especially right after a runner update. Feedback and bug reports are welcome.

## What it does

VODKA exposes more than a hundred graphics settings, many undocumented and some known to cause crashes, glitches or stutter. Sammich Tuner puts them all in one clear window and helps you find settings that look good **and** run well on your PC.

It reads your hardware, the runner's settings file and the runner's own session logs. It explains what each setting does and what it can break, proposes changes based on how your last sessions actually ran, and keeps a way back to a setup that worked.

## Features

### Tuning
- **Every setting, explained:** plain-language descriptions, when each change takes effect, and warnings for values with known crashes, visual problems or no effect.
- **Auto preset:** scans your GPU, CPU and RAM, then tunes over a few play sessions. *Climb up* raises quality one step at a time; *Start at max* begins high and backs off whatever causes trouble.
- **Learns from your sessions:** judges each session from the runner's logs (frame rate, video memory, stutter, crashes) and tells CPU-side stutter from GPU-side stutter, so it lowers the right settings.
- **Stable snapshots:** remembers setups that ran well and restores one in a click.

### Troubleshooting
- **Report a problem:** tick what you saw, such as blocky shadows, flickering car windows, ghosting, things popping in and out or crashes. The tuner suggests the most likely setting to change, follows up after your next session, keeps what helped and undoes what didn't.
- **Keep what you love:** mark any setting as *keep as is* and the tuner works around it.
- **Live session view:** real-time frame rate, video memory and hitches while you play, with a preview of how the session will be judged.
- **Runner updates explained:** when VODKA updates, its release notes are summarized in plain words, with settings worth revisiting because of the update.

### Convenience
- **NVIDIA driver settings** (anisotropic filtering, texture filtering quality, power mode and more), applied only to the game's profile and fully reversible.
- **Open and close VODKA** from the tuner, with prompts so the launcher never overwrites your changes.
- **Backups before every change**, named profiles, and a full change history.
- **Guided tours** for every tab, and a short tour of what's new after each update.

## Supported runners

Sammich Tuner was designed around **VODKA**, and VODKA is where it works best. Every feature is built and tested against it.

| Runner | Status |
|---|---|
| **VODKA** | ✅ **Fully supported.** The focus of the project: settings, Auto preset, live sessions, Report a problem, update notes, launch and close. |
| **LarpCity Community** and other larp-based runners | ⚠️ **Experimental.** The tuner can find them and change their settings, but this has only been tried briefly to confirm it works. It hasn't been tested in regular play, so problems are unknown. |

> [!WARNING]
> Using Sammich Tuner with runners other than VODKA is **at your own discretion**. Settings, log formats and behavior differ between runners, so advice, Auto preset decisions and problem fixes may be wrong or have no effect. Your settings file is still backed up before every change.

The tuner finds installed runners automatically; you can switch between them at the top of the window.

## Requirements

- Windows 10 or 11
- [Python](https://www.python.org/downloads/) 3.10 or newer (nothing else to install)
- VODKA installed and set up (other runners are experimental; see above)
- An NVIDIA RTX graphics card is recommended. The NVIDIA tab requires one, and the runners themselves are tested mainly on RTX cards.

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
4. If something looks wrong, use **🐞 Report a problem** instead of guessing.
5. Once you're happy, the setup is saved under **Stable settings** for safekeeping.

A real frame rate of **30 fps or more** (60 shown with 2x frame generation) is treated as stable for these runners.

## Updates

The tuner checks this page once a day. When a new version is out, a banner shows what's new and an **Update** button installs it and restarts. Your settings, history and notes are kept, and the previous version is saved in case you need it.

Every update is **cryptographically signed**. The tuner verifies the signature and the file before installing, and refuses anything that wasn't published by this project.

## Privacy

- Everything stays on your PC: your settings, session history, notes and backups.
- The tuner contains nothing that identifies you, and on screen your user folder is shown as `~`.
- It goes online for only two things: checking this page for tuner updates, and (optionally) reading VODKA's public release notes. Neither sends any information about you or your PC.
- It runs as a small local web page in its own window, reachable only from your own PC.

## Known limitations

- **Still in progress:** suggestions are educated guesses that improve with each session. Some settings still need a manual touch, particularly after a runner update changes how they behave.
- **Other runners are untested:** only VODKA is fully supported. Other runners have had brief trials only, so issues with them are unknown.
- **Runner changes:** VODKA updates frequently. New or renamed settings are picked up automatically, but advice for them may lag behind.
- **Driver texture overrides** don't always take effect in DirectX 12 games, and the runners render through DirectX 12. Compare before and after.
- **Older GPUs:** cards without hardware ray tracing or mesh shaders (such as the GTX 10 series) are below what the runners need.

## Disclaimer

Sammich Tuner is an unofficial, fan-made tool. It is not affiliated with or endorsed by Rockstar Games, Take-Two Interactive, NVIDIA, or the VODKA or LarpCity projects. It only changes the runners' own settings files and your NVIDIA driver profile for the game, and it backs up the settings file before every change. Use it at your own risk.
