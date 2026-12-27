#!/usr/bin/env python3
"""Sammich Tuner - fine-tune the visual settings of the VODKA (skuza-oss/vodka) GTA VI
compatibility layer and see the known / possible / experienced problems of each change.

Run:  python sammich_tuner.py            (opens in its own app window)
      python sammich_tuner.py --browser  (opens in your normal browser instead)
      python sammich_tuner.py --settings "C:\\path\\to\\settings.ini"
      python sammich_tuner.py --no-browser --port 8765

Only the Python standard library is used. The page is served on 127.0.0.1 only and every
request must carry a random token, so other websites can't change your files.
Every save makes a timestamped backup first (see the Backups tab).
"""
import statistics
import argparse, datetime, glob, http.server, json, os, re, secrets, shutil, socketserver
import math, subprocess, sys, threading, time, urllib.parse, webbrowser

APP = "Sammich Tuner"
APP_VERSION = "2.37.3"
SCHEMA = json.loads(r'''{"schema":[{"key":"display_mode","section":"picture","label":"Window mode","desc":"Borderless: fills the whole monitor with Direct Flip and instant Alt+Tab (default). Windowed: standard movable window with a frame. Alt+Enter toggles while playing.","values":["default","borderless","windowed"],"effect":"at once","env":"LARP_DISPLAY_MODE","cat":"Display"},{"key":"first_person_fov","section":"picture","label":"First-person field of view","desc":"Base horizontal field of view in first person, at 16:9. Zooming still works.","values":["default","70","71","72","73","74","75","76","77","78","79","80","81","82","83","84","85","86","87","88","89","90","91","92","93","94","95","96","97","98","99","100","101","102","103","104","105","106","107","108","109","110","111","112","113","114","115","116","117","118","119","120"],"effect":"at once","env":null,"cat":"Display"},{"key":"panel_scale","section":"picture","label":"Performance overlay size","desc":"Size of the F9 performance overlay and its text. Large sizes shrink to fit the screen.","values":["default","75%","100%","125%","150%","200%"],"effect":"at once","env":"LARP_PANEL_SCALE","cat":"Display"},{"key":"panel_position","section":"picture","label":"Performance overlay position","desc":"Which corner of the screen shows the F9 performance overlay. Game default is top left.","values":["default","top-left","top-right","bottom-left","bottom-right"],"effect":"at once","env":"LARP_PANEL_POSITION","cat":"Display"},{"key":"menu_scale","section":"picture","label":"Settings menu size","desc":"Size of the F10 settings menu and its text. It stays centered. Game default is 100%.","values":["default","75%","80%","85%","90%","95%","100%","105%","110%","115%"],"effect":"at once","env":"LARP_MENU_SCALE","cat":"Display"},{"key":"overlay_opacity","section":"picture","label":"Overlay opacity","desc":"How see-through F9, F10 and VODKA's notices are. Lower shows more of the game behind them; text stays solid. Game default is 80%.","values":["default","40%","45%","50%","55%","60%","65%","70%","75%","80%","85%","90%","95%","100%"],"effect":"at once","env":"LARP_OVERLAY_OPACITY","cat":"Display"},{"key":"perf_alerts","section":"picture","label":"Perf Alerts","desc":"VODKA's on-screen warning when video memory, RAM or shader compiling hurts fps (F11 hides it). Auto warns only on sustained problems; Always also shows what limits fps at the top; Off shows none.","values":["default","auto","always","off"],"effect":"at once","env":null,"cat":"Display"},{"key":"hdr","section":"picture","label":"HDR10","desc":"HDR10 output (BT.2020 PQ). Requires Windows HDR turned on for your display; falls back cleanly to SDR otherwise.","values":["default","off","on"],"effect":"at the next start (the title queries HDR capability once at startup)","env":"LARP_HDR","cat":"Display"},{"key":"hdr_peak_brightness","section":"picture","label":"HDR peak brightness","desc":"Brightest highlights in HDR, in nits. Set it to your display's peak brightness. The game's default is 1000. Only matters with HDR10 on.","values":["default","400","500","600","700","800","900","1000","1100","1200","1300","1400","1500","1600","1700","1800","1900","2000","2500","3000","4000"],"effect":"at once","env":null,"cat":"Display"},{"key":"hdr_black_level","section":"picture","label":"HDR black level","desc":"How dark the shadows get in HDR. Lower gives deeper blacks. The game's default is 50. Only matters with HDR10 on.","values":["default","0","5","10","15","20","25","30","35","40","45","50","55","60","65","70","75","80","85","90","95","100"],"effect":"at once","env":null,"cat":"Display"},{"key":"hdr_brightness","section":"picture","label":"HDR brightness","desc":"Overall brightness of the picture in HDR. Highlights stay under the peak brightness. The game's default is 50. Only matters with HDR10 on.","values":["default","0","5","10","15","20","25","30","35","40","45","50","55","60","65","70","75","80","85","90","95","100"],"effect":"at once","env":null,"cat":"Display"},{"key":"hdr_paper_white","section":"picture","label":"HDR HUD brightness","desc":"Brightness of the HUD, the game's menus and the F9 and F10 overlays in HDR, in nits. The default is 150. Only matters with HDR10 on.","values":["default","80","100","120","150","180","203","250","300","400","500"],"effect":"at once","env":"LARP_HDR_PAPER_WHITE","cat":"Display"},{"key":"frame_rate","section":"picture","label":"Frame-rate cap","desc":"Frames a second the title aims for: the frame interval it asks for and the least step of its game clock.","values":["default","20","30","40","60","120"],"effect":"at once","env":"LARP_FRAME_RATE","cat":"Display"},{"key":"frame_pacing","section":"picture","label":"Smooth frame pacing","desc":"Keeps frames evenly spaced when the game runs below the frame rate limit (on by default in 0.9). May add a little input delay.","values":["default","off","on"],"effect":"at once","env":"LARP_FRAME_PACING","cat":"Display","since":"0.9.0"},{"key":"perf_overlay","section":"picture","label":"Performance overlay","desc":"VODKA's own frame rate display. Simple is a compact counter, full adds frame times, hardware use and video memory. F9 switches it in game. Default is off.","values":["default","simple","full"],"effect":"at once","env":"LARP_PERF_OVERLAY","cat":"Display","since":"0.9.1"},{"key":"upscaler","section":"picture","label":"Upscaler","desc":"What upscales the picture: NVIDIA DLSS, or AMD FSR (FSR 4 on the AMD cards that have it, else FSR 3.1), in place of the title's own, which renders at two thirds of the output size (off).","values":["default","off","dlss","fsr","xess"],"effect":"at once: the title makes its renderer's resources again","env":"LARP_UPSCALER","cat":"Upscaling & frame generation"},{"key":"upscaler_mode","section":"picture","label":"Upscaler mode","desc":"Render size while DLSS or FSR upscales, each side as a part of the output's: native 1.0 (DLAA under DLSS, Native AA under FSR; Series X only, needs the most VRAM), ultra quality 0.77, quality 0.667, balanced 0.58, performance 0.5, ultra performance 0.333, to the nearest multiple of 16 pixels.","values":["default","native","ultra quality","quality","balanced","performance","ultra performance"],"effect":"at once: the title makes its renderer's resources again","env":"LARP_UPSCALER_SCALE","cat":"Upscaling & frame generation"},{"key":"upscaler_sharpening","section":"picture","label":"Upscaler sharpening","desc":"Sharpening strength for the upscaled picture (off to 1.0). RCAS or NIS work with DLSS and FSR; CAS with DLSS only.","values":["default","off","0.1","0.2","0.3","0.4","0.5","0.6","0.7","0.8","0.9","1"],"effect":"at once","env":"LARP_SHARPENING","cat":"Upscaling & frame generation"},{"key":"upscaler_sharpener","section":"picture","label":"Sharpening filter","desc":"Which sharpening filter runs on the upscaled picture: AMD RCAS (default; anti-ringing and denoise), NVIDIA NIS (VODKA 0.8.0+), both with DLSS or FSR, or AMD CAS (micro-contrast, DLSS only). Switches live.","values":["default","rcas","cas","nis"],"effect":"at once","env":"LARP_SHARPENER","cat":"Upscaling & frame generation"},{"key":"ray_reconstruction","section":"picture","label":"Ray Reconstruction","desc":"Use DLSS to denoise ray-traced reflections and shadows. Requires nvngx_dlssd.dll. The title's spatial filters are configured at startup.","values":["default","off","on"],"effect":"at once","env":"LARP_RR","cat":"Upscaling & frame generation"},{"key":"neural_rendering","section":"picture","label":"Neural Rendering (DLSS 5)","desc":"Experimental, off by default. Redraws lighting and detail with NVIDIA's neural model. Costs fps and video memory. Needs native Windows, an upscaler, and the Neural Rendering download from VODKA's Get Runtimes (System). RTX 50 uses NVIDIA's signed runtime; RTX 20/30/40 use a hash-pinned openNR loader and NVIDIA driver 610.88+.","values":["default","off","on"],"effect":"at once","env":null,"cat":"Upscaling & frame generation"},{"key":"neural_rendering_scale","section":"picture","label":"Neural Rendering resolution","desc":"Resolution the Neural Rendering model works at. Lower takes less GPU work and less fine detail; the display resolution stays the same. Only matters with Neural Rendering on.","values":["default","100%","75%","50%","25%"],"effect":"at once","env":null,"cat":"Upscaling & frame generation"},{"key":"neural_rendering_style","section":"picture","label":"Neural Rendering style","desc":"Natural keeps the game's exposure and colours (the default since VODKA 0.9). Standard and cinematic add stronger contrast and darker shadows.","values":["default","natural","standard","cinematic"],"effect":"at once","env":null,"cat":"Upscaling & frame generation","since":"0.9.0"},{"key":"neural_rendering_strength","section":"picture","label":"Neural Rendering strength","desc":"Blends DLSS 5's picture with the game's own, in linear light. Lower keeps more of the original lighting.","values":["default","100%","80%","60%","40%","20%"],"effect":"at once","env":null,"cat":"Upscaling & frame generation","since":"0.9.0"},{"key":"neural_rendering_detail","section":"picture","label":"Neural Rendering detail","desc":"Fine surface detail and micro-contrast DLSS 5 adds. Lower reduces the sharpening look without lowering resolution.","values":["default","100%","75%","50%","25%"],"effect":"at once","env":null,"cat":"Upscaling & frame generation","since":"0.9.0"},{"key":"neural_rendering_local_tone","section":"picture","label":"Neural Rendering local tone","desc":"Local contrast and tone mapping from DLSS 5 (default 0%).","values":["default","0%","25%","50%","75%","100%"],"effect":"at once","env":null,"cat":"Upscaling & frame generation","since":"0.9.0"},{"key":"neural_rendering_skin_detail","section":"picture","label":"Neural Rendering skin detail","desc":"Detail strength on character skin. Auto follows the model's default.","values":["default","auto","0%","25%","50%","75%","100%"],"effect":"at once","env":null,"cat":"Upscaling & frame generation","since":"0.9.0"},{"key":"neural_rendering_auto_mask","section":"picture","label":"Neural Rendering auto mask","desc":"Lets DLSS 5 mask characters and foreground elements on its own (default on).","values":["default","off","on"],"effect":"at once","env":null,"cat":"Upscaling & frame generation","since":"0.9.0"},{"key":"neural_rendering_preset","section":"picture","label":"Neural Rendering preset","desc":"Model variant: Auto lets the driver choose, A is the main model, B is lighter and faster.","values":["default","auto","a","b"],"effect":"at once","env":null,"cat":"Upscaling & frame generation","since":"0.9.0"},{"key":"neural_rendering_passes","section":"picture","label":"Neural Rendering passes","desc":"Stacks DLSS 5 more than once. Extra passes cost a lot of GPU time and video memory; 8 GB cards always run 1x.","values":["default","1x","2x","3x"],"effect":"at once","env":null,"cat":"Upscaling & frame generation","since":"0.9.0"},{"key":"frame_generation","section":"picture","label":"Frame generation","desc":"Pictures generated between the title's frames: one, two or three to each (2x to 4x; FSR is 2x; XeSS is 2x on NVIDIA/AMD and up to 4x on Intel Arc). Needs DLSS, FSR or XeSS upscaling.","values":["default","off","2x","3x","4x"],"effect":"at once","env":"LARP_FRAME_GENERATION","cat":"Upscaling & frame generation"},{"key":"frame_generator","section":"picture","label":"Frame generator","desc":"What generates the pictures between the title's frames: NVIDIA DLSS frame generation (Streamline; RTX 40/50 or MFG-Unlocker), AMD FSR (2x on any card), or Intel XeSS (2x on NVIDIA/AMD, 2x-4x on Intel Arc; libxess_fg.dll + libxell.dll in xess\\ beside vodka.exe; takes effect on restart).","values":["default","dlss","fsr","xess"],"effect":"at once","env":"LARP_FRAME_GENERATOR","cat":"Upscaling & frame generation"},{"key":"reflex","section":"picture","label":"NVIDIA Reflex","desc":"The driver starts each frame's game tick as late as the card can take the frame, so what the pad does shows sooner. Boost also holds the card at its highest clock. NVIDIA cards.","values":["default","off","on","boost"],"effect":"at once","env":"LARP_REFLEX","cat":"Upscaling & frame generation"},{"key":"frame_warp","section":"picture","label":"Reflex 2 Frame Warp (experimental)","desc":"Experimental, off by default. Warps each finished frame to your latest camera aim right before it's shown, for lower input lag; the HUD isn't warped. NVIDIA RTX only, needs an upscaler, and works alone or with DLSS frame generation (not FSR or XeSS frame generation). Needs NVIDIA's nvngx_latewarp.dll: install \"NVIDIA Reflex 2 Frame Warp\" from VODKA's System \u2192 Get Runtimes (VODKA 0.7.5+).","values":["default","off","on"],"effect":"at once","env":null,"cat":"Upscaling & frame generation"},{"key":"frame_warp_reach","section":"picture","label":"Frame Warp reach","desc":"How far (in degrees) Frame Warp may turn a frame; it uses less in third person, in vehicles and at low fps. Above 1.9\u00b0 leaves NVIDIA's cleanest setting and edges smear more. Only matters with Frame Warp on.","values":["default","1.0","1.5","1.9","2.5","3.0","4.0"],"effect":"at once","env":"LARP_FRAME_WARP_MAX_DEG","cat":"Upscaling & frame generation"},{"key":"texture_detail","section":"picture","label":"Texture detail","desc":"Streamed textures one or two levels coarser than the title asks for, at every distance: each level down takes about three quarters off the nearest textures' memory on the card. For a card whose memory fills (the VRAM row of the panel, F9).","values":["default","full","1 level down","2 levels down"],"effect":"at once","env":"LARP_TEXTURE_DETAIL","cat":"Textures & streaming"},{"key":"depth_of_field","section":"picture","label":"Depth of field","desc":"Experimental. Off: no depth-of-field blur, everything stays in focus.","values":["default","off","on"],"effect":"at the next start (the title's shaders are translated with it once, at start)","env":"LARP_DEPTH_OF_FIELD","cat":"Screen effects"},{"key":"first_person","section":"picture","label":"First-person view","desc":"Switches to the character's view on foot and while driving. F7 also toggles it. Game build 1.0.2.1 only.","values":["default","off","on"],"effect":"at once","env":"LARP_FIRST_PERSON","cat":"World & CPU load"},{"key":"vignette","section":"picture","label":"Vignette","desc":"Experimental. Off: the corners of the picture are not darkened (the final pass runs a little slower).","values":["default","off","on"],"effect":"at the next start (the title's shaders are translated with it once, at start)","env":"LARP_VIGNETTE","cat":"Screen effects"},{"key":"color_filter","section":"picture","label":"Colour filter (yellow cast)","desc":"Reduces the game's yellow cast. 0% leaves it unchanged; 100% is the strongest correction.","values":["default","0%","25%","50%","75%","100%"],"effect":"at once","env":"LARP_COLOR_FILTER","cat":"Screen effects","since":"0.9.0"},{"key":"aim_vignette","section":"picture","label":"Aim and speed vignette","desc":"Experimental, game build 1.0.2.1 only. Off: no dark vignette when aiming or moving fast; the exposure then stays as it is too.","values":["default","off","on"],"effect":"at the next start (the title's code is patched for it once, before it runs)","env":"LARP_AIM_VIGNETTE","cat":"Screen effects"},{"key":"dark_edges","section":"picture","label":"Dark screen edges","desc":"Experimental, partial: if square blocks show, turn it back on. Off: the top, bottom and sides are not darkened.","values":["default","off","on"],"effect":"at the next start (the title's shaders are translated with it once, at start)","env":"LARP_DARK_EDGES","cat":"Screen effects"},{"key":"heat_haze","section":"picture","label":"Heat haze","desc":"Experimental. Off: skips heat shimmer distortion while keeping sky and atmosphere intact.","values":["default","off","on"],"effect":"at the next start (the title's shaders are translated with it once, at start)","env":"LARP_HEAT_HAZE","cat":"Screen effects"},{"key":"draw_scale","section":"picture","label":"Draw distance scale","desc":"Scales object and grass detail distances and raises small-object culling below 100% to cut CPU draw calls live.","values":["default","20%","30%","40%","50%","60%","70%","80%","90%","100%","125%","150%"],"effect":"at once","env":"LARP_DRAW_SCALE","cat":"World & CPU load"},{"key":"crowd_density","section":"picture","label":"Crowd density","desc":"Scales ambient pedestrian and scenario spawn density live (0% to 150%) to cut CPU AI and draw load (1.0.2.1).","values":["default","0%","10%","25%","40%","50%","65%","75%","85%","100%","125%","150%"],"effect":"at once","env":"LARP_CROWD_DENSITY","cat":"World & CPU load"},{"key":"traffic_density","section":"picture","label":"Traffic density","desc":"Scales road and parked vehicle spawn density live (0% to 150%) to cut CPU simulation and draw load (1.0.2.1).","values":["default","0%","10%","25%","40%","50%","65%","75%","85%","100%","125%","150%"],"effect":"at once","env":"LARP_TRAFFIC_DENSITY","cat":"World & CPU load"},{"key":"scaling_mode","section":"picture","label":"Render scale (title's)","desc":"The title's own render size as a part of the output size; while DLSS or FSR upscales its size is used instead.","values":["default","1/1","1/2","2/3","3/4","4/5","5/6","7/8","9/10","11/12","14/15","29/30"],"effect":"at once: the title makes its renderer's resources again","env":null,"cat":"Upscaling & frame generation"},{"key":"taa","section":"picture","label":"Temporal anti-aliasing","desc":"The title's temporal anti-aliasing: 0 turns it off, above 0 on (1 is the title's default).","values":["default","0","1","2"],"effect":"at once: the title makes its renderer's resources again","env":null,"cat":"Upscaling & frame generation"},{"key":"motion_blur","section":"picture","label":"Motion blur","desc":"The title's motion blur.","values":["default","off","on"],"effect":"at once: the title makes its renderer's resources again","env":null,"cat":"Screen effects"},{"key":"motion_blur_limit","section":"picture","label":"Motion blur limit","desc":"Longest blur, the limit of the motion blur's length (the title's default is 16).","values":["default","4","8","12","16","24","32"],"effect":"at once","env":null,"cat":"Screen effects"},{"key":"motion_blur_scale","section":"picture","label":"Motion blur scale","desc":"Strength of the motion blur, a factor on its length (the title's default is 1).","values":["default","0.25","0.5","0.75","1","1.5","2"],"effect":"at once","env":null,"cat":"Screen effects"},{"key":"gamma","section":"picture","label":"Gamma","desc":"The picture's gamma, 2.4 at the title's default of 15 (gamma x 0.0533 + 1.6).","values":["default","0","1","2","3","4","5","6","7","8","9","10","11","12","13","14","15","16","17","18","19","20","21","22","23","24","25","26","27","28","29","30"],"effect":"at once","env":null,"cat":"Display"},{"key":"sync_interval","section":"picture","label":"Sync interval","desc":"Display refreshes a frame; it sets the frame rate only while the frame-rate cap is 0.","values":["default","1","2","3","4"],"effect":"at once: the title makes its renderer's resources again","env":null,"cat":"Display"},{"key":"desired_fps","section":"untested","label":"Desired frame rate","desc":"A frame rate the title keeps beside the cap; no reader of it was found.","values":["default","30","40","60"],"effect":"at once","env":null,"cat":"World & CPU load"},{"key":"directional_shadow_quality","section":"untested","label":"Sun shadow quality","desc":"Quality of the sun's shadows.","values":["default","low","medium","high","ultra"],"effect":"at once: the title makes its renderer's resources again","env":null,"cat":"Lighting & shadows"},{"key":"global_illumination_quality","section":"untested","label":"Global illumination quality","desc":"Quality of the global illumination.","values":["default","low","medium","high","ultra"],"effect":"at once: the title makes its renderer's resources again","env":null,"cat":"Lighting & shadows"},{"key":"graphics_quality_preset","section":"untested","label":"Graphics quality preset","desc":"The title's graphics preset number; no reader of it was found.","values":["default","0","1","2","3"],"effect":"at once","env":null,"cat":"World & CPU load"},{"key":"lighting_quality","section":"untested","label":"Lighting quality","desc":"Quality of the lighting.","values":["default","low","medium","high","ultra"],"effect":"at once","env":null,"cat":"Lighting & shadows"},{"key":"local_shadow_quality","section":"untested","label":"Local shadow quality","desc":"Quality of the shadows of local lights.","values":["default","low","medium","high","ultra"],"effect":"at once: the title makes its renderer's resources again","env":null,"cat":"Lighting & shadows"},{"key":"mirror_quality","section":"untested","label":"Mirror quality","desc":"Quality of mirror reflections.","values":["default","low","medium","high","ultra"],"effect":"at once: the title makes its renderer's resources again","env":null,"cat":"Ray tracing & reflections"},{"key":"particle_quality","section":"untested","label":"Particle quality","desc":"Quality of particles.","values":["default","low","medium","high","ultra"],"effect":"at once","env":null,"cat":"Water, fog & particles"},{"key":"reflection_quality","section":"untested","label":"Reflection quality","desc":"Quality of reflections.","values":["default","low","medium","high","ultra"],"effect":"at once: the title makes its renderer's resources again","env":null,"cat":"Ray tracing & reflections"},{"key":"subsurface_scatter_quality","section":"untested","label":"Subsurface scattering","desc":"Quality of subsurface scattering (skin and the like).","values":["default","low","medium","high","ultra"],"effect":"at once: the title makes its renderer's resources again","env":null,"cat":"Lighting & shadows"},{"key":"tessellation","section":"untested","label":"Tessellation","desc":"Tessellation level.","values":["default","low","medium","high","ultra"],"effect":"at once","env":null,"cat":"Detail & distance"},{"key":"texture_quality","section":"untested","label":"Texture quality","desc":"Texture quality; no reader of it was found.","values":["default","low","medium","high","ultra"],"effect":"at once","env":null,"cat":"Textures & streaming"},{"key":"volumetrics_quality","section":"untested","label":"Volumetrics quality","desc":"Quality of volumetric effects (fog, light shafts).","values":["default","low","medium","high","ultra"],"effect":"at once","env":null,"cat":"Water, fog & particles"},{"key":"water_quality","section":"untested","label":"Water quality","desc":"Quality of water.","values":["default","low","medium","high","ultra"],"effect":"at once","env":null,"cat":"Water, fog & particles"},{"key":"async_compute_enabled","section":"untested","label":"Asynchronous compute","desc":"Lets the title run work on its asynchronous compute queue.","values":["default","off","on"],"effect":"at once","env":null,"cat":"Engine internals"},{"key":"alpha_transmission","section":"untested","label":"Light through thin surfaces","desc":"Quality of light through thin surfaces (leaves, cloth).","values":["default","low","medium","high","ultra"],"effect":"at once","env":null,"cat":"Lighting & shadows"},{"key":"bvh_quality","section":"untested","label":"Ray-tracing structure quality","desc":"Quality of the ray-tracing structures.","values":["default","low","medium","high","ultra"],"effect":"at once","env":null,"cat":"Ray tracing & reflections"},{"key":"damage_models_enabled","section":"untested","label":"Damage models","desc":"Damage models of vehicles and objects.","values":["default","off","on"],"effect":"at once","env":null,"cat":"World & CPU load"},{"key":"decal_quality","section":"untested","label":"Decal quality","desc":"Quality of decals.","values":["default","low","medium","high","ultra"],"effect":"at once","env":null,"cat":"Detail & distance"},{"key":"decoration_resolution_shift","section":"untested","label":"Decoration texture shift","desc":"Resolution of decoration textures, as a power-of-two shift down.","values":["default","0","1","2","3"],"effect":"at once: the title makes its renderer's resources again","env":null,"cat":"Textures & streaming"},{"key":"deepsurface_quality","section":"untested","label":"Deep surface quality","desc":"Quality of deep surfaces (snow, mud, sand that deforms).","values":["default","low","medium","high","ultra"],"effect":"at once: the title makes its renderer's resources again","env":null,"cat":"Detail & distance"},{"key":"directional_screen_space_shadow_quality","section":"untested","label":"Sun screen-space shadows","desc":"Quality of the sun's screen-space shadows.","values":["default","0","1","2","3"],"effect":"at once","env":null,"cat":"Lighting & shadows"},{"key":"fur_display_quality","section":"untested","label":"Fur display quality","desc":"Quality of fur.","values":["default","low","medium","high","ultra"],"effect":"at once","env":null,"cat":"Detail & distance"},{"key":"grass_lod","section":"untested","label":"Grass detail distance","desc":"Distance scale of grass detail.","values":["default","0.25","0.5","0.75","1","1.5","2","4"],"effect":"at once","env":null,"cat":"Detail & distance"},{"key":"hair_gpu_memory_budget","section":"untested","label":"Hair memory budget","desc":"Memory budget of hair on the card.","values":["default","low","medium","high","ultra"],"effect":"at once","env":null,"cat":"Detail & distance"},{"key":"hair_simulation_quality","section":"untested","label":"Hair simulation quality","desc":"Quality of the hair simulation.","values":["default","low","medium","high","ultra"],"effect":"at once","env":null,"cat":"Detail & distance"},{"key":"lod_scale","section":"untested","label":"Object detail distance","desc":"Distance scale of object detail.","values":["default","0.25","0.5","0.75","1","1.5","2","4"],"effect":"at once","env":null,"cat":"Detail & distance"},{"key":"tex_lod_scale_global","section":"untested","label":"Texture distance, all","desc":"Texture detail distance scale, all textures.","values":["default","0.25","0.5","0.75","1","1.5","2","4"],"effect":"at once","env":null,"cat":"Textures & streaming"},{"key":"tex_lod_scale_mat_high","section":"untested","label":"Texture distance, high mat","desc":"Texture detail distance scale, high-detail materials.","values":["default","0.0625","0.125","0.1875","0.25","0.375","0.5","1"],"effect":"at once","env":null,"cat":"Textures & streaming"},{"key":"tex_lod_scale_mat_med","section":"untested","label":"Texture distance, medium mat","desc":"Texture detail distance scale, medium-detail materials.","values":["default","0.125","0.25","0.375","0.5","0.75","1","2"],"effect":"at once","env":null,"cat":"Textures & streaming"},{"key":"tex_lod_scale_mat_low","section":"untested","label":"Texture distance, low mat","desc":"Texture detail distance scale, low-detail materials.","values":["default","0.25","0.5","0.75","1","1.5","2","4"],"effect":"at once","env":null,"cat":"Textures & streaming"},{"key":"tex_lod_scale_buildings","section":"untested","label":"Texture distance, buildings","desc":"Texture detail distance scale, buildings.","values":["default","0.25","0.5","0.75","1","1.5","2","4"],"effect":"at once","env":null,"cat":"Textures & streaming"},{"key":"tex_lod_scale_objects","section":"untested","label":"Texture distance, objects","desc":"Texture detail distance scale, objects.","values":["default","0.25","0.5","0.75","1","1.5","2","4"],"effect":"at once","env":null,"cat":"Textures & streaming"},{"key":"tex_lod_scale_hd","section":"untested","label":"Texture distance, HD models","desc":"Texture detail distance scale, high-detail models.","values":["default","0.25","0.5","0.75","1","1.5","2","4"],"effect":"at once","env":null,"cat":"Textures & streaming"},{"key":"tex_lod_scale_orphan_hd","section":"untested","label":"Texture distance, lone HD","desc":"Texture detail distance scale, high-detail models without a parent.","values":["default","0.25","0.5","0.75","1","1.5","2","4"],"effect":"at once","env":null,"cat":"Textures & streaming"},{"key":"tex_lod_scale_lod","section":"untested","label":"Texture distance, distant","desc":"Texture detail distance scale, distant models.","values":["default","0.5","1","1.5","2","3","4","8"],"effect":"at once","env":null,"cat":"Textures & streaming"},{"key":"tex_lod_scale_slod1","section":"untested","label":"Texture distance, far 1","desc":"Texture detail distance scale, far models, level 1.","values":["default","1","2","3","4","6","8","16"],"effect":"at once","env":null,"cat":"Textures & streaming"},{"key":"tex_lod_scale_slod2","section":"untested","label":"Texture distance, far 2","desc":"Texture detail distance scale, far models, level 2.","values":["default","2","4","6","8","12","16","32"],"effect":"at once","env":null,"cat":"Textures & streaming"},{"key":"tex_lod_scale_slod3","section":"untested","label":"Texture distance, far 3","desc":"Texture detail distance scale, far models, level 3.","values":["default","4","8","12","16","24","32","64"],"effect":"at once","env":null,"cat":"Textures & streaming"},{"key":"tex_lod_scale_slod4","section":"untested","label":"Texture distance, far 4","desc":"Texture detail distance scale, far models, level 4.","values":["default","8","16","24","32","48","64","128"],"effect":"at once","env":null,"cat":"Textures & streaming"},{"key":"small_cull_threshold","section":"untested","label":"Small object cull size","desc":"Size under which small objects are not drawn.","values":["default","0","0.5","1","2","4"],"effect":"at once","env":null,"cat":"Detail & distance"},{"key":"max_tex_upgrades_per_frame","section":"untested","label":"Texture upgrades a frame","desc":"Texture detail upgrades the streamer makes a frame at most.","values":["default","1","2","5","10","20","40"],"effect":"at once","env":null,"cat":"Textures & streaming"},{"key":"texture_streaming_quality","section":"untested","label":"Texture streaming quality","desc":"Quality of texture streaming.","values":["default","low","medium","high","ultra"],"effect":"at once","env":null,"cat":"Textures & streaming"},{"key":"lens_flares_screen_res_div_exponent","section":"untested","label":"Lens flare resolution shift","desc":"Resolution of lens flares, as a power-of-two division of the screen.","values":["default","0","1","2","3","4"],"effect":"at once","env":null,"cat":"Screen effects"},{"key":"ped_max_texture_quality","section":"untested","label":"People texture limit","desc":"Highest texture quality of people.","values":["default","low","medium","high","ultra"],"effect":"at once","env":null,"cat":"Textures & streaming"},{"key":"ped_prop_max_texture_quality","section":"untested","label":"People props texture limit","desc":"Highest texture quality of people's props.","values":["default","low","medium","high","ultra"],"effect":"at once","env":null,"cat":"Textures & streaming"},{"key":"pom_quality","section":"untested","label":"Parallax occlusion quality","desc":"Quality of parallax occlusion mapping.","values":["default","low","medium","high","ultra"],"effect":"at once","env":null,"cat":"Detail & distance"},{"key":"rt_directional_shadows","section":"untested","label":"Ray-traced sun shadows","desc":"Ray-traced shadows of the sun.","values":["default","low","medium","high","ultra"],"effect":"at once","env":null,"cat":"Ray tracing & reflections"},{"key":"rt_local_shadows","section":"untested","label":"Ray-traced local shadows","desc":"Ray-traced shadows of local lights.","values":["default","low","medium","high","ultra"],"effect":"at once","env":null,"cat":"Ray tracing & reflections"},{"key":"rt_lod_light_shadows","section":"untested","label":"Ray-traced distant lights","desc":"Ray-traced shadows of distant lights.","values":["default","off","on"],"effect":"at once","env":null,"cat":"Ray tracing & reflections"},{"key":"rt_dynamic_shadows","section":"untested","label":"Ray-traced moving shadows","desc":"Ray-traced shadows of moving objects.","values":["default","off","on"],"effect":"at once","env":null,"cat":"Ray tracing & reflections"},{"key":"full_reflections","section":"picture","label":"Full-detail reflections","desc":"Ray-traced reflections at full detail on every quality level, like the game's Ultra does. Sharper water and glass; costs GPU time.","values":["default","off","on"],"effect":"at the next start","env":"LARP_FULL_REFLECTIONS","cat":"Ray tracing & reflections","since":"0.9.0"},{"key":"raw_reflections","section":"picture","label":"Raw reflections","desc":"Sharper, fuller reflections, especially on water at night: the game hands them over unfiltered and Ray Reconstruction cleans them. Costs some GPU time and about 200 MB of video memory. Needs an NVIDIA RTX card with DLSS and Ray Reconstruction on at the start; both stay on while it runs.","values":["default","off","on"],"effect":"at the next start","env":"LARP_RR_RAW","cat":"Ray tracing & reflections","since":"0.9.1"},{"key":"shadow_alpha_shadow_quality","section":"untested","label":"See-through shadow quality","desc":"Quality of shadows of see-through surfaces.","values":["default","low","medium","high","ultra"],"effect":"at once","env":null,"cat":"Lighting & shadows"},{"key":"shadow_alpha_tinted_shadows","section":"untested","label":"Tinted see-through shadows","desc":"Tinted shadows of see-through surfaces.","values":["default","off","on"],"effect":"at once","env":null,"cat":"Lighting & shadows"},{"key":"shadow_grass_shadows","section":"untested","label":"Grass shadows","desc":"Quality of grass shadows.","values":["default","low","medium","high","ultra"],"effect":"at once","env":null,"cat":"Lighting & shadows"},{"key":"shadow_long_shadows","section":"untested","label":"Long shadows","desc":"Long shadows.","values":["default","off","on"],"effect":"at once","env":null,"cat":"Lighting & shadows"},{"key":"shadow_particle_shadows","section":"untested","label":"Particle shadows","desc":"Shadows of particles.","values":["default","off","on"],"effect":"at once","env":null,"cat":"Lighting & shadows"},{"key":"shadow_soft_shadows","section":"untested","label":"Soft shadows","desc":"Soft shadows.","values":["default","low","medium","high","ultra"],"effect":"at once: the title makes its renderer's resources again","env":null,"cat":"Lighting & shadows"},{"key":"sharpen_intensity","section":"untested","label":"Sharpening strength (adv.)","desc":"A second sharpening strength, of the advanced part; no reader of it was found.","values":["default","0","0.25","0.5","0.75","1","1.25","1.5","2"],"effect":"at once","env":null,"cat":"Screen effects"},{"key":"ssro_sample_count","section":"untested","label":"Screen-space samples","desc":"Samples of the screen-space reflection and occlusion.","values":["default","1","2","4","8"],"effect":"at once","env":null,"cat":"Lighting & shadows"},{"key":"transfer_queues_enabled","section":"untested","label":"Transfer queues","desc":"Lets the title use its transfer queues.","values":["default","off","on"],"effect":"at once","env":null,"cat":"Engine internals"},{"key":"tree_quality","section":"untested","label":"Tree quality","desc":"Quality of trees.","values":["default","low","medium","high","ultra"],"effect":"at once","env":null,"cat":"Detail & distance"},{"key":"tree_tessellation_enabled","section":"untested","label":"Tree tessellation","desc":"Tessellation of trees.","values":["default","off","on"],"effect":"at once","env":null,"cat":"Detail & distance"},{"key":"imposter_quality","section":"untested","label":"Imposter quality","desc":"Quality of imposters (flat stand-ins for distant objects).","values":["default","low","medium","high","ultra"],"effect":"at once","env":null,"cat":"Detail & distance"},{"key":"vehicle_lod_bias","section":"untested","label":"Vehicle detail bias","desc":"Detail bias of vehicles.","values":["default","-1","-0.5","0","0.5","1"],"effect":"at once","env":null,"cat":"Detail & distance"},{"key":"vehicle_max_texture_quality","section":"untested","label":"Vehicle texture limit","desc":"Highest texture quality of vehicles.","values":["default","low","medium","high","ultra"],"effect":"at once","env":null,"cat":"Textures & streaming"},{"key":"vehicle_hd_count","section":"untested","label":"High-detail vehicles","desc":"Vehicles in high detail at once.","values":["default","0","1","2","3","4","6","8"],"effect":"at once","env":null,"cat":"Detail & distance"},{"key":"volumetrics_lighting_quality","section":"untested","label":"Volumetric lighting quality","desc":"Quality of the lighting of volumetric effects.","values":["default","low","medium","high","ultra"],"effect":"at once: the title makes its renderer's resources again","env":null,"cat":"Water, fog & particles"},{"key":"volumetrics_raymarch_resolution_unclamped","section":"untested","label":"Volumetric full resolution","desc":"Ray marching of volumetric effects at an unclamped resolution.","values":["default","off","on"],"effect":"at once: the title makes its renderer's resources again","env":null,"cat":"Water, fog & particles"},{"key":"water_lighting_quality","section":"untested","label":"Water lighting quality","desc":"Quality of the lighting of water.","values":["default","low","medium","high","ultra"],"effect":"at once: the title makes its renderer's resources again","env":null,"cat":"Water, fog & particles"},{"key":"water_reflection_res_x","section":"untested","label":"Water reflection width","desc":"Width of the water reflection.","values":["default","256","512","1024","2048"],"effect":"at once","env":null,"cat":"Water, fog & particles"},{"key":"water_reflection_res_y","section":"untested","label":"Water reflection height","desc":"Height of the water reflection.","values":["default","128","256","512","1024"],"effect":"at once","env":null,"cat":"Water, fog & particles"},{"key":"water_reflection_ssr","section":"untested","label":"Water screen-space reflection","desc":"Screen-space reflections on water.","values":["default","off","on"],"effect":"at once","env":null,"cat":"Water, fog & particles"},{"key":"water_simulation_quality","section":"untested","label":"Water simulation quality","desc":"Quality of the water simulation.","values":["default","low","medium","high","ultra"],"effect":"at once: the title makes its renderer's resources again","env":null,"cat":"Water, fog & particles"},{"key":"water_surface_wave_sim_quality","section":"untested","label":"Water wave simulation","desc":"Quality of the water surface wave simulation.","values":["default","low","medium","high","ultra"],"effect":"at once","env":null,"cat":"Water, fog & particles"},{"key":"water_tessellation_quality","section":"untested","label":"Water tessellation","desc":"Tessellation of water.","values":["default","low","medium","high","ultra"],"effect":"at once","env":null,"cat":"Water, fog & particles"},{"key":"rain_fix","section":"picture","label":"Rain Fix","desc":"Opt-in fix that turns seasonal wet weather into proper falling rain and keeps rain matched to the weather. Default follows the launcher's toggle; On or Off overrides it at once. Missions and cutscenes keep their own weather.","values":["default","off","on"],"effect":"at once","env":null,"cat":"Water, fog & particles"},{"key":"weapon_max_texture_quality","section":"untested","label":"Weapon texture limit","desc":"Highest texture quality of weapons.","values":["default","low","medium","high","ultra"],"effect":"at once","env":null,"cat":"Textures & streaming"},{"key":"world_height_shadow_quality","section":"untested","label":"Height-map shadow quality","desc":"Quality of the world height-map shadows.","values":["default","0","1","2","3"],"effect":"at once","env":null,"cat":"Lighting & shadows"},{"key":"map_msaa","section":"untested","label":"Map multisampling","desc":"Multisampling of the map.","values":["default","off","on"],"effect":"at once","env":null,"cat":"Detail & distance"},{"key":"vrs_enabled","section":"untested","label":"Variable-rate shading","desc":"Variable-rate shading.","values":["default","off","on"],"effect":"at once","env":null,"cat":"Lighting & shadows"},{"key":"timecycle_quality","section":"untested","label":"Time-of-day quality","desc":"Quality of the time-of-day effects.","values":["default","low","medium","high","ultra"],"effect":"at once","env":null,"cat":"Lighting & shadows"},{"key":"manual_mip_bias","section":"untested","label":"Texture level bias","desc":"Texture level bias added by hand (below 0 sharper, above 0 blurrier).","values":["default","-2","-1","-0.5","0","0.5","1"],"effect":"at once","env":null,"cat":"Textures & streaming"},{"key":"texture_sharpness","section":"picture","label":"Texture sharpness","desc":"Sharp keeps fine texture detail when upscaling, as the game asks (default). Soft is one level softer, for grating or fabric that shimmers. Off looks blurry.","values":["default","sharp","soft","off"],"effect":"at the next start","env":"LARP_SECONDARY_MIP_BIAS","cat":"Textures & streaming","since":"0.9.0"},{"key":"anisotropic_filtering","section":"picture","label":"16x anisotropic filtering","desc":"Keeps roads, floors and walls sharp at low angles (on by default in 0.9). Off uses the game's own lower levels. Changing it prepares some pipelines again.","values":["default","off","on"],"effect":"at the next start","env":"LARP_ANISO_16","cat":"Textures & streaming","since":"0.9.0"},{"key":"left_stick_sensitivity","section":"picture","label":"Left stick sensitivity","desc":"Controller only. How far a full push of the left stick moves or steers. Below 100% you walk and steer less at full push; above 100% you reach full speed sooner. Game default is 100%. Menus always use the original stick response.","values":["default","25%","50%","60%","70%","80%","90%","100%","110%","120%","130%","140%","150%","175%","200%"],"effect":"at once","env":null,"cat":"Controller"},{"key":"left_stick_curve","section":"picture","label":"Left stick curve","desc":"Controller only. Quadratic makes small stick moves gentler (finer control) but a full push still does the full amount. Game default is linear. Menus always use the original stick response.","values":["default","linear","quadratic"],"effect":"at once","env":null,"cat":"Controller"},{"key":"right_stick_sensitivity","section":"picture","label":"Right stick sensitivity","desc":"Controller only. How fast a full push of the right stick turns the camera. Below 100% is slower, above is faster. Game default is 100%. Menus always use the original stick response.","values":["default","25%","50%","60%","70%","80%","90%","100%","110%","120%","130%","140%","150%","175%","200%"],"effect":"at once","env":null,"cat":"Controller"},{"key":"right_stick_curve","section":"picture","label":"Right stick curve","desc":"Controller only. Quadratic makes small camera moves gentler for finer aiming but keeps full-speed turning at full push. Game default is linear. Menus always use the original stick response.","values":["default","linear","quadratic"],"effect":"at once","env":null,"cat":"Controller"}],"categories":["Display","Controller","Upscaling & frame generation","Screen effects","World & CPU load","Textures & streaming","Detail & distance","Lighting & shadows","Ray tracing & reflections","Water, fog & particles","Engine internals"]}''')
UI_HTML = r'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Sammich Tuner</title>
<link rel="icon" type="image/png" href="/icon.png"><link rel="shortcut icon" href="/favicon.ico"><link rel="manifest" href="/manifest.json"><meta name="theme-color" content="#0e1014">
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
:root{--bg:#0e1014;--panel:#161920;--panel2:#1c2029;--line:#2a2f3b;--text:#e6e8ee;--mute:#8d94a5;--acc:#e8b04a;
--ok:#4fbf7f;--info:#5aa2f0;--caution:#e8c14a;--risk:#f0844a;--bad:#ef5b5b;--none:#7c8394;--yours:#b58cf0}
*{box-sizing:border-box}
textarea{background:var(--panel2);color:var(--text);border:1px solid var(--line);border-radius:8px;padding:8px 10px;font:inherit;resize:vertical}
textarea.mono{font-family:Consolas,"Cascadia Mono",monospace;font-size:12px}
textarea:focus{outline:none;border-color:var(--acc)}
textarea::placeholder{color:#6b7283}
html,body{margin:0;background:var(--bg);color:var(--text);font:14px/1.45 "Segoe UI",system-ui,sans-serif}
button,select,input,textarea{font:inherit;color:inherit}
.hgroup{display:flex;flex-direction:column;gap:3px;border:1px solid var(--line);border-radius:9px;padding:3px 7px 6px;background:#ffffff06}
.hgroup .hlabel{font-size:10.5px;text-transform:uppercase;letter-spacing:.6px;color:var(--mute);line-height:1.2}
.hgroup .hbtns{display:flex;gap:6px;align-items:center}
.hgroup.tune{border-color:#3d5a80}.hgroup.tune .hlabel{color:#8fb5e8}
.hgroup.fix{border-color:#6b4a2a}.hgroup.fix .hlabel{color:#e8b48f}
.hgroup.save{border-color:#2f5a44}.hgroup.save .hlabel{color:#8fd6b0}
.toolrow{display:flex;gap:10px;align-items:stretch;flex-wrap:wrap;margin-top:8px}
header{position:sticky;top:0;z-index:5;background:#0b0d11ee;backdrop-filter:blur(6px);border-bottom:1px solid var(--line);padding:10px 18px}
.top{display:flex;align-items:center;gap:14px;flex-wrap:wrap}
h1{font-size:17px;margin:0;letter-spacing:.3px}h1 b{color:var(--acc)}
.chips{display:flex;gap:6px;flex-wrap:wrap}
.chip{background:var(--panel2);border:1px solid var(--line);border-radius:999px;padding:2px 9px;font-size:12px;color:var(--mute);white-space:nowrap}
.chip b{color:var(--text);font-weight:600}.chip.warn{border-color:var(--risk);color:var(--risk)}.chip.good{border-color:#2d5a40}
.spacer{flex:1}
.btn{background:var(--panel2);border:1px solid var(--line);border-radius:7px;padding:6px 11px;cursor:pointer;white-space:nowrap}
.btn:hover{border-color:#4a5163}.btn.primary{background:var(--acc);color:#1a1405;border-color:var(--acc);font-weight:600}
.btn.primary:disabled{opacity:.45;cursor:default}
.btn.saved{color:#8fd6b0;border-color:#2c5a45;background:#14231c}
.toast.ok{border-color:#2c5a45;background:#14231c;color:#bfe9d3}.toast.bad{border-color:#7a2f2f;background:#2a1414;color:#ffc9c9}
@keyframes flashok{0%{box-shadow:0 0 0 0 rgba(143,214,176,.8)}100%{box-shadow:0 0 0 12px rgba(143,214,176,0)}}.flashok{animation:flashok 1s ease-out 2}.btn.small{padding:2px 8px;font-size:12px}
nav{display:flex;gap:2px;margin-top:9px;align-items:center;flex-wrap:wrap}
nav .chips{margin-left:auto}
nav button{background:none;border:0;border-bottom:2px solid transparent;padding:6px 12px;cursor:pointer;color:var(--mute)}
nav button.on{color:var(--text);border-color:var(--acc)}
nav .count{background:var(--risk);color:#111;border-radius:9px;padding:0 6px;font-size:11px;margin-left:5px;font-weight:700}
main{padding:14px 18px 60px}
.banner{border:1px solid var(--risk);background:#2a1c12;border-radius:8px;padding:8px 12px;margin-bottom:10px}
.banner.info{border-color:#2f4c70;background:#121b27}
.layout{display:grid;grid-template-columns:240px 1fr;gap:16px}
aside{position:sticky;top:118px;align-self:start}
.cat{display:flex;justify-content:space-between;padding:6px 10px;border-radius:6px;cursor:pointer;color:var(--mute)}
.cat:hover{background:var(--panel)}.cat.on{background:var(--panel2);color:var(--text)}
.cat .n{font-size:11px;display:flex;gap:4px}
.dot{display:inline-block;min-width:16px;text-align:center;border-radius:8px;padding:0 4px;font-size:11px;color:#111;font-weight:700}
.tools{display:flex;gap:8px;align-items:center;margin-bottom:10px;flex-wrap:wrap}
.tools input[type=search]{background:var(--panel);border:1px solid var(--line);border-radius:7px;padding:6px 10px;width:260px}
label.tog{display:flex;gap:5px;align-items:center;color:var(--mute);font-size:13px;cursor:pointer}
.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:12px 14px;margin-bottom:10px}
.card.changed{border-color:#6d5a2a}.card.pending{border-color:var(--acc);box-shadow:0 0 0 1px var(--acc) inset}
.row{display:flex;gap:12px;align-items:flex-start}
.row .l{flex:1;min-width:0}
.title{font-weight:600}.key{font-family:Consolas,monospace;color:var(--mute);font-size:12px;margin-left:6px}
.desc{color:#b7bccb;font-size:13px;margin-top:3px}
select{background:var(--panel2);border:1px solid var(--line);border-radius:7px;padding:5px 8px;min-width:170px}
.tags{display:flex;gap:5px;flex-wrap:wrap;margin-top:6px}
.tag{font-size:11px;border-radius:4px;padding:1px 6px;background:#232835;color:var(--mute)}
.tag.exp{background:#3a2a10;color:#f0c46a}.tag.unt{background:#33202a;color:#f08ab4}.tag.restart{background:#1d2a3a;color:#8ec0ff}
.tag.rebuild{background:#232f2a;color:#8fd6b0}.tag.env{background:#3a1d1d;color:#ff9b9b}.tag.imp{background:#20242e}
.issues{margin-top:8px;display:flex;flex-direction:column;gap:5px}
.iss{border-left:3px solid var(--info);background:#12161d;padding:5px 9px;border-radius:0 6px 6px 0;font-size:13px}
.iss .src{font-size:11px;color:var(--mute);margin-left:6px;white-space:nowrap}
.iss.ok{border-color:var(--ok)}.iss.info{border-color:var(--info)}.iss.caution{border-color:var(--caution)}
.iss.risk{border-color:var(--risk)}.iss.bad{border-color:var(--bad)}.iss.none{border-color:var(--none);color:#aab0be}.iss.yours{border-color:var(--yours)}
.sev{font-size:10px;font-weight:700;letter-spacing:.5px;text-transform:uppercase;margin-right:6px}
.sev.ok{color:var(--ok)}.sev.info{color:var(--info)}.sev.caution{color:var(--caution)}.sev.risk{color:var(--risk)}.sev.bad{color:var(--bad)}.sev.none{color:var(--none)}.sev.yours{color:var(--yours)}
details.more summary{cursor:pointer;color:var(--mute);font-size:12px;margin-top:6px}
.note-in{display:flex;gap:6px;margin-top:6px}.note-in input{flex:1;background:var(--panel2);border:1px solid var(--line);border-radius:6px;padding:4px 8px}
.prev{font-size:12px;color:var(--mute);margin-top:3px}
.secthead{display:flex;align-items:baseline;gap:10px;margin:4px 0 10px}.secthead h2{margin:0;font-size:16px}
.calc{background:#12161d;border:1px solid var(--line);border-radius:8px;padding:8px 12px;margin-bottom:10px;font-size:13px}
.fit .track{position:relative;height:8px;border-radius:4px;background:#232a35;margin:7px 0 5px;overflow:hidden}
.fit .track i{position:absolute;top:0;bottom:0;left:0;border-radius:4px}
.fit .track b{position:absolute;top:-2px;bottom:-2px;width:2px;background:#e8ecf2}
.fit .parts{font-size:11.5px;color:var(--mute);line-height:1.5}
.fit .parts span{display:flex;justify-content:space-between}
.calc b{color:var(--acc)}
table{width:100%;border-collapse:collapse;font-size:13px}
th,td{text-align:left;padding:6px 8px;border-bottom:1px solid var(--line);vertical-align:top}
th{color:var(--mute);font-weight:500}
.mono{font-family:Consolas,monospace;font-size:12px}
.muted{color:var(--mute)}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.legend{display:flex;gap:12px;flex-wrap:wrap;font-size:12px;color:var(--mute);margin-bottom:10px}
.modal{position:fixed;inset:0;background:#000a;display:flex;align-items:center;justify-content:center;z-index:20}
#modal2 .modal{z-index:26;background:#000c}
#dlg .modal{z-index:40;background:#000b}
.dbox{max-width:480px!important;text-align:left;border-radius:16px!important;padding:22px 22px 18px!important}
.dbox .dh{display:flex;gap:12px;align-items:center;margin-bottom:8px}.dbox .dh h2{margin:0;font-size:18px}
.dbox .ic{width:40px;height:40px;border-radius:12px;display:flex;align-items:center;justify-content:center;font-size:22px;background:#232835;flex:none}
.dbox .ic.warn{background:#3a2f12}.dbox .ic.danger{background:#3d1c1c}.dbox .ic.ok{background:#173323}
.dbox .db{color:#c3c8d6;font-size:14px;line-height:1.5}.dbox .db ul{margin:8px 0 0 18px;padding:0}
.dbox .dl{background:#12161d;border:1px solid var(--line);border-radius:10px;padding:8px 10px;margin-top:10px;font-family:Consolas,monospace;font-size:12px;max-height:180px;overflow:auto}
.dbox input.din{width:100%;margin-top:10px;background:var(--panel2);border:1px solid var(--line);border-radius:8px;padding:8px 10px}
.dbox .df{display:flex;gap:8px;justify-content:flex-end;margin-top:18px}
.tgtTop{display:inline-flex;align-items:center;gap:2px}.tgtTop select{padding:5px 6px}
.savespop{position:absolute;right:0;top:calc(100% + 6px);z-index:60;width:460px;max-width:92vw;background:var(--panel);border:1px solid var(--line);border-radius:10px;box-shadow:0 10px 30px #0008;padding:8px}
.sprow{display:flex;gap:10px;align-items:center;padding:9px 8px;border-radius:8px}.sprow:hover{background:var(--panel2)}
.spnm{font-weight:600}.spsub{font-size:11.5px;color:#9aa3b2;word-break:break-all;margin-top:2px}
.btn.danger{background:#b8463c;border-color:#b8463c;color:#fff;font-weight:600}
#tour{position:fixed;inset:0;z-index:50}
#tour:empty,#dlg:empty,#modal2:empty{display:none}
#tour .catch{position:fixed;inset:0}
#tour .spot{position:fixed;border:2px solid var(--acc);border-radius:10px;box-shadow:0 0 0 9999px rgba(5,7,10,.74),0 0 18px 3px rgba(232,176,74,.55);
  pointer-events:none;transition:all .28s ease}
#tour .tip{position:fixed;width:340px;background:linear-gradient(180deg,#1f2430,#191d26);border:1px solid #4a5163;border-radius:14px;padding:14px 16px 12px;
  box-shadow:0 12px 40px #000a;transition:top .28s ease,left .28s ease}
#tour .tip:before{content:"";position:absolute;width:14px;height:14px;background:#1f2430;border-left:1px solid #4a5163;border-top:1px solid #4a5163;
  transform:rotate(45deg);left:var(--ax,30px);top:-8px}
#tour .tip.above:before{top:auto;bottom:-8px;transform:rotate(225deg);background:#191d26}
#tour .tip .st{font-size:11px;color:var(--acc);font-weight:700;letter-spacing:.5px;text-transform:uppercase}
#tour .tip h3{margin:4px 0 6px;font-size:16px}#tour .tip p{margin:0;color:#c3c8d6;font-size:13.5px;line-height:1.5}
#tour .tip .tf{display:flex;align-items:center;gap:8px;margin-top:12px}
#tour .dots{display:flex;gap:4px;flex:1;flex-wrap:wrap}#tour .dots i{width:6px;height:6px;border-radius:50%;background:#3a4150}#tour .dots i.on{background:var(--acc)}
.appr{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:4px 0 12px}
.appr .ac{border:1px solid var(--line);background:var(--panel2);border-radius:12px;padding:12px 14px;cursor:pointer;text-align:left;transition:border-color .15s,transform .15s}
.appr .ac:hover{border-color:#5a6275;transform:translateY(-1px)}
.appr .ac.on{border-color:var(--acc);box-shadow:0 0 0 1px var(--acc) inset;background:#221d10}
.appr .ac .t{font-weight:700;font-size:15px;display:flex;align-items:center;gap:8px}
.appr .ac .d{color:#b7bccb;font-size:12.5px;margin-top:4px}
.appr .ac .go{color:var(--acc);font-size:12px;margin-top:8px;font-weight:600}
.setup{max-width:640px!important}
.setup h2{margin:0 0 4px}.setup .lead{color:#b7bccb;font-size:13.5px;margin:0 0 14px}
.opt{display:flex;gap:14px;align-items:flex-start;border:1px solid var(--line);background:var(--panel2);border-radius:12px;padding:12px 14px;margin-bottom:10px;cursor:pointer}
.opt.on{border-color:#4a5163;background:#1f2430}
.opt .tx{flex:1}.opt .tt{font-weight:700;display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.opt .dd{color:#b7bccb;font-size:13px;margin-top:4px}.opt ul{margin:6px 0 0 18px;padding:0;color:#b7bccb;font-size:12.5px}
.risk-b{font-size:10.5px;font-weight:700;letter-spacing:.4px;text-transform:uppercase;border-radius:20px;padding:2px 8px}
.risk-b.low{background:#173323;color:#6fd69c}.risk-b.med{background:#3a2f12;color:#f0c46a}.risk-b.high{background:#3d1c1c;color:#ff9b9b}
.switch{position:relative;width:42px;height:24px;flex:none;margin-top:2px}
.switch input{opacity:0;width:0;height:0}
.switch span{position:absolute;inset:0;background:#3a4150;border-radius:24px;transition:.2s}
.switch span:before{content:"";position:absolute;width:18px;height:18px;left:3px;top:3px;background:#e6e8ee;border-radius:50%;transition:.2s}
.switch input:checked+span{background:var(--acc)}.switch input:checked+span:before{transform:translateX(18px);background:#1a1405}
.sub{margin:10px 0 0;padding:10px 12px;border-radius:10px;background:#12161d;border:1px dashed #4a5163;font-size:12.5px;display:flex;gap:10px;align-items:center}
.setupsum{display:flex;gap:8px;align-items:center;flex-wrap:wrap;background:#12161d;border:1px solid var(--line);border-radius:10px;padding:8px 12px;margin-bottom:12px;font-size:13px}
.dotnew{display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--risk);margin-left:6px;vertical-align:middle;box-shadow:0 0 6px var(--risk)}
.tip{border:1px solid var(--line);background:#141821;border-radius:12px;padding:10px 12px;margin-bottom:8px}
.tip .src{color:var(--mute);font-size:11.5px;margin-top:4px}
.ngroup h4{margin:12px 0 4px;font-size:13px;text-transform:uppercase;letter-spacing:.5px;color:var(--mute)}
.ngroup li{margin:3px 0;font-size:13.5px}.ngroup li.sub{margin-left:18px;color:#c6ccd8;font-size:13px}
.tabhelp{width:24px;height:24px;border-radius:50%;border:1px solid var(--line);background:var(--panel2);color:var(--mute);font-weight:700;padding:0;margin-left:6px;align-self:center;cursor:pointer}
.tabhelp:hover{color:var(--acc);border-color:var(--acc)}
.chipgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(205px,1fr));gap:8px;margin:6px 0 4px}
.sym{border:1px solid var(--line);background:var(--panel2);border-radius:10px;padding:8px 10px;cursor:pointer;user-select:none}
.sym:hover{border-color:#5a6275}.sym.on{border-color:var(--acc);background:#2a2412;box-shadow:0 0 0 1px var(--acc) inset}
.sym .sl{font-weight:600;font-size:13.5px}.sym .sd{color:var(--mute);font-size:11.5px;margin-top:2px}
.fu{border:1px solid var(--line);background:#141821;border-radius:12px;padding:10px 12px;margin-bottom:8px}
.fu .q{display:flex;gap:6px;align-items:center;flex-wrap:wrap;margin-top:8px}
.badge{background:var(--risk);color:#111;border-radius:9px;padding:0 6px;font-size:11px;margin-left:6px;font-weight:700}
.appver{font-size:11.5px;font-weight:600;color:var(--mute);background:#232835;border:1px solid var(--line);border-radius:10px;padding:1px 8px;letter-spacing:.3px}
.pill{border-radius:20px;padding:2px 10px;font-size:12px;background:#232835;color:var(--mute)}.pill.on{background:#3a2f12;color:var(--acc)}
.modal .box{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:18px;max-width:720px;width:92%;max-height:84vh;overflow:auto}
.diffline{font-family:Consolas,monospace;font-size:13px;padding:2px 0}
.diffline .o{color:#ff9b9b}.diffline .n{color:#8fd6b0}
.toast{position:fixed;bottom:18px;right:18px;background:var(--panel2);border:1px solid var(--line);padding:10px 14px;border-radius:8px;z-index:30}
.empty{color:var(--mute);padding:20px;text-align:center}
@media(max-width:900px){.layout{grid-template-columns:1fr}aside{position:static}.grid2{grid-template-columns:1fr}}
</style></head><body>
<header>
 <div class="top">
  <h1 style="display:flex;align-items:center;gap:8px"><img src="/icon.png" width="26" height="26" alt=""><span><b>Sammich</b> Tuner</span><span id="appver" class="appver" title="Sammich Tuner version"></span></h1>
  <div id="runnerbox" style="display:flex;gap:6px;align-items:center"></div>
  <div class="spacer"></div>
  <span id="livechip"></span>
  <span id="launchBox"></span>
  <span id="updBox"></span>
  <span style="position:relative"><button class="btn" id="savesBtn" onclick="savesMenu(event)" title="Find each runner's game saves">💾 Saves ▾</button><div id="savesPop" class="savespop" style="display:none"></div></span>
  <button class="btn" id="tutBtn" onclick="startTour()" title="Take the guided tour again">🎓 Tutorial</button>
 </div>
 <div class="toolrow">
  <div class="hgroup tune" id="grpTune"><span class="hlabel">⚙️ Tune settings</span><div class="hbtns">
   <button class="btn" id="autoBtn" onclick="autoPlan()" title="Scans your hardware and your last play sessions, then picks better settings. Run it after each session.">✨ Auto preset</button>
   <button class="btn" id="stableBtn" onclick="safeMenu()" title="Go back to settings from a session that ran well">↩️ Restore stable</button>
   <span style="position:relative"><button class="btn" id="qualBtn" onclick="qualMenu(event)" title="Low, Medium, High or Ultra: every graphics setting set as high as that level, held to what your hardware and your past sessions say it can run, and fitted to your target FPS">📊 Quality ▾</button><div id="qualPop" class="savespop" style="display:none;left:0;right:auto"></div></span>
   <label class="tgtTop" title="Desired target FPS: real frames per second, before frame generation. Quality levels and Auto aim for it."><span class="hlabel" style="margin:0 4px 0 2px">🎯 Target FPS</span><select id="tgtTop" onchange="tgtSet(this.value)"></select></label>
   <label class="tgtTop" id="umBox" title="The DLSS (or FSR, XeSS) mode you want. Quality levels, Auto and the target FPS work around it."><span class="hlabel" id="umLab" style="margin:0 4px 0 2px">DLSS</span><select id="umTop" onchange="modePick('upscaler_mode',this.value)"></select></label>
   <label class="tgtTop" id="fgBox" title="The frame generation multiplier you want. Quality levels, Auto and the target FPS work around it."><span class="hlabel" style="margin:0 4px 0 2px">Frame gen</span><select id="fgTop" onchange="modePick('frame_generation',this.value)"></select></label>
  </div></div>
  <div class="hgroup fix" id="grpFix"><span class="hlabel">🛠️ Fix problems</span><div class="hbtns">
   <button class="btn" id="bugBtn" onclick="bugOpen()" title="Pick what looked or felt wrong in the game. It suggests a setting change to try and checks after your next session whether it helped.">🩺 Troubleshooter<span id="bugBadge"></span></button>
  </div></div>
  <div class="spacer"></div>
  <div class="hgroup save" id="grpSave"><span class="hlabel">💾 Your changes</span><div class="hbtns">
   <button class="btn" id="reloadBtn" onclick="reload()" title="Read the settings files again (if you changed something in the game's F10 menu or the launcher)">🔄 Reload</button>
   <button class="btn" onclick="discard()" id="discardBtn" title="Undo changes you haven't saved yet">Discard</button>
   <button class="btn primary" id="saveBtn" onclick="review()">Save changes</button>
  </div></div>
 </div>
 <nav id="nav"></nav>
</header>
<main id="main"><div class="empty">Loading…</div></main>
<div id="modal"></div><div id="modal2"></div><div id="dlg"></div><div id="tour"></div>
<script>
const TOKEN="__TOKEN__";
let S=null, pending={}, view="tune", cat=null, q="", onlyChanged=false, onlyIssues=false, autoJust=null;
const $=s=>document.querySelector(s);
const esc=s=>String(s??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
async function api(path,body,ms=45000){
  const ac=new AbortController(), tm=setTimeout(()=>ac.abort(),ms);
  try{
    const r=await fetch(path+"?t="+TOKEN,{method:body?"POST":"GET",headers:{"X-Token":TOKEN,"Content-Type":"application/json"},body:body?JSON.stringify(body):undefined,signal:ac.signal});
    return await r.json();
  }catch(e){
    return {ok:false,error:e.name==="AbortError"?"The tuner didn't answer within "+ms/1000+" s. Check the black console window for an error.":"Lost contact with the tuner ("+e.message+"). Is the console window still open?"};
  }finally{clearTimeout(tm)}
}
function toast(m,kind,ms){const d=document.createElement("div");d.className="toast"+(kind?" "+kind:"");d.textContent=m;document.body.appendChild(d);setTimeout(()=>d.remove(),ms||3500)}

// ------------------------------------------------------------------ values & context
const cur=k=>k in pending?pending[k]:(S.values[k]??"default");
const saved=k=>S.values[k]??"default";
const isDef=v=>v===undefined||v==="default";
const SK=()=>Object.fromEntries(S.schema.map(x=>[x.key,x]));
function verCmp(a,b){const A=(a||"0").split(".").map(Number),B=(b||"0").split(".").map(Number);for(let i=0;i<3;i++){if((A[i]||0)!==(B[i]||0))return (A[i]||0)-(B[i]||0)}return 0}
function fixed(v){ // text + severity bump for "fixed in" changelog notes
  if(!S.vodka_version) return {t:` (fixed in ${v})`,old:false};
  return verCmp(S.vodka_version,v)>=0?{t:` Fixed in ${v}; you have ${S.vodka_version}, so watch for it coming back.`,old:false}
                                     :{t:` Fixed in ${v}, but you have ${S.vodka_version}. Update VODKA.`,old:true};
}
function outRes(){
  const env=S.env.LARP_RESOLUTION, r=(env||S.launcher.resolution||"").match(/(\d+)x(\d+)/);
  return r?[+r[1],+r[2]]:null;
}
const MODE_SCALE={"native":1,"ultra quality":.77,"quality":.667,"balanced":.58,"performance":.5,"ultra performance":.333};
const r16=x=>Math.max(16,Math.round(x/16)*16);
function renderRes(){
  const o=outRes(); if(!o) return null;
  const up=cur("upscaler"), m=cur("upscaler_mode");
  if(["dlss","fsr","xess"].includes(up)){
    const sc=MODE_SCALE[m]??null; if(sc==null) return {o,txt:`${up.toUpperCase()} at the title's default mode`};
    return {o,w:r16(o[0]*sc),h:r16(o[1]*sc),txt:`${up.toUpperCase()} ${m}`};
  }
  const sm=cur("scaling_mode"); let sc=2/3;
  if(!isDef(sm)){const [a,b]=sm.split("/").map(Number); sc=a/b}
  return {o,w:Math.round(o[0]*sc),h:Math.round(o[1]*sc),txt:isDef(sm)?"title's own TAAU at 2/3":"title's own upscaler at "+sm};
}
const VRAM=()=>S.gpu.vram_mb?S.gpu.vram_mb/1024:null;
const UPS=()=>["dlss","fsr","xess"].includes(cur("upscaler"));
const FGON=()=>["2x","3x","4x"].includes(cur("frame_generation"));
function envFor(k){
  const sk=SK()[k]; const out=[];
  if(S.redirect&&S.redirect[k]) return out;
  if(sk&&sk.env&&S.env[sk.env]!==undefined) out.push({var:sk.env,value:S.env[sk.env],from:"your Windows environment"});
  const last=[...S.runs].reverse().find(r=>r.settings);
  if(last&&last.settings.env[k]) out.push({var:last.settings.env[k].var,value:last.settings.env[k].value,from:"the launcher, last play session"});
  return out;
}

// ------------------------------------------------------------------ problem knowledge
// sources: DOC = VODKA's own text (settings.ini / README), CHG = VODKA changelog, LOG = your logs,
// EXP = general rendering behaviour, not verified on VODKA, NOTE = your notes
const SRC={DOC:"runner docs",CHG:"VODKA changelog",LOG:"your logs",EXP:"general GPU behaviour (not verified on this runner)",NOTE:"your note",HW:"your hardware"};
const IS_VODKA=()=>!S.runner||S.runner_kind==="vodka";
const IS_LMB=()=>S.runner_kind==="lmb";
const HAS_LAUNCHER=()=>IS_VODKA()||IS_LMB();
const LNAME=()=>IS_LMB()?"Larp More Better":"VODKA";
const LEXE=()=>IS_LMB()?"larp-launcher.exe":"vodka-launcher.exe";
const RN=()=>S.runner?S.runner.name.replace(/\s+v\d.*$/,""):"VODKA";
// LarpCity uses different names for some of the same settings
const RULE_ALIAS={texture_level_bias:"manual_mip_bias",texture_upgrades_a_frame:"max_tex_upgrades_per_frame",object_detail_distance:"lod_scale",
 texture_distance_all:"tex_lod_scale_global",texture_distance_buildings:"tex_lod_scale_buildings",texture_distance_objects:"tex_lod_scale_objects",
 texture_distance_hd_models:"tex_lod_scale_hd",texture_distance_lone_hd:"tex_lod_scale_orphan_hd",texture_distance_low_mat:"tex_lod_scale_mat_low",
 people_texture_limit:"ped_max_texture_quality",people_props_texture_limit:"ped_prop_max_texture_quality",vehicle_texture_limit:"vehicle_max_texture_quality",
 weapon_texture_limit:"weapon_max_texture_quality",decoration_texture_shift:"decoration_resolution_shift"};
const I=(sev,text,src)=>({sev,text,src});
const RT_LOW=v=>["low","off"].includes(v);
const R={
 display_mode:v=>[v==="windowed"&&I("caution","Windowed mode loses Direct Flip, so expect a bit more latency, and frame generation pacing can be worse than borderless.","EXP")],
 hdr:v=>[v==="on"&&I("info","Needs Windows HDR switched on for this display, otherwise it falls back to SDR. Applies at the next start.","DOC"),
         v==="on"&&!isDef(cur("gamma"))&&I("caution","You also changed Gamma. Gamma tuned for SDR usually looks wrong in HDR, so retune it after switching.","EXP")],
 frame_rate:v=>{const o=[];if(!isDef(v))o.push(I("info","This also sets the smallest step of the game clock, not only how often frames are drawn.","DOC"));
   {const fg=cur("frame_generation"),m=/^([2-6])x$/.test(fg)?+fg[0]:1,c=+v||30;
    if(m>1)o.push(I(c/m<STABLE_LINE()?"bad":"info",`With ${fg} frame generation, VODKA 0.8+ applies this cap to frames on screen: ${c} here means at most <b>${Math.floor(c/m)} real fps</b>. ${c<120?"Use 120 for up to "+Math.floor(120/m)+" real (needs a 120 Hz+ display).":""}`,"DOC"));
    else if(v==="120")o.push(I("caution","New in VODKA 0.8.0. Without frame generation this asks for 120 real fps: needs a high-refresh display and a lot of GPU and CPU headroom, and the game clock also steps at 120.","DOC"));}
   if(v==="20")o.push(I("risk","20 fps base is choppy with high input lag. Frame generation from a base this low shows heavy artifacts.","EXP"));
   if(v==="40")o.push(I("caution","40 doesn't divide 60 Hz evenly, so it judders unless your display runs at 120 Hz or has G-Sync/VRR.","EXP"));
   if(FGON()&&UPS()&&!isDef(v)){const m=+cur("frame_generation")[0];o.push(I("info",`With ${cur("frame_generation")} frame generation you'll see up to ${v*m} fps presented (${v} real).`,"DOC"))}
   const f=fixed("0.5.3");o.push(!isDef(v)&&I(f.old?"risk":"ok","A bug where changing the cap in F10 applied the previous value."+f.t,"CHG"));return o},
 sync_interval:v=>[!isDef(v)&&!isDef(cur("frame_rate"))&&I("none","Ignored: sync interval only sets the frame rate while the frame-rate cap is 0, and your cap is "+cur("frame_rate")+".","DOC"),
   !isDef(v)&&+v>1&&I("caution",`Every ${v} display refreshes: on a 60 Hz screen that's ${Math.round(60/v)} fps.`,"EXP")],
 gamma:v=>{if(isDef(v))return[];const g=(+v*0.0533+1.6).toFixed(2);return[I("info",`Gamma ${g} (the title's default 15 = 2.4).`,"DOC"),
   (+v<8||+v>22)&&I("caution","This is far from 15: expect crushed shadows or a washed-out picture.","EXP")]},
 raw_reflections:v=>[v==="on"&&S.gpu.vendor&&S.gpu.vendor!=="nvidia"&&I("bad","Raw reflections need an NVIDIA RTX card.","DOC"),
   v==="on"&&cur("ray_reconstruction")!=="on"&&I("bad","Raw reflections need Ray Reconstruction on (and DLSS). Without it VODKA keeps the game's own reflection filters.","DOC")],
 neural_rendering:v=>[IS_LMB()&&S.lmb_nr&&S.lmb_nr.nvidia&&S.lmb_nr.rejected&&S.lmb_nr.rejected.length&&I("bad","Larp More Better won't start with DLSS 5 on: the file in its folder isn't signed by NVIDIA. Remove it from the Launcher options tab.","DOC"),
   IS_LMB()&&S.lmb_nr&&S.lmb_nr.nvidia&&!(S.lmb_nr.rejected||[]).length&&!S.lmb_nr.supported&&v==="on"&&I("bad","Larp More Better only accepts NVIDIA-signed DLSS 5 files, which exist for RTX 50 only, so this does nothing on your card. Use VODKA for DLSS 5.","DOC"),
   IS_LMB()&&S.lmb_nr&&S.lmb_nr.supported&&!S.lmb_nr.installed&&I(v==="on"?"bad":"info",v==="on"?"Larp More Better can't find the DLSS 5 file, so this does nothing yet. Install it from the Launcher options tab (one click if you have VODKA).":"Needs a DLSS 5 file Larp More Better doesn't include. Install it from the Launcher options tab.","DOC"),
   v==="on"&&S.gpu.vendor&&S.gpu.vendor!=="nvidia"&&I("bad","Neural Rendering needs an NVIDIA RTX card.","DOC"),
   v==="on"&&(isDef(cur("upscaler"))||cur("upscaler")==="off")&&I("bad","Needs an upscaler (DLSS, FSR or XeSS) turned on, or it does nothing.","DOC"),
   v==="on"&&I("caution","Experimental. Costs fps and video memory. If VODKA's Get Runtimes download (System) isn't installed it won't start; on RTX 20/30/40 it also needs NVIDIA driver 610.88 or newer.","DOC"),
   v==="on"&&I("info","Auto never turns this on, and won't turn it off either. If something looks wrong, the Troubleshooter tries it first.","EXP")],
 neural_rendering_scale:v=>[!isDef(v)&&cur("neural_rendering")!=="on"&&I("none","Ignored: Neural Rendering is off.","DOC")],
 frame_warp:v=>[v==="on"&&S.gpu.vendor&&S.gpu.vendor!=="nvidia"&&I("bad","Frame Warp needs an NVIDIA RTX card.","DOC"),
   v==="on"&&(isDef(cur("upscaler"))||cur("upscaler")==="off")&&I("bad","Frame Warp needs an upscaler (DLSS, FSR or XeSS) turned on.","DOC"),
   v==="on"&&FGON()&&["fsr","xess"].includes(cur("frame_generator"))&&I("risk","Frame Warp works alone or with DLSS frame generation, but not with FSR or XeSS frame generation. Switch the frame generator to DLSS, or turn Frame Warp off.","DOC"),
   v==="on"&&I("caution","Experimental. Needs NVIDIA's nvngx_latewarp.dll: in the VODKA launcher, go to System → Get Runtimes and install \"NVIDIA Reflex 2 Frame Warp\" (VODKA 0.7.5+). Without it, nothing happens.","DOC")],
 frame_warp_reach:v=>[!isDef(v)&&cur("frame_warp")!=="on"&&I("none","Ignored: Frame Warp is off.","DOC"),
   ["2.5","3.0","4.0"].includes(v)&&I("caution","Above 1.9° edges smear more when you turn quickly.","DOC")],
 upscaler:v=>[ (isDef(v)||v==="off")&&I("info","The title's own TAAU renders at 2/3 of your output size. Upscaling-mode, sharpening, Ray Reconstruction and frame generation all need DLSS, FSR or XeSS.","DOC"),
   v==="fsr"&&S.gpu.vendor==="nvidia"&&I("caution","FSR runs on NVIDIA, but on RTX cards DLSS is usually sharper and more stable.","EXP"),
   v==="xess"&&S.gpu.vendor!=="intel"&&I("caution","On non-Intel cards XeSS uses its slower, lower-quality DP4a path.","EXP"),
   v==="xess"&&S.runtimes.xess===false&&I("bad","libxess.dll isn't in VODKA's xess folder. Install XeSS on the launcher's Runtimes page.","DOC"),
   v==="dlss"&&S.runtimes.dlss===false&&I("bad","nvngx_dlss.dll isn't in VODKA's dlss folder. Install DLSS on the Runtimes page.","DOC"),
   v==="fsr"&&S.runtimes.fsr===false&&I("bad","FSR runtime files are missing. Install them on the Runtimes page.","DOC"),
   I("info","Switching this rebuilds the renderer's resources (a short hitch).","DOC")],
 upscaler_mode:v=>{const o=[];if(!isDef(v)&&!UPS())o.push(I("none","Ignored: there's no DLSS/FSR/XeSS upscaler running.","DOC"));
   if(v==="native"){o.push(I("info","Native (DLAA / Native AA) needs the most VRAM and is officially Series X only.","DOC"));
     if(S.launcher.console==="series-s")o.push(I("caution","You're on the Series S profile: native there is experimental up to 2560×1440 and drops to Quality if the memory check fails (0.6.2).","CHG"));
     if(VRAM()&&VRAM()<=8)o.push(I("risk",`Your card has ${VRAM().toFixed(0)} GB. Native plus frame generation hit the 8 GB VRAM wall in earlier VODKA builds.`,"CHG"))}
   if(v==="ultra performance")o.push(I("caution","Renders at a third of each side, so it's very soft below 4K output.","EXP"));
   const rr=renderRes();if(rr&&rr.w&&UPS())o.push(I("info",`Renders ${rr.w}×${rr.h} and outputs ${rr.o[0]}×${rr.o[1]}.`,"DOC"));
   return o},
 upscaler_sharpening:v=>[!isDef(v)&&v!=="off"&&!UPS()&&I("none","Ignored: no sharpening runs with the title's own upscaler.","DOC"),
   !isDef(v)&&+v>=0.7&&I("caution","Strong sharpening shows halos and ringing around edges and makes frame-generation artifacts stand out.","EXP")],
 upscaler_sharpener:v=>[!isDef(v)&&!["dlss","fsr"].includes(cur("upscaler"))&&I("none","Ignored: these filters only run with DLSS or FSR.","DOC"),
   v==="cas"&&cur("upscaler")==="fsr"&&I("bad","CAS only works with DLSS. With FSR, pick RCAS or NIS.","DOC"),
   v==="nis"&&I("info","NIS is NVIDIA's sharpener (VODKA 0.8.0+). It works on any card, with DLSS or FSR. Older VODKA versions ignore it.","DOC"),
   v==="cas"&&I("info","CAS adds micro-contrast only. RCAS (default) also does anti-ringing and denoising, so CAS can look grainier, especially with Ray Reconstruction.","DOC"),
   !isDef(v)&&isDef(cur("upscaler_sharpening"))&&I("info","Sharpening strength is at default, so the filter you picked only works at the default strength.","DOC")],
 ray_reconstruction:v=>{const o=[];if(v!=="on")return o;
   if(cur("upscaler")!=="dlss")o.push(I("none","Ignored: Ray Reconstruction is part of DLSS, and DLSS isn't the upscaler.","DOC"));
   if(S.runtimes.dlssd===false)o.push(I("bad","nvngx_dlssd.dll is missing from the dlss folder, so RR can't start.","DOC"));
   o.push(I("caution","The game sets up its own denoise filters at startup. After toggling RR mid-game, restart for a fair comparison.","DOC"));
   let f=fixed("0.4.1");o.push(I(f.old?"risk":"info","Red artifacts on car windows and grainy shadows with RR."+f.t,"CHG"));
   f=fixed("0.5.5");o.push(I(f.old?"risk":"info","Bright screen-door moiré with RR."+f.t,"CHG"));
   o.push(I("info","RR can smear fine detail and look slightly 'painted' in motion. That's normal for RR, not a VODKA bug.","EXP"));
   if(VRAM()&&VRAM()<=8)o.push(I("caution","RR keeps extra VRAM. LARP_DLSS_KEEP_SR=0 frees the Super Resolution model while RR is active.","DOC"));
   return o},
 frame_generation:v=>{const o=[];if(!["2x","3x","4x"].includes(v))return o;const g=cur("frame_generator"),s=S.gpu.rtx_series;
   if(!UPS())o.push(I("none","Does nothing: frame generation needs DLSS, FSR or XeSS upscaling.","DOC"));
   if(v!=="2x"&&g==="fsr")o.push(I("none","FSR frame generation is 2x only, so the launcher clamps this to 2x.","DOC"));
   if(v!=="2x"&&g==="xess"&&S.gpu.vendor!=="intel")o.push(I("none","XeSS frame generation is 2x on NVIDIA/AMD (3x/4x needs Intel Arc), so this gets clamped to 2x.","CHG"));
   if((isDef(g)||g==="dlss")){
     const unl=IS_LMB()&&s===40?cur("mfg_unlocker")!=="off"&&cur("latency_mode")!=="frame_warp":S.launcher.useMfgUnlocker||S.env.LARP_MFG_UNLOCKER;
     if(s&&s<40&&!unl)o.push(I("bad",`RTX ${s} cards need MFG-Unlocker for DLSS frame generation, and it's off in the launcher.`,"DOC"));
     if(s===40&&v!=="2x"&&!unl)o.push(I("bad",IS_LMB()?"RTX 40 needs MFG Unlocker on Auto and Frame Warp off for 3x and up.":"RTX 40 needs MFG-Unlocker for 3x/4x, and it's off in the launcher.","DOC"));
     if(!IS_LMB()&&s&&s<50&&v!=="2x"){const f=fixed("0.5.3");o.push(I(f.old?"risk":"info","MFG-Unlocker 3x/4x detection on RTX 20/30/40."+f.t,"CHG"))}
   }
   o.push(I("caution",`Generated frames add latency and can smear HUD text, thin lines and fast motion. ${v==="2x"?"":"3x/4x makes this more visible. "}Keep Reflex on.`,"EXP"));
   o.push(I("info","Turn on Hardware-accelerated GPU scheduling in Windows (the launcher's PC Setup checks it).","DOC"));
   if(VRAM()&&VRAM()<=8){const f=fixed("0.5.4");o.push(I(f.old?"risk":"info","DLSS FG turned itself off past about 7 GB on 8 GB cards."+f.t,"CHG"))}
   {const f=fixed("0.5.2");o.push(I(f.old?"risk":"ok","DLSS FG pacing, camera jumps and random cut-outs."+f.t,"CHG"))}
   const last=[...S.runs].reverse().find(r=>r.kind==="Play"&&r.settings);
   if(last&&Object.keys(last.fg_paused).length)o.push(I("yours","Last session FG paused "+Object.entries(last.fg_paused).map(([k,n])=>`${n}× (${k})`).join(", ")+". VODKA logs this when FG has no input for a frame, such as during loading or a menu.","LOG"));
   return o},
 frame_generator:v=>{const o=[];if(isDef(v))return o;
   if(!FGON())o.push(I("none","No effect while Frame generation is off.","DOC"));
   if(v==="xess"){o.push(I("info","XeSS FG applies only after a restart.","DOC"));
     if(S.runtimes.xess_fg===false)o.push(I("bad","libxess_fg.dll + libxell.dll aren't in VODKA's xess folder.","DOC"));
     let f=fixed("0.5.5");o.push(I(f.old?"risk":"info","frame_generator = xess in settings.ini silently used DLSS FG."+f.t,"CHG"));
     f=fixed("0.5.3");o.push(I(f.old?"risk":"info","XeSS FG fighting with NVIDIA Reflex."+f.t,"CHG"))}
   if(v==="fsr")o.push(I("info","FSR frame generation is 2x on any card.","DOC"));
   if(v==="dlss"&&S.runtimes.streamline===false)o.push(I("bad","Streamline files are missing from VODKA's streamline folder.","DOC"));
   return o},
 reflex:v=>[v==="boost"&&I("info","Boost keeps the card at its highest clock all the time: more power draw, heat and fan noise for a small latency gain.","DOC"),
   v==="off"&&FGON()&&I("caution","Reflex off with frame generation adds noticeable input lag.","EXP"),
   v==="off"&&S.gpu.vendor==="nvidia"&&I("info","Reflex costs nothing on NVIDIA. Leaving it on is the usual choice.","EXP")],
 scaling_mode:v=>[!isDef(v)&&UPS()&&I("none","Ignored while DLSS/FSR/XeSS upscales: the upscaler's render size is used instead.","DOC"),
   !isDef(v)&&!UPS()&&I("info","Changes the title's own render size, which rebuilds renderer resources.","DOC")],
 taa:v=>[v==="0"&&I("caution","With TAA off, expect shimmering and jaggies. Hair, foliage and ray-traced noise rely on temporal accumulation, so they can look broken.","EXP"),
   v==="0"&&UPS()&&I("info","DLSS/FSR do their own anti-aliasing. How the title's TAA flag interacts with them isn't documented, so compare by eye.","EXP"),
   v==="2"&&I("caution","VODKA only documents 0 (off) and 1 (the title's default). Value 2's effect is unknown.","DOC")],
 motion_blur_limit:v=>[!isDef(v)&&cur("motion_blur")==="off"&&I("none","No effect: motion blur is off.","DOC"),!isDef(v)&&+v>=24&&I("caution","Long blur smears fast motion, and with frame generation the smear gets doubled into the generated frames.","EXP")],
 motion_blur_scale:v=>[!isDef(v)&&cur("motion_blur")==="off"&&I("none","No effect: motion blur is off.","DOC"),!isDef(v)&&+v>1&&I("caution","Stronger than the game's default: heavy smearing when turning the camera.","EXP")],
 depth_of_field:v=>[v==="off"&&I("info","Experimental. Applies at the next start because the game's shaders get re-translated without DoF. Cutscenes lose their focus effect.","DOC")],
 vignette:v=>[v==="off"&&I("info","Experimental. About 13 composite shaders are re-translated on the next launch, and the final pass runs slightly slower.","DOC")],
 aim_vignette:v=>[!isDef(v)&&S.game_build&&S.game_build!=="1.0.2.1"&&I("none","Only works on game build 1.0.2.1; you have "+S.game_build+".","DOC"),
   v==="off"&&I("info","Experimental. Also stops the exposure shift while aiming or driving fast. Applies at the next start, because the game code is patched before it runs.","DOC")],
 dark_edges:v=>[v==="off"&&I("risk","Experimental and only partly working: if square blocks show up on screen, turn it back on. Applies at the next start.","DOC")],
 heat_haze:v=>[v==="off"&&I("info","Experimental. Removes the shimmer but keeps sky and atmosphere. Applies at the next start.","DOC")],
 first_person:v=>[!isDef(v)&&S.game_build&&S.game_build!=="1.0.2.1"&&I("none","Game build 1.0.2.1 only.","DOC"),
   v==="on"&&I("caution","The game's animations and cutscene cameras are built for third person, so expect clipping and odd framing. F7 toggles it live.","EXP")],
 draw_scale:v=>{if(isDef(v))return[];const n=parseInt(v);return[
   n<100&&I("info","Below 100% VODKA also culls more small objects to cut CPU draw calls. Expect more pop-in.","DOC"),
   n>100&&I("caution","Above 100% adds CPU draw calls. The city is CPU-bound in VODKA, so expect lower fps and more hitches downtown.","EXP"),
   n<=40&&I("caution","This low, objects and grass visibly pop in a short distance away.","EXP")]},
 crowd_density:v=>dens(v,"pedestrians"),traffic_density:v=>dens(v,"vehicles"),
 texture_detail:v=>{const o=[];if(v&&v.includes("down")){o.push(I("info","Each level down cuts the nearest textures' VRAM by about 3/4, so textures get blurrier at every distance.","DOC"));
   if(VRAM()&&VRAM()>=12)o.push(I("caution",`Your card has ${VRAM().toFixed(0)} GB. You likely don't need this; check the F9 VRAM row first.`,"HW"))}
   if(isDef(v)&&VRAM()&&VRAM()<=6)o.push(I("caution","PC Setup recommends '2 levels down' on 6 GB cards.","CHG"));return o},
 manual_mip_bias:v=>[!isDef(v)&&+v<0&&I("caution","Negative bias sharpens textures but adds shimmer/moiré and uses more texture bandwidth.","EXP"),
   !isDef(v)&&+v>0&&I("info","Positive bias = blurrier textures, a small VRAM bandwidth saving.","EXP"),
   !isDef(v)&&S.launcher.mipBias!=null&&I("caution",`The launcher also sets a mip bias (${S.launcher.mipBias}). Two biases stack or fight, so use one.`,"DOC")],
 max_tex_upgrades_per_frame:v=>{if(isDef(v))return[];const n=+v;const f=fixed("0.6.2");return[
   n>=20&&I("caution","More texture upgrades per frame means frame-time spikes while streaming, e.g. driving fast or zooming.","EXP"),
   n<=2&&I("info","Textures stay blurry longer after a camera cut, but streaming is smoother.","EXP"),
   I(f.old?"risk":"info","A recurring hitch when zooming to aim, caused by texture updates."+f.t,"CHG")]},
 vehicle_hd_count:v=>[!isDef(v)&&+v>=6&&I("caution","More cars kept in high detail costs VRAM.","EXP")],
 vrs_enabled:v=>[v==="on"&&I("caution","Variable-rate shading can look blocky in dark, smooth or low-contrast areas.","EXP")],
 volumetrics_raymarch_resolution_unclamped:v=>[v==="on"&&I("caution","Full-resolution volumetric ray marching is expensive, especially at native render resolution.","EXP")],
 async_compute_enabled:v=>{if(isDef(v))return[];const f=fixed("0.5.3");return[I("risk","Async compute illegal-state barriers caused GPU 'device removed' crashes (0x887A0005)."+f.t+" This is the game's own flag, separate from the launcher's async compute queue ("+(S.launcher.asyncCompute?"on":"off")+").","CHG")]},
 transfer_queues_enabled:v=>{if(isDef(v))return[];const f=fixed("0.6.0");return[I("risk","Copy-queue and texture mapping races."+f.t+" Turning the game's transfer queues on/off touches exactly that path.","CHG")]},
 bvh_quality:v=>{if(isDef(v))return[];const f=fixed("0.6.0"),g=fixed("0.5.3");return[I("risk","Invalid ray-tracing geometry"+f.t+" Oversized RT acceleration structures needed special handling ("+g.t.trim()+"). Lower BVH quality changes that geometry.","CHG")]},
 reflection_quality:v=>[!isDef(v)&&I("info","Known issue #5: Jason's body is missing from ray-traced glass reflections. That's not caused by this setting.","CHG")],
 mirror_quality:v=>{if(isDef(v))return[];const f=fixed("0.5.3");return[I("info","Mirror makeup turned faces dark and glossy."+f.t,"CHG")]},
 particle_quality:v=>{if(isDef(v))return[];const f=fixed("0.5.5");return[I("info","Red/orange smoke and explosions at night and indoors."+f.t,"CHG")]},
 tree_quality:v=>treeN(v),tree_tessellation_enabled:v=>treeN(v),grass_lod:v=>treeN(v),
 damage_models_enabled:v=>{if(isDef(v))return[];const f=fixed("0.5.2");return[I("info","Cars vanishing when shot or crashed."+f.t+" This setting changes the same damage models.","CHG")]},
 shadow_soft_shadows:v=>shadowN(v),directional_shadow_quality:v=>shadowN(v),local_shadow_quality:v=>shadowN(v),
};
function dens(v,what){if(isDef(v))return[];const n=parseInt(v);return[
  S.game_build&&S.game_build!=="1.0.2.1"&&I("none","Game build 1.0.2.1 only.","DOC"),
  n>100&&I("caution",`More ambient ${what} means more CPU AI and draw work, so expect lower fps and more hitches in the city.`,"EXP"),
  n===0&&I("info",`Removes ambient ${what} only (VODKA describes it as ambient/scenario spawns).`,"DOC")]}
function treeN(v){if(isDef(v))return[];const a=fixed("0.5.0"),b=fixed("0.4.9");return[I("info","Tree models swapping and flickering on NVIDIA."+a.t,"CHG"),I("info","Foliage vertices exploding."+b.t,"CHG")]}
function shadowN(v){if(isDef(v))return[];const f=fixed("0.4.1");return[I("info","Blocky or missing shadows in the first 30 s and on warm start."+f.t,"CHG")]}
const RT_KEYS=["rt_directional_shadows","rt_local_shadows","rt_lod_light_shadows","rt_dynamic_shadows"];
const WATER_KEYS=["water_quality","water_lighting_quality","water_reflection_res_x","water_reflection_res_y","water_reflection_ssr","water_simulation_quality","water_surface_wave_sim_quality","water_tessellation_quality"];
const VOL_KEYS=["volumetrics_quality","volumetrics_lighting_quality","volumetrics_raymarch_resolution_unclamped"];
const LOD_KEYS=["lod_scale","tex_lod_scale_global","tex_lod_scale_buildings","tex_lod_scale_objects","tex_lod_scale_hd","tex_lod_scale_orphan_hd","tex_lod_scale_mat_low"];

function issues(key){
  const sk=SK()[key]; const v=cur(key); let out=[]; const rk=RULE_ALIAS[key]||key;
  if(R[rk]) out=out.concat(R[rk](v));
  if(RT_KEYS.includes(key)&&RT_LOW(v)) out.push(I("risk","VODKA removed its own 'ray tracing off' switch because the game relies on hardware RT: RT off broke indoor lighting and blew out the bloom. Lowering RT shadows may hit the same lighting path.","CHG"));
  if(RT_KEYS.includes(key)&&!isDef(v)){const f=fixed("0.5.0");out.push(I("info","Ray-traced sunlight leaking indoors."+f.t,"CHG"))}
  if(WATER_KEYS.includes(key)&&!isDef(v)) out.push(I("info","Water already had VODKA-side bugs: expanding foam (0.4.0), colour haloing around water (0.5.3), shoreline colour fringes (0.6.0). All fixed, but if they come back, try this setting at default.","CHG"));
  if(VOL_KEYS.includes(key)&&!isDef(v)){const f=fixed("0.6.1");out.push(I("info","Bright blocks in nightclub fog."+f.t+" The volumetric lighting shader was also updated in 0.6.0.","CHG"))}
  if(LOD_KEYS.includes(rk)&&!isDef(v)&&parseFloat(v)>=2){out.push(I("caution","Pushing detail distance this far costs VRAM and more texture streaming.","EXP"));
    if(VRAM()&&VRAM()<=8){const f=fixed("0.5.3");out.push(I("risk","8 GB cards collapsed in fps after 15–20 minutes from streaming pressure."+f.t,"CHG"))}}
  if(sk&&sk.section==="untested"&&!isDef(v)){
    if(/no reader of it was found/.test(sk.desc)) out.push(I("none","VODKA found no code in the game that reads this. It almost certainly does nothing.","DOC"));
    else out.push(I("caution","Untested: the game reads this, but nobody has checked what it does on PC. It may do nothing, look wrong, or crash. Change one at a time.","DOC"));
  }
  if(sk&&/next start/.test(sk.effect)&&cur(key)!==saved(key)) out.push(I("info","Takes effect the next time the game starts.","DOC"));
  for(const e of envFor(key)) out.unshift(I("bad",`Overridden: ${e.var}=${e.value} (set by ${e.from}) beats settings.ini, so the value here is ignored.`,"DOC"));
  // your own notes for this value
  for(const n of (S.notes[key]||[])) if(n.value===v||n.value==="*") out.push(I("yours",n.text+(n.value==="*"?"":` (when set to ${n.value})`),"NOTE"));
  // your sessions with this key at different values
  const seen=sessionsByValue(key); if(seen) out.push(I("yours",seen,"LOG"));
  if(S.redirect&&S.redirect[key]) out.unshift(I("info",`${RN()}'s launcher sets this from ${S.redirect[key]} (it beats settings.ini), so Sammich Tuner saves it there for you.`,"DOC"));
  out=out.filter(Boolean);
  if(!IS_VODKA()) out=out.filter(i=>i.src!=="CHG").map(i=>({...i,text:i.text.replace(/VODKA/g,RN())}));
  return out;
}
function sessionsByValue(key){
  const plays=S.runs.filter(r=>r.kind==="Play"&&r.settings&&r.hitches_per_min!=null);
  const by={};for(const r of plays){const v=r.settings.values[key]??"default";(by[v]=by[v]||[]).push(r)}
  if(Object.keys(by).length<2) return null;
  return "Your sessions: "+Object.entries(by).map(([v,rs])=>`${v}: ${rs.length} run${rs.length>1?"s":""}, ${(rs.reduce((a,r)=>a+r.hitches_per_min,0)/rs.length).toFixed(1)} hitches/min, ${rs.filter(r=>r.exit&&r.exit!=="0").length} bad exits`).join(" · ");
}
const SEV_ORDER={bad:0,risk:1,caution:2,none:3,yours:4,info:5,ok:6};
const worst=list=>list.reduce((w,i)=>SEV_ORDER[i.sev]<SEV_ORDER[w]?i.sev:w,"ok");
const IMPACT={"Upscaling & frame generation":"GPU","Lighting & shadows":"GPU","Ray tracing & reflections":"GPU","Water, fog & particles":"GPU",
 "Textures & streaming":"VRAM","Detail & distance":"GPU + CPU","World & CPU load":"CPU","Screen effects":"looks","Display":"display","Controller":"feel","Engine internals":"stability"};

// ------------------------------------------------------------------ rendering
function runnerBox(){
  const rs=S.runners||[], cur_=S.runner?S.runner.id:"";
  $("#runnerbox").innerHTML=`<select id="runnerSel" onchange="pickRunner(this.value)" title="Which runner to tune" style="min-width:200px;font-weight:600">
     ${rs.map(r=>`<option value="${esc(r.id)}" ${r.id===cur_?"selected":""}>${esc(r.name)}${r.kind==="vodka"&&r.version?" "+esc(r.version):""}${r.kind!=="vodka"?" (experimental)":""}</option>`).join("")||`<option>No runner found</option>`}
     <option value="__add">Add a runner folder…</option></select>
   <button class="btn small" id="scanBtn" onclick="rescan()" title="Look for runners again">Scan</button>
   ${S.updates&&S.updates.version?`<button class="btn small" id="notesBtn" onclick="notesOpen()" title="What the latest runner update changed, in plain words">📰 What's new${S.updates.unread?'<span class="dotnew"></span>':""}</button>`:""}`;
  notesAuto();
}
async function pickRunner(id){ nvPending={};
  if(id==="__add"){const p=await dialog({icon:"📁",title:"Add a runner folder",body:"Paste the runner's folder: the one with <b>options.ini</b> and the <b>bin</b> folder (for LarpCity, its <b>Larp</b> folder).",input:{placeholder:"e.g. D:\\Games\\LarpCity\\Larp"},ok:"Add runner"});
    runnerBox(); if(!p)return; const r=await api("/api/runner/add",{path:p}); if(!r.ok){toast(r.error);return}
    pending={}; toast("Added "+r.runner.name); await reload(true); return;}
  if(Object.keys(pending).length&&!await dialog({icon:"⚠️",tone:"warn",title:"Switch runner?",body:`You have <b>${Object.keys(pending).length} unsaved change${Object.keys(pending).length>1?"s":""}</b> on this runner. Switching drops them.`,ok:"Switch anyway",cancel:"Stay here"})){runnerBox();return}
  const r=await api("/api/runner",{id}); pending={}; cat=null; L=null;
  toast(r.ok?`Now tuning ${r.runner.name}: scanned its settings, logs and crash files`:"Couldn't switch"); await reload(true);
}
async function rescan(){const r=await api("/api/runner/scan",{}); toast(`Found ${r.runners.length} runner${r.runners.length===1?"":"s"}`); await reload(true)}
function chips(){
  launchBox(); updBox();
  if($("#appver")&&S.app_version){$("#appver").textContent="v"+S.app_version; document.title="Sammich Tuner v"+S.app_version;}
  runnerBox(); bugBadge();
  if(!$("#chips")) return;
  const g=S.gpu, c=[];
  c.push(`<span class="chip">GPU <b>${esc(g.name||"unknown")}</b>${g.vram_mb?` · <b>${Math.round(g.vram_mb/1024)} GB</b>${g.vram_guess?"?":""}`:""}</span>`);
  const H=S.hw||{};
  if(H.cpu) c.push(`<span class="chip" title="${esc(H.cpu)}">CPU <b>${esc(H.cpu.replace(/\(R\)|\(TM\)|CPU|Processor|\d+-Core|@.*$/gi,"").replace(/\s+/g," ").trim())}</b>${H.cores?` · <b>${H.cores}c/${H.threads||"?"}t</b>`:""}</span>`);
  if(H.ram_gb) c.push(`<span class="chip">RAM <b>${Math.round(H.ram_gb)} GB</b></span>`);
  const o=outRes();if(o)c.push(`<span class="chip">Output <b>${o[0]}×${o[1]}</b></span>`);
  const rr=renderRes();if(rr&&rr.w)c.push(`<span class="chip">Render <b>${rr.w}×${rr.h}</b></span>`);
  if(S.processes.game)c.push(`<span class="chip warn">game running</span>`);
  if(HAS_LAUNCHER()&&S.processes[LEXE()])c.push(`<span class="chip warn">launcher open</span>`);
  $("#chips").innerHTML=c.join("");
  if(view==="tune"||true){}
  const n=Object.keys(pending).length, sb=$("#saveBtn");
  sb.disabled=false; sb.classList.toggle("primary",!!n); sb.classList.toggle("saved",!n);
  sb.textContent=n?`Save ${n} change${n>1?"s":""}`:"✓ All saved";
  sb.title=n?"Review and write your changes to settings.ini":"Nothing waiting: everything on screen is already in settings.ini";
  $("#discardBtn").style.display=n?"":"none";
}
function navbar(){
  const all=S.schema.map(x=>issues(x.key)).flat();
  const nProb=all.filter(i=>["bad","risk"].includes(i.sev)).length;
  const tabs=[["tune","Tune"],["live","Live session"+(L&&L.running?' <span style="color:var(--ok)">●</span>':"")],["problems","Problems"+(nProb?`<span class="count">${nProb}</span>`:"")],["logs","Sessions & crashes"+(S.crashes.filter(c=>!resolved(c)).length?`<span class="count">${S.crashes.filter(c=>!resolved(c)).length}</span>`:"")],["launcher","Launcher options"],...(["amd","intel"].includes(S.gpu&&S.gpu.vendor)?[["driver",VNAME()+(DRV().snapshot?' <span style="color:var(--acc)">●</span>':"")+' <span title="experimental" style="font-size:11px">🧪</span>']]:[["nvidia","NVIDIA"+(nvCount()?`<span class="count" style="background:var(--acc)">${nvCount()}</span>`:"")]]),["stable","Stable settings"+(S.stable&&S.stable.length?` <span class="muted">(${S.stable.length})</span>`:"")],["backups","Backups & profiles"]];
  $("#nav").innerHTML=tabs.map(([k,t])=>`<button id="tab_${k}" class="${view===k?"on":""}" onclick="go('${k}')">${t}</button>`).join("")+
    `<button id="tabHelp" class="tabhelp" onclick="tabTour(true)" title="Explain this tab">?</button><div class="chips" id="chips"></div>`;
  chips();
}
function go(v){view=v;render();window.scrollTo(0,0);maybeTabTour();if(v==="driver")drvRefresh(true)}
function compatBanner(){
  const c=S.compat; if(!c||!c.version)return"";
  const lab=k=>(c.labels&&c.labels[k])||((S.schema||[]).find(s=>s.key===k)||{}).label||k;
  const logsBad=c.logs&&!c.logs.ok;
  if(c.seen&&!logsBad)return"";
  const close=`<button class="btn small" style="margin-left:auto" onclick="api('/api/compat/seen',{});S.compat.seen=1;render()">Got it</button>`;
  if(logsBad) return`<div class="banner" style="border-color:var(--bad);display:flex;gap:10px;align-items:center"><div><b>⚠️ VODKA ${esc(c.version)}: your first session couldn't be fully read.</b> The tuner found no ${c.logs.missing.map(esc).join(" or ")} data in the log, so session results and Auto may be off until Sammich Tuner is updated. Use <b>📤 Share report</b> so it can be fixed.</div>${close}</div>`;
  if(c.status==="unchecked") return"";
  if(c.status==="ok") return`<div class="banner" style="border-color:var(--ok);display:flex;gap:10px;align-items:center"><div>✅ <b>Checked VODKA ${esc(c.version)}:</b> Sammich Tuner knows all ${c.total} of its settings.${c.logs&&c.logs.ok?" Your first session on it read fine too.":" It'll also check your first session on it."}</div>${close}</div>`;
  if(c.status==="program") return`<div class="banner" style="border-color:var(--ok);display:flex;gap:10px;align-items:center"><div>✅ <b>Checked VODKA ${esc(c.version)}:</b> all ${c.total} settings Sammich Tuner knows are still in it. VODKA's source couldn't be reached, so this went by the program on your PC, and brand new settings may not be listed yet.</div>${close}</div>`;
  const bits=[];
  if((c.added||[]).length)bits.push(`<b>${c.added.length} new setting${c.added.length>1?"s":""}</b>: ${c.added.map(a=>esc(a.label)).join(", ")}. They're on the Tune tab under <b>New in your version</b>. Auto won't change them until the tuner is updated to understand them.`);
  if(Object.keys(c.changed||{}).length)bits.push(`New choices for ${Object.keys(c.changed).map(k=>"<b>"+esc(lab(k))+"</b>").join(", ")}, now offered on the Tune tab.`);
  if((c.gone||[]).length)bits.push(`${c.gone.length} setting${c.gone.length>1?"s":""} no longer exist${c.gone.length>1?"":"s"} in VODKA and ${c.gone.length>1?"are":"is"} hidden: ${c.gone.map(k=>esc(lab(k))).join(", ")}.`);
  return`<div class="banner" style="border-color:var(--acc);display:flex;gap:10px;align-items:flex-start"><div>🆕 <b>Checked VODKA ${esc(c.version)}</b> against Sammich Tuner:<ul style="margin:4px 0 0;padding-left:18px">${bits.map(x=>"<li>"+x+"</li>").join("")}</ul>${c.logs?"":`<div class="muted" style="font-size:12px;margin-top:4px">It'll also check that your first session on ${esc(c.version)} can be read.</div>`}</div>${close}</div>`;
}
function banners(){
  const b=[];
  {const cb=compatBanner(); if(cb)b.push(cb);}
  if((S.fixes_undone||[]).length){const lab=k=>((S.schema||[]).find(s=>s.key===k)||{}).label||k;
    b.push(`<div class="banner" style="border-color:var(--bad)"><b>⚠️ A fix you confirmed has been undone.</b> `+S.fixes_undone.map(x=>`<b>${esc(lab(x.key))}</b> is <b>${esc(x.now)}</b> again, but setting it to <b>${esc(x.fixed)}</b> fixed ${esc(String(x.label).toLowerCase())}. <a href="#" style="color:var(--acc)" onclick="setv('${x.key}','${esc(x.fixed)}');return false">Set it back to ${esc(x.fixed)}</a> (then Save).`).join(" ")+(S.fixes_undone.some(x=>(S.leave_alone||[]).includes(x.key))?` <span class="muted">It's on your "keep as is" list, so Auto won't change it for you.</span>`:"")+`</div>`);}
  if(needsUnlock(saved("frame_generation"))) b.push(`<div class="banner" style="border-color:var(--bad)"><b>⚠️ ${esc(saved("frame_generation"))} frame generation isn't running.</b> ${fgBlock(esc(saved("frame_generation")))} <button class="btn small primary" onclick="unlockFg()">Fix it</button></div>`);
  if(IS_LMB()&&S.lmb_nr&&(S.lmb_nr.rejected||[]).length) b.push(`<div class="banner" style="border-color:var(--bad)"><b>⚠️ Larp More Better won't start with DLSS 5 on.</b> A DLSS 5 file in its folder isn't signed by NVIDIA, and LMB refuses unsigned files (the 2.31.0 tuner put it there on RTX 20/30/40 cards, sorry). <button class="btn small primary" onclick="nrRemove()">Remove it</button></div>`);
  if(IS_LMB()) b.push(`<div class="banner" style="border-color:#7a5a1a;background:#2a2312"><b>🧪 Larp More Better support is new.</b> The tuner reads and writes its <span class="mono">lmb.toml</span>, the same file its launcher and F10 menu use. LMB's logs show frame rate, frame pacing and crashes but not video memory or stutter details, so Auto and session results go by frame rate and crashes, and the video memory card stays VODKA-only.</div>`);
  else if(!IS_VODKA()) b.push(`<div class="banner" style="border-color:#7a5a1a;background:#2a2312"><b>⚠️ Experimental runner.</b> Sammich Tuner is built around VODKA, where it works best. With ${esc(RN())} it can read and change settings, but it has only had quick trials to confirm that, not regular testing, so issues are unknown. Advice, Auto preset decisions and problem fixes may be off or have no effect. Use at your own discretion; your settings file is still backed up before every change.</div>`);
  const AU=S.app_update;
  if(AU&&AU.available) b.push(`<div class="banner info" style="display:flex;align-items:center;gap:10px"><span style="flex:1"><img src="/icon.png" width="16" style="vertical-align:-3px"> Sammich Tuner <b>v${esc(AU.latest)}</b> is out${AU.notes.length?`: ${esc(AU.notes.slice(0,3).join(", "))}${AU.notes.length>3?"…":""}`:""}.</span><button class="btn small primary" onclick="installUpdate()">Update</button></div>`);
  const U=S.updates;
  if(U&&U.update&&U.unread) b.push(`<div class="banner info" style="display:flex;align-items:center;gap:10px"><span style="flex:1">🆕 VODKA updated <b>${esc(U.update.frm)} → ${esc(U.update.to)}</b>.${U.tips&&U.tips.filter(t=>t.action).length?` ${U.tips.filter(t=>t.action).length} setting${U.tips.filter(t=>t.action).length>1?"s":""} worth a look.`:""}</span><button class="btn small primary" onclick="notesOpen()">What changed</button></div>`);
  const bw=(S.bugs||[]).filter(x=>x.status==="testing"&&x.played_since);
  if(bw.length) b.push(`<div class="banner info" style="display:flex;align-items:center;gap:10px"><span style="flex:1">🐞 You played since trying ${bw.length} fix${bw.length>1?"es":""}. Did ${bw.length>1?"they":"it"} help?</span><button class="btn small primary" onclick="bugOpen()">Answer</button></div>`);
  if(HAS_LAUNCHER()&&S.processes[LEXE()]&&!S.processes.game)b.push(`<div class="banner" style="display:flex;align-items:center;gap:10px"><span style="flex:1">The ${LNAME()} launcher is open. It can save its own copy of the settings over yours, so close it while you tune.</span><button class="btn small" onclick="closeVodka()">Close ${LNAME()} launcher</button></div>`);
  if(S.processes.game)b.push(`<div class="banner info">The game is running. Its F10 menu writes to the same file. Settings marked <i>next start</i> need a restart either way.</div>`);
  if(!S.settings_exists)b.push(`<div class="banner">No ${IS_LMB()?"lmb.toml":"settings.ini"} at <span class="mono">${esc(S.settings_path)}</span> yet. Saving will create it.</div>`);
  return b.join("");
}
function card(x){
  const v=cur(x.key), sv=saved(x.key), iss=issues(x.key);
  iss.sort((a,b)=>SEV_ORDER[a.sev]-SEV_ORDER[b.sev]);
  const tags=[];
  if(/Experimental/.test(x.desc))tags.push(`<span class="tag exp">experimental</span>`);
  if(x.section==="untested")tags.push(`<span class="tag unt">untested</span>`);
  if(/next start/.test(x.effect))tags.push(`<span class="tag restart">next start</span>`);
  else if(/resources again/.test(x.effect))tags.push(`<span class="tag rebuild">live · rebuilds renderer</span>`);
  else tags.push(`<span class="tag rebuild">live</span>`);
  if(x.env)tags.push(`<span class="tag">${x.env}</span>`);
  if(envFor(x.key).length)tags.push(`<span class="tag env">overridden</span>`);
  if(x.new)tags.push(`<span class="tag exp">new in your version</span>`);
  if(autoJust&&autoJust.includes(x.key))tags.push(`<span class="tag" style="background:#3a2f12;color:var(--acc)">set by Auto preset</span>`);
  tags.push((S.leave_alone||[]).includes(x.key)
    ?`<a href="#" class="tag" style="background:#2a2238;color:#cdb8ff;text-decoration:none" title="Auto preset and the Troubleshooter never change this. Click to allow again." onclick="allowAgainTune('${x.key}');return false">🔒 kept as you set it</a>`
    :`<a href="#" class="tag" style="opacity:.55;text-decoration:none" title="Never let Auto preset or the Troubleshooter change this setting" onclick="keepTune('${x.key}');return false">🔓 keep as is</a>`);
  const opts=x.values.map(o=>`<option value="${esc(o)}" ${o===v?"selected":""}>${o==="default"?"default (game / runner)":esc(o)}</option>`).join("");
  const main=iss.filter(i=>i.sev!=="ok"&&i.sev!=="info"||i.src==="NOTE"||i.src==="LOG"), rest=iss.filter(i=>!main.includes(i));
  const li=i=>`<div class="iss ${i.sev}"><span class="sev ${i.sev}">${i.sev==="none"?"no effect":i.sev}</span>${esc(i.text)}<span class="src">· ${SRC[i.src]||i.src}</span></div>`;
  return `<div class="card ${v!==sv?"pending":(!isDef(sv)?"changed":"")}" id="c_${x.key}">
   <div class="row"><div class="l"><span class="title">${esc(x.label)}</span><span class="key">${x.key}</span>
     <div class="desc">${esc(x.desc)}</div>
     <div class="tags">${tags.join("")}</div></div>
     <div><select onchange="setv('${x.key}',this.value)">${opts}</select>
     ${v!==sv?`<div class="prev">was: ${esc(sv)} <a href="#" onclick="setv('${x.key}','${esc(sv)}');return false" style="color:var(--acc)">undo</a></div>`:""}</div></div>
   ${main.length?`<div class="issues">${main.map(li).join("")}</div>`:""}
   <details class="more"><summary>${rest.length?rest.length+" more note"+(rest.length>1?"s":"")+" · ":""}add your own note</summary>
     ${rest.length?`<div class="issues">${rest.map(li).join("")}</div>`:""}
     <div class="note-in"><input id="n_${x.key}" placeholder="What did you see with ${esc(x.key)} = ${esc(v)}? (e.g. flicker on wet roads at night)">
     <select id="nv_${x.key}" style="min-width:110px"><option value="${esc(v)}">only when ${esc(v)}</option><option value="*">any value</option></select>
     <button class="btn small" onclick="addNote('${x.key}')">Add</button></div>
     ${(S.notes[x.key]||[]).length?`<div class="prev">${(S.notes[x.key]).map((n,i)=>`${esc(n.value)}: ${esc(n.text)} <a href="#" onclick="delNote('${x.key}',${i});return false" style="color:var(--mute)">✕</a>`).join("<br>")}</div>`:""}
   </details></div>`;
}


// ------------------------------------------------------------------ frame rate target
let TGT=null,tgtKey="",tgtT=null;
function tgtRefresh(force){const k=JSON.stringify([S.fps_target&&S.fps_target.target,pending,(S.runs||[]).length]);if(k===tgtKey&&!force)return;tgtKey=k;clearTimeout(tgtT);
  tgtT=setTimeout(async()=>{const r=await api("/api/target/suggest",{values:pending});if(r&&r.target){TGT=r;render()}},300)}
async function tgtSet(v){const r=await api("/api/target",{fps:v==="off"?null:+v});if(!r.ok){toast(r.error||"Couldn't save","bad");return}
  S.fps_target={target:r.target||null};TGT=null;tgtRefresh(true);render();
  toast(r.target?`Aiming for ${r.target} real fps. Auto will tune toward it.`:"Target off: Auto aims for the 30 fps stable line.","ok")}
function tgtApply(i){const s=TGT&&TGT.suggestions[i];if(!s||s.launcher)return;setv(s.key,s.to);toast(`${s.label} → ${s.to}. Save, then play a few minutes.`,"ok")}
function tgtCard(){
  tgtRefresh();
  const cur=S.fps_target&&S.fps_target.target, T=TGT;
  const fg=(pending.frame_generation??(S.values||{}).frame_generation)||"default", m=/^([2-6])x$/.test(fg)?+fg[0]:1;
  const opts=[["off","Off (30 fps stable line)"],...[40,50,60,72,90,120].map(n=>[String(n),n+" real fps"+(m>1?` (${n*m} shown)`:"")])];
  const sel=`<select onchange="tgtSet(this.value)" style="width:100%;margin-top:6px">${opts.map(([v,l])=>`<option value="${v}" ${String(cur||"off")===v?"selected":""}>${esc(l)}</option>`).join("")}</select>`;
  let body="";
  if(cur&&T){
    const imp={needed:["Needed","var(--bad)"],big:["Big","var(--ok)"],medium:["Medium","var(--acc)"],small:["Small","var(--mute)"]};
    const head=T.fps?`Last session: <b>${Math.round(T.fps)}</b> real fps${T.low?` (low ${Math.round(T.low)})`:""}`:`<span class="muted">Play a session of 3+ minutes to measure.</span>`;
    const list=(T.suggestions||[]).map((s,i)=>`<li style="margin:4px 0"><span style="color:${imp[s.impact][1]};font-size:11px;font-weight:600">${imp[s.impact][0]}</span>
      ${s.launcher?`<b>${esc(s.label)}</b>: ${esc(s.frm||"")} → ${esc(s.to)}`:`<a href="#" style="color:var(--acc)" onclick="tgtApply(${i});return false"><b>${esc(s.label)}</b> → ${esc(s.to)}</a>`}
      ${s.locked?' <span class="muted">(on your keep-as-is list)</span>':""}<div class="muted" style="font-size:11.5px">${esc(s.why)}</div></li>`).join("");
    body=`<div style="font-size:12.5px;margin-top:8px">${head}</div>
      ${T.reached?`<div style="font-size:12.5px;margin-top:4px;color:var(--ok)">✓ You're at your target.</div>`:""}
      ${list?`<div style="font-size:12px;margin-top:6px">${T.reached?"Still worth doing:":"Most likely to help, biggest first. Try one at a time:"}<ul style="margin:2px 0 0;padding-left:16px;list-style:none">${list}</ul></div>`:(T.reached||!T.fps?"":`<div class="muted" style="font-size:12px;margin-top:6px">Nothing obvious left to lower. Let Auto take it from here.</div>`)}
      <div class="muted" style="font-size:11px;margin-top:6px">Auto now aims for this: it lowers one setting per session until you get there, and only raises quality when you're well above it.</div>`;
  } else if(!cur) body=`<div class="muted" style="font-size:12px;margin-top:6px">Pick the real fps you want. Auto tunes toward it, and this card lists what would get you there.</div>`;
  return`<div class="card" style="margin-top:12px;padding:10px"><div class="title" style="font-size:13px">🎯 Frame rate target</div>${sel}${body}</div>`;
}
// ------------------------------------------------------------------ VODKA's video memory estimate (0.8.0+)
let FIT=null,fitKey="{}",fitT=null;
function STABLE_LINE(){return 30}
function fitRefresh(){const k=JSON.stringify(pending);if(k===fitKey)return;fitKey=k;clearTimeout(fitT);
  if(!Object.keys(pending).length){FIT=null;return}
  fitT=setTimeout(async()=>{const r=await api("/api/fit",{values:pending});if(JSON.stringify(pending)===k){FIT=r&&r.verdict?r:null;render()}},250)}
function fitCard(){
  fitRefresh();
  const f=(Object.keys(pending).length&&FIT)||S.vram_fit;
  if(!f||!f.budget_mb)return"";
  const gb=mb=>(mb/1024).toFixed(1),u=f.uncertainty_mb||300;
  const col={fits:"var(--ok,#3fb950)",tight:"var(--caution,#d29922)",over:"var(--bad,#f85149)"}[f.verdict];
  let word={fits:"Fits",tight:"Tight",over:"Too much"}[f.verdict];
  const M=f.measured,mpct=M&&M.budget_mb?M.peak_mb/M.budget_mb:0;
  const realHigh=M&&M.same&&(mpct>=0.9||M.pressure)&&f.verdict==="fits";
  const scale=Math.max(f.estimated_mb+u,f.total_mb,f.budget_mb,(f.measured&&f.measured.same?f.measured.peak_mb:0));
  const o=f.observed;
  const parts=[...f.segments].sort((a,b)=>b.mb-a.mb).map(s=>`<span><span>${esc(s.name)}</span><span>${gb(s.mb)} GB</span></span>`).join("");
  const LBL={console:"Console quality → Series S (launcher)",dlssPreset:"DLSS preset → default (launcher)",dlssInt8:"DLSS INT8 → off (launcher)"};
  const trims=(f.trims||[]).map(t=>{const x=S.schema.find(s=>s.key===t.key);
    return t.launcher?`<li>${esc(LBL[t.key]||t.key)}</li>`:`<li><a href="#" onclick="setv('${t.key}','${esc(t.value)}');return false" style="color:var(--acc)">${esc(x?x.label:t.key)} → ${esc(t.value)}</a> <span class="muted">−${gb(t.saves_mb)} GB</span></li>`}).join("");
  const tip0={fits:"Fits with room to spare.",tight:f.preset_advice?`DLSS preset ${esc(f.preset_advice)} is heavy on this card's tensor cores; VODKA suggests preset K.`:"Fits, but busy areas may soften distant textures.",over:"Likely more than your card can hold. Expect stutter or blurry textures."}[f.verdict];
  const tip=realHigh?`Measured, your last session with these settings used <b>${gb(M.peak_mb)} of ${gb(M.budget_mb)} GB</b>${M.pressure?" and hit VODKA's memory limits":""}. The estimate skips shadows, reflections and streaming, so trust the measurement.`:tip0;
  const barMb=M&&M.same?M.peak_mb:f.estimated_mb;
  const colr=realHigh?"var(--caution)":col;if(realHigh)word="Tight";
  return`<div class="card fit" style="margin-top:12px;padding:10px" title="VODKA's own estimate (vram-model.json from VODKA ${esc(S.vram_model_version||"")}), the same one its launcher shows">
   <div class="title" style="font-size:13px;display:flex;justify-content:space-between"><span>🧮 Video memory</span><span style="color:${colr}">${word}</span></div>
   <div style="font-size:12.5px;margin-top:3px">About <b>${gb(Math.max(0,f.estimated_mb-u))}–${gb(f.estimated_mb+u)} GB</b> of ~${gb(f.budget_mb)} GB${Object.keys(pending).length?' <span class="muted">(with unsaved edits)</span>':""}</div>
   <div class="track" title="${M&&M.same?"Bar: your last session's measured peak":"Bar: VODKA's estimate"}"><i style="width:${Math.min(100,100*barMb/scale)}%;background:${colr}"></i><b style="left:${100*f.budget_mb/scale}%"></b></div>
   <div class="desc" style="font-size:12px;margin:0 0 4px">${tip}</div>
   ${M&&!realHigh?`<div style="font-size:12px;margin-bottom:4px">${M.same?"Your last session (these settings)":'<span class="muted">Last session (other settings)</span>'}: <b>${gb(M.peak_mb)} GB</b> peak of ${gb(M.budget_mb)} GB${M.pressure?' <span style="color:var(--caution)">(hit memory limits)</span>':""}</div>`:""}
   ${o&&!(M&&M.same)?`<div style="font-size:12px;margin-bottom:4px">Last run with these settings: <b>${gb(o.peak_mb)} GB</b> peak${o.pressure_seen?' <span style="color:var(--caution,#d29922)">(memory pressure seen)</span>':" (no memory slowdowns)"}</div>`:""}
   ${trims?`<div style="font-size:12px;margin-bottom:4px">To make it fit, VODKA would trim:<ul style="margin:2px 0 0;padding-left:16px">${trims}</ul></div>`:""}
   <details><summary class="muted" style="font-size:12px;cursor:pointer">What uses it</summary><div class="parts" style="margin-top:4px">${parts}</div></details>
   <div class="muted" style="font-size:11px;margin-top:4px">Estimate: VODKA's own model, same as its launcher. It counts only the big features, so a real session's peak beats it.</div></div>`;
}
function tune(){
  const cats=S.categories.filter(c=>S.schema.some(x=>x.cat===c));
  if(!cats.includes(cat))cat=null;
  if(!cat)cat=cats[1];
  const side=cats.map(c=>{const ks=S.schema.filter(x=>x.cat===c);const ch=ks.filter(x=>!isDef(cur(x.key))).length;
    const w=ks.map(x=>worst(issues(x.key))).reduce((a,s)=>SEV_ORDER[s]<SEV_ORDER[a]?s:a,"ok");
    return `<div class="cat ${c===cat&&!q&&!autoJust?"on":""}" onclick="cat='${c}';q='';autoJust=null;render()"><span>${c}</span><span class="n">${ch?`<span class="dot" style="background:#3a4150;color:#ddd">${ch}</span>`:""}${["bad","risk"].includes(w)?`<span class="dot" style="background:var(--${w})">!</span>`:""}</span></div>`}).join("");
  let list=S.schema.filter(x=>autoJust?autoJust.includes(x.key):q?(x.key+" "+x.label+" "+x.desc).toLowerCase().includes(q.toLowerCase()):x.cat===cat);
  if(onlyChanged)list=list.filter(x=>!isDef(cur(x.key))||cur(x.key)!==saved(x.key));
  if(onlyIssues)list=list.filter(x=>["bad","risk","caution","none"].includes(worst(issues(x.key))));
  let calc="";
  if(!q&&cat==="Upscaling & frame generation"){const rr=renderRes();
    const fr=cur("frame_rate"),fg=cur("frame_generation");
    calc=`<div class="calc">${rr&&rr.w?`Render <b>${rr.w}×${rr.h}</b> → output <b>${rr.o[0]}×${rr.o[1]}</b> (${esc(rr.txt)}) · `:""}Frame cap <b>${esc(fr)}</b>${FGON()&&UPS()?` · frame generation <b>${fg}</b>${isDef(fr)?"":` → up to <b>${fr*fg[0]}</b> fps shown`}`:""}${S.launcher.dlssPreset?` · DLSS preset <b>${esc(S.launcher.dlssPreset)}</b> (launcher)`:""}</div>`}
  return banners()+`<div class="layout"><aside><div class="tools"><input type="search" placeholder="Search all ${S.schema.length} settings" value="${esc(q)}" oninput="q=this.value;autoJust=null;render();this.focus();this.setSelectionRange(this.value.length,this.value.length)" id="srch"></div>${side}
${IS_VODKA()?tgtCard()+fitCard():IS_LMB()?tgtCard():""}
   <div class="card" style="margin-top:12px;padding:10px"><div class="title" style="font-size:13px">📋 Settings codes</div><div class="desc" style="font-size:12px;margin:2px 0 8px">Share your setup as a short code, or load a friend's.</div>
    <div style="display:flex;flex-direction:column;gap:6px"><button class="btn small" onclick="presetCopy()">Copy my settings code</button><button class="btn small" onclick="presetPaste()">Paste a code…</button></div></div>
   <div class="legend" style="margin-top:14px;flex-direction:column;gap:3px"><span><span class="sev bad">bad</span>won't work / overridden</span><span><span class="sev risk">risk</span>known crash or breakage path</span><span><span class="sev caution">caution</span>likely visual or perf cost</span><span><span class="sev none">no effect</span>ignored with your other settings</span><span><span class="sev yours">yours</span>from your logs and notes</span></div></aside>
   <section>${autoJust?`<div class="banner info" style="display:flex;align-items:center;gap:10px"><span style="flex:1">Auto preset just changed these <b>${autoJust.length}</b> setting${autoJust.length>1?"s":""}. They're saved to ${esc(RN())}'s files${S.processes.game?"; the game picks them up (and its F10 menu shows them) after a restart":""}.</span><button class="btn small" onclick="autoJust=null;render()">Show all settings</button></div>`:""}
   <div class="secthead"><h2>${autoJust?"Changed by Auto preset":q?"Search: "+esc(q):esc(cat)}</h2><span class="muted">${cat&&IMPACT[cat]&&!q?"mostly affects "+IMPACT[cat]:""}</span><div class="spacer"></div>
   <label class="tog"><input type="checkbox" ${onlyChanged?"checked":""} onchange="onlyChanged=this.checked;render()">changed only</label>
   <label class="tog"><input type="checkbox" ${onlyIssues?"checked":""} onchange="onlyIssues=this.checked;render()">with warnings only</label></div>
   ${calc}${list.length?list.map(card).join(""):`<div class="empty">Nothing here with these filters.</div>`}</section></div>`;
}
function problems(){
  const rows=[];
  for(const x of S.schema){for(const i of issues(x.key)) if(["bad","risk","caution","none","yours"].includes(i.sev)) rows.push({x,i})}
  rows.sort((a,b)=>SEV_ORDER[a.i.sev]-SEV_ORDER[b.i.sev]);
  const lc=launcherChecks().filter(i=>["bad","risk","caution"].includes(i.sev));
  return banners()+`<div class="secthead"><h2>Everything worth a look with your current${Object.keys(pending).length?" + unsaved":""} settings</h2></div>
   ${rows.length+lc.length?`<table><tr><th>Setting</th><th>Value</th><th>Problem</th></tr>
   ${lc.map(i=>`<tr><td>Launcher</td><td></td><td><div class="iss ${i.sev}"><span class="sev ${i.sev}">${i.sev}</span>${esc(i.text)}<span class="src">· ${SRC[i.src]}</span></div></td></tr>`).join("")}
   ${rows.map(({x,i})=>`<tr><td><a href="#" onclick="cat='${x.cat}';q='';go('tune');setTimeout(()=>document.getElementById('c_${x.key}').scrollIntoView({block:'center'}),30);return false" style="color:var(--text)">${esc(x.label)}</a><div class="key" style="margin:0">${x.key}</div></td><td class="mono">${esc(cur(x.key))}</td><td><div class="iss ${i.sev}"><span class="sev ${i.sev}">${i.sev==="none"?"no effect":i.sev}</span>${esc(i.text)}<span class="src">· ${SRC[i.src]}</span></div></td></tr>`).join("")}</table>`
   :`<div class="empty">No warnings with these settings.</div>`}`;
}
const fmtT=t=>t?new Date(t*1000).toLocaleString():"?";
const fmtD=s=>s==null?"?":s<90?Math.round(s)+" s":Math.round(s/60)+" min";
const CAUSE={prep_ms:"CPU preparing the frame",thin_wait_ms:"CPU: waiting on the translator threads",gpu_wait_ms:"waiting on the GPU",present_ms:"presenting",dlssfg_ms:"frame generation",pre_prep_ms:"CPU: before prep",reflex_ms:"Reflex pacing",heapfeed_ms:"memory uploads",pso_wait_ms:"shader compiling",frame_wait_ms:"waiting for the frame",
  cpu:"CPU-side",gpu:"GPU-side",memory:"memory uploads",other:"game thread / Windows",compile:"shader compile"};
function resolved(c){return c.kind==="setup"&&S.runtimes.d3d12_mtime&&S.runtimes.d3d12_mtime>c.time&&S.runs.some(r=>r.kind==="Play"&&r.start>c.time&&r.settings)&&/887E0003|SDK version/i.test((c.inner||"")+c.said.join(" ")+c.why)}
let cmpPick=[];
function cmpToggle(t){cmpPick=cmpPick.includes(t)?cmpPick.filter(x=>x!==t):[...cmpPick,t].slice(-2);render()}
async function cmpShow(){
  const r=await api("/api/compare",{a:cmpPick[0],b:cmpPick[1]});
  if(!r.ok){toast(r.error||"Couldn't compare");return}
  const A=r.a,B=r.b, n=v=>v==null?null:Number(v);
  // better = green, worse = red; "higher" says which direction is good
  const cell=(va,vb,fmt,higher)=>{const a=n(va),b=n(vb);let ca="",cb="";
    if(a!=null&&b!=null&&a!==b){const bWins=higher?b>a:b<a;cb=bWins?"var(--ok)":"var(--bad)"}
    const d=a!=null&&b!=null&&a!==b?b-a:null;
    return`<td>${a==null?"–":fmt(a)}</td><td style="color:${cb};font-weight:${cb?600:400}">${b==null?"–":fmt(b)}</td><td style="color:${cb}">${d==null?"":(d>0?"+":"−")+fmt(Math.abs(d))}</td>`};
  const f0=x=>x.toFixed(0), f1=x=>(Math.round(x*10)/10).toString(), pct=x=>f0(x)+"%";
  const mix=m=>Object.entries(m||{}).sort((a,b)=>b[1]-a[1]).map(([k,v])=>`${v} ${k}`).join(", ")||"–";
  const capT=x=>`${x.cap??"–"}${x.frame_gen&&!["default","off"].includes(x.frame_gen)?` (+${esc(x.frame_gen)} FG)`:""}`;
  const verd=x=>`<span class="sev ${({good:"ok",crash:"bad",vram:"bad",stream:"risk",stutter:"risk",slow:"caution",short:"none"})[x.verdict]||"none"}">${esc(x.verdict_name)}</span>`;
  const rows=[["Length",`<td>${A.minutes} min</td><td>${B.minutes} min</td><td></td>`],
   ["Result",`<td>${verd(A)}</td><td>${verd(B)}</td><td></td>`],
   ["FPS cap used",`<td>${capT(A)}</td><td>${capT(B)}</td><td></td>`],
   ["Real fps, median",cell(A.fps_median,B.fps_median,f0,true)],
   ["Real fps, low",cell(A.fps_low,B.fps_low,f0,true)],
   ["Stutters per minute",cell(A.hitches_per_min,B.hitches_per_min,f1,false)],
   ["Worst stutter",cell(A.worst_ms,B.worst_ms,x=>f0(x)+" ms",false)],
   ["Video memory used",cell(A.vram_pct,B.vram_pct,pct,false)],
   ["PC RAM free, lowest",cell(A.ram_free,B.ram_free,x=>(x/1024).toFixed(1)+" GB",true)],
   ["Textures thrown out",cell(A.texture_drops,B.texture_drops,x=>Math.round(x).toLocaleString(),false)],
   ["Stutter causes",`<td>${esc(mix(A.hitch_mix))}</td><td>${esc(mix(B.hitch_mix))}</td><td></td>`]];
  const diff=r.diff.length?`<table style="width:100%"><tr><th>Setting</th><th>Earlier</th><th>Later</th></tr>${r.diff.map(d=>`<tr><td>${esc(d.label)}</td><td class="mono">${esc(d.a)}</td><td class="mono">${esc(d.b)}</td></tr>`).join("")}</table>`:`<div class="muted">Same settings in both sessions, so any difference comes from where you played or how long.</div>`;
  const warn=[];
  if(r.short.length)warn.push("One of these sessions is under 5 minutes, so its numbers are rough.");
  if(r.diff.length>3)warn.push(`${r.diff.length} settings changed between these sessions, so it's hard to say which one made the difference. Changing one thing at a time gives clearer answers.`);
  $("#modal").innerHTML=`<div class="modal" onclick="if(event.target===this)closeModal()"><div class="box" style="max-width:820px">
   <h2 style="margin-top:0">📊 Compare sessions</h2>
   <table style="width:100%"><tr><th></th><th>Earlier<div class="muted" style="font-weight:400">${fmtT(A.start)}</div></th><th>Later<div class="muted" style="font-weight:400">${fmtT(B.start)}</div></th><th>Change</th></tr>
   ${rows.map(([k,c])=>`<tr><td>${k}</td>${c}</tr>`).join("")}</table>
   <div class="muted" style="font-size:12px;margin:4px 0 12px">Green is better, red is worse. Play the same kind of stretch (e.g. the same drive) for fair numbers.</div>
   ${warn.map(w=>`<div class="iss caution" style="margin-bottom:6px"><span class="sev caution">note</span>${esc(w)}</div>`).join("")}
   <h3 style="margin:14px 0 6px">Settings that differed</h3>${diff}
   <div style="display:flex;justify-content:flex-end;gap:8px;margin-top:14px"><button class="btn" onclick="closeModal()">Close</button></div></div></div>`;
}
function logs(){
  const plays=S.runs.filter(r=>r.kind==="Play");
  let prev=null;
  const runRows=S.runs.slice().reverse().map(r=>{
    let diff="";
    if(r.kind==="Play"&&r.settings){
      const p=plays[plays.indexOf(r)-1];
      if(p&&p.settings){const ks=new Set([...Object.keys(r.settings.values),...Object.keys(p.settings.values)]);
        const d=[...ks].filter(k=>(r.settings.values[k]??"default")!==(p.settings.values[k]??"default")).map(k=>`${k}: ${p.settings.values[k]??"default"} → ${r.settings.values[k]??"default"}`);
        diff=d.length?d.join("<br>"):"same settings as the session before";}
      else diff=Object.entries(r.settings.values).map(([k,v])=>`${k}=${v}`).join(", ");
    }
    const causes=Object.entries(r.hitch_causes||{}).sort((a,b)=>b[1]-a[1]).slice(0,2).map(([k,n])=>`${n}× ${CAUSE[k]||k}`).join(", ");
    const bad=r.exit&&r.exit!=="0"&&!/^0x0+$/.test(r.exit);
    const canCmp=r.kind==="Play"&&r.settings;
    return `<tr><td style="text-align:center">${canCmp?`<input type="checkbox" title="Pick two sessions to compare" ${cmpPick.includes(r.start)?"checked":""} onchange="cmpToggle(${r.start})">`:""}</td><td>${fmtT(r.start)}<div class="muted">${esc(r.kind)} · ${fmtD(r.duration_s)}</div></td>
     <td>${bad?`<span class="sev bad">exit ${esc(r.exit)}</span>`:r.finished?`<span class="sev ok">closed</span>`:`<span class="sev caution">no end logged</span>`}</td>
     <td>${r.hitch_count?`${r.hitch_count} hitch${r.hitch_count>1?"es":""}${r.hitches_per_min!=null?` (${r.hitches_per_min}/min)`:""}, worst ${r.hitch_worst_ms.toFixed(0)} ms<div class="muted">${esc(causes)}</div>`:"–"}
       ${Object.keys(r.fg_paused).length?`<div class="muted">FG paused: ${Object.entries(r.fg_paused).map(([k,n])=>n+"× "+k).join(", ")}</div>`:""}</td>
     <td class="mono" style="font-size:11px">${diff}${r.settings&&Object.keys(r.settings.env).length?`<div style="color:var(--risk)">env: ${Object.entries(r.settings.env).map(([k,e])=>`${k}=${e.value} (${e.var})`).join(", ")}</div>`:""}
       ${r.errors.length?`<div style="color:var(--bad)">${r.errors.map(esc).join("<br>")}</div>`:""}</td></tr>`}).join("");
  const crashRows=S.crashes.map(c=>{
    const fixedSince=resolved(c);
    return `<tr><td>${fmtT(c.time)}${c.count>1?` <b>×${c.count}</b><div class="muted">since ${fmtT(c.first)}</div>`:""}<div class="muted">${esc(c.file.split(/[\\/]/).slice(-2).join("/"))}</div></td>
    <td class="mono">${esc(c.code||"")}${c.inner?"<br>"+esc(c.inner):""}</td>
    <td>${c.why?esc(c.why):"<span class='muted'>No known pattern.</span>"}${fixedSince?`<div class="iss ok" style="margin-top:4px"><span class="sev ok">resolved</span>D3D12Core.dll was installed after this crash and later play sessions ran, so this was a setup problem, not a settings problem.</div>`:""}
    ${c.said.length?`<div class="mono muted" style="margin-top:4px">${c.said.map(esc).join("<br>")}</div>`:""}</td></tr>`}).join("");
  const hist=S.history.slice().reverse().map(h=>`<tr><td>${fmtT(h.time)}</td><td class="mono">${Object.entries(h.diff).map(([k,[a,b]])=>`${k}: ${esc(a)} → ${esc(b)}`).join("<br>")||"(no change)"}</td></tr>`).join("");
  const mfg=S.mfg.map(m=>`<tr><td class="mono">${esc(m.file)}</td><td>${fmtT(m.mtime)}</td><td>${m.clean_exit?"clean exit":"<span class='sev caution'>no 'Session end'</span> ended abruptly, or the game was still running"}${m.faults.length?"<div class='mono' style='color:var(--risk)'>"+m.faults.map(esc).join("<br>")+"</div>":""}${m.dump?" · crash dump present":""}</td></tr>`).join("");
  return `${shareBar()}<div class="secthead"><h2>Play sessions</h2><span class="muted">from the launcher log, with the settings each session actually used</span></div>
   <div class="banner info">To test a change: change <b>one</b> thing, play the same stretch (e.g. drive the same route for 5 minutes), then come back. Hitches/min and exits are compared per setting value on each setting's card.</div>
   <div style="display:flex;align-items:center;gap:10px;margin:6px 0 8px"><span class="muted" style="font-size:12.5px">Tick two play sessions to compare them side by side.</span><div class="spacer"></div><button class="btn small primary" ${cmpPick.length===2?"":"disabled"} onclick="cmpShow()">📊 Compare ${cmpPick.length?`(${cmpPick.length}/2)`:""}</button>${cmpPick.length?`<button class="btn small" onclick="cmpPick=[];render()">Clear</button>`:""}</div>
   ${runRows?`<table><tr><th title="Compare">⇄</th><th>When</th><th>Ended</th><th>Hitches (≥65 ms)</th><th>Settings vs. previous session</th></tr>${runRows}</table>`:`<div class="empty">No launcher log found.</div>`}
   <div class="secthead" style="margin-top:22px"><h2>Crashes</h2></div>
   ${crashRows?`<table><tr><th>When</th><th>Code</th><th>What it means</th></tr>${crashRows}</table>`:`<div class="empty">No crashes logged.</div>`}
   <div class="grid2" style="margin-top:22px"><div><div class="secthead"><h2>Changes made with this tuner</h2></div>${hist?`<table>${hist}</table>`:`<div class="empty">None yet.</div>`}</div>
   <div><div class="secthead"><h2>MFG-Unlocker logs</h2></div>${mfg?`<table>${mfg}</table>`:`<div class="empty">None.</div>`}</div></div>`;
}
function launcherChecks(){
  const L=S.launcher,o=[],s=S.gpu.rtx_series;
  if(L.rt&&L.rt!=="hardware")o.push(I("risk",`Launcher ray tracing is '${L.rt}'. VODKA removed RT off because it breaks indoor lighting and bloom.`,"CHG"));
  if(L.useMfgUnlocker&&s===40&&FGON()&&cur("frame_generation")==="2x")o.push(I("info","RTX 40 does 2x DLSS FG natively. MFG-Unlocker is only needed for 3x/4x, so you could turn it off to rule it out if FG misbehaves.","DOC"));
  if(L.useMfgUnlocker&&s===50)o.push(I("caution","RTX 50 has native multi frame generation, so MFG-Unlocker isn't needed.","DOC"));
  if(L.vsync&&FGON())o.push(I("info","VSync plus frame generation adds latency. Reflex and a cap below your refresh rate help.","EXP"));
  if(L.lazyPipelines)o.push(I("caution","Lazy Pipeline Compilation: faster startup, but more hitches the first time you visit a scene.","DOC"));
  if(L.mipBias!=null&&!isDef(cur("manual_mip_bias")))o.push(I("caution","Both the launcher mip bias and manual_mip_bias are set.","DOC"));
  if(L.dlssInt8&&L.dlssInt8!=="off"&&s>=40)o.push(I("caution","The DLSS INT8 path is meant for older RTX (sm86 files). On your card the normal DLSS is the expected choice.","EXP"));
  if(L.asyncCompute===false)o.push(I("info","Host async compute queue off: more stable on some drivers, slower.","EXP"));
  if(S.runtimes.d3d12===false)o.push(I("bad","D3D12Core.dll (Agility SDK) is missing from the runner's D3D12 folder, so the game can't create a device.","DOC"));
  return o;
}

// ------------------------------------------------------------------ DLSS 5 Neural Rendering files for Larp More Better
let nrPoll=null;
function nrCard(compact){
  const N=S.lmb_nr; if(!N||!N.nvidia) return "";
  const J=N.job||{}, busy=["starting","downloading","checking","copying","extracting"].includes(J.state);
  if(N.rejected&&N.rejected.length){
    const msg=`Larp More Better refuses ${N.rejected.length>1?"these DLSS 5 files":"this DLSS 5 file"} because ${N.rejected.length>1?"they aren't":"it isn't"} signed by NVIDIA, and it won't start while DLSS 5 is on: <span class="mono">${N.rejected.map(esc).join(", ")}</span>. ${N.supported?"":"On RTX 20/30/40 cards LMB can't use DLSS 5 yet."}`;
    const btn=`<button class="btn small primary" onclick="nrRemove()">Remove ${N.rejected.length>1?"them":"it"}</button>`;
    if(compact) return `<div class="iss bad" style="margin-top:6px"><span class="sev bad">files</span>${msg} ${btn}</div>`;
    return `<div class="card" style="margin-bottom:14px;padding:12px;border-color:var(--bad)"><div class="title" style="font-size:14px">🧠 DLSS 5 Neural Rendering files</div><div style="font-size:13px;margin-top:6px">${msg}</div><div style="margin-top:8px">${btn}</div></div>`;
  }
  if(!N.supported){
    if(compact) return `<div class="iss info" style="margin-top:6px"><span class="sev info">files</span>Larp More Better only accepts NVIDIA-signed DLSS 5 files, which exist for RTX 50 cards only, so this does nothing on your card. VODKA can run DLSS 5 on RTX 20/30/40.</div>`;
    return `<div class="card" style="margin-bottom:14px;padding:12px"><div class="title" style="font-size:14px">🧠 DLSS 5 Neural Rendering files</div>
      <div style="font-size:13px;margin-top:6px">Not available on your card in Larp More Better. LMB checks that the DLSS 5 file is signed by NVIDIA before it starts. NVIDIA's signed file is the RTX 50 (FP8) build. RTX 20/30/40 cards need the FP16 build, which only exists as an unsigned community conversion, and LMB refuses it. VODKA does accept that build, so DLSS 5 still works there.</div></div>`;
  }
  const pct=J.state==="downloading"&&J.total?Math.floor(100*J.done/J.total):J.state==="checking"?Math.floor(100*(J.checked||0)):null;
  const stateTxt={starting:"Starting…",downloading:`Downloading… ${pct??0}% of ${N.download_mb} MB`,extracting:"Unpacking…",checking:`Checking the file's fingerprint… ${pct??0}%`}[J.state]||"";
  const btns=N.installed?"":`${N.from_vodka?`<button class="btn small primary" onclick="nrInstall('vodka')" ${busy?"disabled":""}>Copy from VODKA (no download)</button> `:""}<button class="btn small${N.from_vodka?"":" primary"}" onclick="nrInstall('download')" ${busy?"disabled":""}>Download (${N.download_mb} MB)</button>`;
  const body=N.installed?`<span style="color:var(--ok)">✓ Installed</span> in <span class="mono">${esc(N.folder)}</span> (${esc(N.label)}). Turn on <b>DLSS 5 Neural Rendering</b> on the Tune tab.`
    :busy?esc(stateTxt):J.state==="error"?`<span style="color:var(--bad)">Couldn't install: ${esc(J.error||"")}</span>`
    :`Larp More Better doesn't include the DLSS 5 file. Your card uses the <b>${esc(N.label)}</b>, which goes in <span class="mono">${esc(N.folder)}</span>.`;
  if(compact) return N.installed?"":`<div class="iss info" style="margin-top:6px"><span class="sev info">files</span>${body} ${btns}</div>`;
  return `<div class="card" style="margin-bottom:14px;padding:12px"><div class="title" style="font-size:14px">🧠 DLSS 5 Neural Rendering files</div>
    <div style="font-size:13px;margin-top:6px">${body}</div>${btns?`<div style="margin-top:8px">${btns}</div>`:""}
    <div class="muted" style="font-size:11.5px;margin-top:8px">This is the NVIDIA-signed file VODKA's <i>Get Runtimes</i> uses. The tuner checks it against the exact fingerprint VODKA pins before installing, and refuses anything else. A download comes from the same GitHub release VODKA uses (dlss-unlocked).</div></div>`;
}
async function nrRemove(){
  const r=await api("/api/lmb/nr/remove",{});
  if(!r||!r.ok){toast((r&&r.error)||"Couldn't remove","bad");return}
  toast(`Removed ${r.removed.length} file${r.removed.length===1?"":"s"}. Larp More Better will start again.`,"ok",6000);
  S.lmb_nr=await api("/api/lmb/nr/status",{}); render();
}
async function nrInstall(source){
  const N=S.lmb_nr;
  if(source==="download"&&!await dialog({icon:"⬇️",title:`Download ${N.download_mb} MB?`,body:`The tuner downloads the archive VODKA uses for DLSS 5 (from the <span class="mono">ShyVortex/dlss-unlocked</span> release on GitHub), checks its fingerprint, and installs only the ${esc(N.label)} into Larp More Better's <span class="mono">${esc(N.folder)}</span>. It takes a while on slower connections.`,ok:"Download",cancel:"Cancel"}))return;
  const r=await api("/api/lmb/nr/install",{source});
  if(!r.ok){toast(r.error||"Couldn't start","bad");return}
  clearInterval(nrPoll);
  nrPoll=setInterval(async()=>{const s=await api("/api/lmb/nr/status",{});if(!s)return;S.lmb_nr=s;render();
    if(!["starting","downloading","checking","copying","extracting"].includes((s.job||{}).state)){clearInterval(nrPoll);
      if(s.job.state==="done")toast("DLSS 5 files installed. Turn on Neural Rendering on the Tune tab.","ok",7000);}},800);
}

// ------------------------------------------------------------------ 💾 Saves: open each runner's save folder
async function savesMenu(ev){
  ev.stopPropagation();
  const pop=document.getElementById("savesPop");
  if(pop.style.display!=="none"){pop.style.display="none";return}
  pop.innerHTML='<div class="spsub" style="padding:8px">Looking…</div>'; pop.style.display="block";
  const L=await api("/api/saves",{})||[];
  const ago=t=>{if(!t)return"no saves yet";const m=(Date.now()/1000-t)/60;return "last saved "+(m<60?Math.max(1,Math.round(m))+" min ago":m<1440?Math.round(m/60)+" h ago":fmtT(t))};
  pop.innerHTML=(L.length?L.map(x=>`<div class="sprow"><div style="flex:1;min-width:0">
      <div class="spnm">${esc(x.name)}${x.version&&!String(x.name).includes(String(x.version))?` <span class="spsub">${esc(String(x.version))}</span>`:""}</div>
      <div class="spsub">${x.exists?esc(ago(x.newest))+(x.backups?` · ${x.backups} backup${x.backups>1?"s":""} beside it`:""):"folder not created yet"}</div>
      <div class="spsub mono">${esc(x.folder)}</div></div>
      <button class="btn small${x.exists?"":""}" ${x.exists?"":"disabled"} onclick="savesOpen('${x.id}')">Open</button></div>`).join("")
    :'<div class="spsub" style="padding:8px">No runners found.</div>')+
    (L.length>1?savesMove(L):"")+`<div id="svBk"></div>`;
  savesBk();
}
function savesMove(L){
  const has=L.filter(x=>x.newest).sort((a,b)=>b.newest-a.newest), src=has[0]||L[0], dst=L.find(x=>x.id!==src.id);
  const opt=sel=>L.map(x=>`<option value="${x.id}" ${x.id===sel.id?"selected":""}>${esc(x.name)}</option>`).join("");
  return `<div style="padding:10px 8px;border-top:1px solid var(--line);margin-top:4px"><div class="spnm">Copy a save to another launcher</div>
    <div style="display:flex;gap:6px;align-items:center;margin-top:7px;flex-wrap:wrap"><select id="svFrom" aria-label="Copy from">${opt(src)}</select><span>→</span><select id="svTo" aria-label="Copy to">${opt(dst)}</select>
    <button class="btn small primary" id="svGo" onclick="savesGo()">Copy…</button></div>
    <div class="spsub" style="word-break:normal;margin-top:6px">Close the game first. Both launchers' saves are backed up before anything changes.</div></div>`;
}
const svT=t=>t?fmtT(t):"none";
async function savesGo(){
  const from=$("#svFrom").value,to=$("#svTo").value;
  if(from===to){toast("Pick two different launchers","bad");return}
  const P=await api("/api/saves/preview",{from,to});
  document.getElementById("savesPop").style.display="none";
  if(!P||!P.ok){dialog({icon:"⚠️",tone:"warn",title:"Can't copy these saves",body:esc((P&&P.error)||"Something went wrong."),ok:"OK",cancel:null});return}
  const yes=await dialog({icon:P.older?"⚠️":"💾",tone:P.older?"warn":"ok",danger:P.older,title:P.older?`${esc(P.dst)} has newer progress`:`Copy saves from ${esc(P.src)} to ${esc(P.dst)}?`,
    body:`${P.older?`You'd replace newer saves in <b>${esc(P.dst)}</b> with older ones from <b>${esc(P.src)}</b>. Did you mean to go the other way?`:""}<ul>
      <li><b>${esc(P.src)}</b>: ${P.slots} save slot${P.slots===1?"":"s"}, last saved ${esc(svT(P.newest))}. Its saves stay where they are.</li>
      <li><b>${esc(P.dst)}</b>: ${P.dst_newest?`last saved ${esc(svT(P.dst_newest))}. Slots replaced: ${P.replaced}.${P.kept?` Slots only it has, kept: ${P.kept}.`:""}`:"no saves yet."}</li>
      <li>In-game options come along too. Photos on both sides are kept.</li>
      <li>Both sides are backed up first, and you can undo this from the Saves menu.</li></ul>`,
    ok:P.older?"Replace with older saves":"Back up and copy",cancel:"Cancel"});
  if(!yes)return;
  toast("Backing up and copying…");
  const r=await api("/api/saves/migrate",{from,to});
  if(!r||!r.ok){dialog({icon:"⚠️",tone:"warn",title:"The saves weren't copied",body:esc((r&&r.error)||"Something went wrong."),ok:"OK",cancel:null});return}
  dialog({icon:"✅",tone:"ok",title:"Saves copied",body:`<b>${esc(r.dst)}</b> now has ${r.slots} save slot${r.slots===1?"":"s"}, checked against the originals. If something looks wrong in the game, open <b>💾 Saves</b> and restore the backup from ${esc(fmtT(Date.now()/1000))}.`,ok:"OK",cancel:null});
}
async function savesBk(){
  const r=await api("/api/saves/backups",{}), el=document.getElementById("svBk"); if(!el||!r||!r.ok||!r.list.length)return;
  el.innerHTML=`<details style="padding:8px;border-top:1px solid var(--line)"><summary style="cursor:pointer">Save backups (${r.list.length})</summary><div style="max-height:220px;overflow:auto">${r.list.map(b=>`<div style="margin-top:9px"><div>${esc(b.why||"Backup")}</div><div class="spsub">${esc(fmtT(b.time))}</div><div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:4px">${Object.entries(b.sides).map(([k,x])=>`<button class="btn small" onclick="savesRestore('${b.id}','${k}')">Restore ${esc(x.name)}</button>`).join("")}</div></div>`).join("")}</div>
    <button class="btn small" style="margin-top:9px" onclick="api('/api/saves/backups',{open:true})">Open backup folder</button></details>`;
  el._list=r.list;
}
async function savesRestore(id,side){
  const b=(document.getElementById("svBk")._list||[]).find(x=>x.id===id), x=b&&b.sides[side]; if(!x)return;
  document.getElementById("savesPop").style.display="none";
  if(!await dialog({icon:"⏪",tone:"warn",title:`Restore ${esc(x.name)}'s saves?`,body:`${x.empty?`<b>${esc(x.name)}</b> had no saves at that point, so it goes back to having none.`:`<b>${esc(x.name)}</b> goes back to exactly how it was on ${esc(fmtT(b.time))}.`} What it has now is backed up first. Close the game before you continue.`,ok:"Back up and restore",cancel:"Cancel"}))return;
  const r=await api("/api/saves/restore",{id,side});
  if(r&&r.ok)toast(`${r.name}'s saves are restored.`,"ok",6000);
  else dialog({icon:"⚠️",tone:"warn",title:"The saves weren't restored",body:esc((r&&r.error)||"Something went wrong."),ok:"OK",cancel:null});
}
async function savesOpen(id){
  const r=await api("/api/saves/open",{id});
  if(!r.ok)toast(r.error||"Couldn't open it","bad");
  document.getElementById("savesPop").style.display="none";
}
document.addEventListener("click",e=>{const p=document.getElementById("savesPop");if(p&&p.style.display!=="none"&&!p.contains(e.target))p.style.display="none"});

// ------------------------------------------------------------------ 📊 Quality levels + 🎯 target FPS in the toolbar
function tgtTop(){
  const el=document.getElementById("tgtTop"); if(!el)return;
  const cur=String((S.fps_target&&S.fps_target.target)||"off");
  const fg=(pending.frame_generation??(S.values||{}).frame_generation)||"default", m=/^([2-6])x$/.test(fg)?+fg[0]:1;
  const opts=[["off","Off (30 stable)"],...[30,40,50,60,72,90,120].map(n=>[String(n),n+" real"+(m>1?` (${n*m} shown)`:"")])];
  const html=opts.map(([v,l])=>`<option value="${v}" ${cur===v?"selected":""}>${esc(l)}</option>`).join("");
  if(el.dataset.h!==html){el.innerHTML=html;el.dataset.h=html}
}
// ------------------------------------------------------------------ your own DLSS mode and frame gen multiplier
const UMN={"native":"Native (DLAA)","ultra quality":"Ultra Quality","quality":"Quality","balanced":"Balanced","performance":"Performance","ultra performance":"Ultra Performance"};
const keptKey=k=>(S.leave_alone||[]).includes(k);
function modeTop(){
  const up=cur("upscaler"), nv=S.gpu.vendor==="nvidia";
  const lab=document.getElementById("umLab"); if(!lab)return;
  lab.textContent=up==="fsr"?"FSR":up==="xess"?"XeSS":(up==="dlss"||nv)?"DLSS":"Upscaling";
  for(const [k,id,box] of [["upscaler_mode","umTop","umBox"],["frame_generation","fgTop","fgBox"]]){
    const x=(S.schema||[]).find(s=>s.key===k), el=document.getElementById(id), b=document.getElementById(box);
    b.style.display=x?"":"none"; if(!x)continue;
    const kept=keptKey(k), v=cur(k), nm=y=>k==="upscaler_mode"?(up==="dlss"||nv||y!=="native"?UMN[y]||y:"Native"):y==="off"?"Off":y;
    const html=`<option value="auto" ${kept?"":"selected"}>Tuner picks (${isDef(v)?"default":esc(nm(v)).replace(" (DLAA)","")})</option>`+(kept&&isDef(v)?`<option selected value="default">Default</option>`:"")
      +x.values.filter(y=>y!=="default").map(y=>`<option value="${esc(y)}" ${kept&&y===v?"selected":""}>${esc(nm(y))}</option>`).join("");
    if(el.dataset.h!==html){el.innerHTML=html;el.dataset.h=html}
  }
}
// RTX 20/30/40 on VODKA: 3x and 4x only run with the launcher's "Unlock frame generation" switch on
const needsUnlock=v=>IS_VODKA()&&/^[34]x$/.test(v)&&S.gpu.rtx_series&&S.gpu.rtx_series<50&&(isDef(cur("frame_generator"))||cur("frame_generator")==="dlss")&&((S.launcher.useMfgUnlocker===false&&!S.env.LARP_MFG_UNLOCKER)||(S.mfg_lock!=null&&S.mfg_lock+"x"!==v));
// what stops it, in one sentence
const fgBlock=v=>S.launcher.useMfgUnlocker===false&&!S.env.LARP_MFG_UNLOCKER?`Your card needs <b>Unlock frame generation</b> on in VODKA's launcher, and it's off, so VODKA runs 2x instead of ${v}.`:`MFG-Unlocker is locked to ${S.mfg_lock==="dynamic"?"its own dynamic mode":`<b>${S.mfg_lock}x</b> in its own settings`}, which overrides VODKA's ${v}. It should follow the game instead.`;
async function unlockFg(){
  const P=await procs(); let reopen=false;
  if(P.game){toast("Quit the game first, then try again.","bad",6000);return false}
  if(P[LEXE()]){ if(!await dialog({icon:"🍸",tone:"warn",title:"Close VODKA's launcher first?",body:"It has to be closed while the tuner changes its frame generation settings, or it would change them back. It opens again right after.",ok:"Close it",cancel:"Cancel"}))return false;
    if(!await closeVodka())return false; reopen=true; }
  const r=await api("/api/vodka/unlocker",{on:true});
  if(!r||!r.ok){await dialog({icon:"⚠️",tone:"warn",title:"Couldn't fix it",body:esc((r&&r.error)||"Something went wrong."),ok:"OK",cancel:null});if(reopen)await openVodka();return false}
  await reload(true); if(reopen&&!Object.keys(pending).length)await openVodka();
  toast(Object.keys(pending).length?"Frame generation is unlocked. Now click Save.":"Frame generation is unlocked. It takes effect the next time you start the game.","ok",7000); return true;
}
async function modePick(k,v){
  if(v==="auto"){await api("/api/auto/unlock",{key:k});await reload(true);toast(k==="upscaler_mode"?"The tuner can choose the upscaling mode again.":"The tuner can choose frame generation again.");return}
  const put=(a,b)=>{if(b===saved(a))delete pending[a];else pending[a]=b}, has=a=>(S.schema||[]).find(s=>s.key===a);
  const old=/^([2-6])x$/.test(cur("frame_generation"))?+cur("frame_generation")[0]:1;
  put(k,v);
  const notes=[];
  if(has("upscaler")&&(isDef(cur("upscaler"))||cur("upscaler")==="off")&&!(k==="frame_generation"&&v==="off")){
    const w=S.gpu.vendor==="nvidia"&&S.gpu.rtx_series?"dlss":"fsr"; if(has("upscaler").values.includes(w)){put("upscaler",w);notes.push(`${w.toUpperCase()} is switched on too, since this needs an upscaler.`)}}
  if(k==="frame_generation"){
    const m=/^([2-6])x$/.test(v)?+v[0]:1, fr=has("frame_rate"), nums=fr?fr.values.filter(y=>/^\d+$/.test(y)).map(Number).sort((a,b)=>a-b):[];
    const top=nums[nums.length-1], now=/^\d+$/.test(cur("frame_rate"))?+cur("frame_rate"):0, tgt=S.fps_target&&S.fps_target.target;
    if(S.cap_counts_fg&&m>1&&top){
      const need=(tgt||(now?now/old:0))*m, fit=nums.find(n=>n>=need)||top;
      if(need&&now&&fit>now){put("frame_rate",String(fit));notes.push(`The frame rate cap goes from ${now} to ${fit}, because it counts generated frames.`)}
      const most=Math.floor(top/m);
      if(m>2)notes.push(`${LNAME()}'s highest cap is ${top} fps on screen, so ${v} allows at most <b>${most} real fps</b>.${tgt&&tgt>most?` That's under your ${tgt} fps target.`:""}`);
    }
    if(m>2){
      const g=cur("frame_generator"), s=S.gpu.rtx_series;
      if(!IS_LMB()&&g==="fsr")notes.push("FSR frame generation only does 2x. Set the frame generator to DLSS for more.");
      if(!IS_LMB()&&g==="xess"&&S.gpu.vendor!=="intel")notes.push("XeSS frame generation only does 2x on this card.");
      if(IS_VODKA()&&s&&s<50&&(isDef(g)||g==="dlss")){
        if(needsUnlock(v))notes.push(fgBlock(v));
        if(cur("neural_rendering")==="on")notes.push(`DLSS 5 Neural Rendering pauses at ${v} on this card. VODKA does that to avoid a graphics card hang.`);
      }
      if(IS_LMB()&&s===40){
        if(cur("latency_mode")==="frame_warp")notes.push(`Frame Warp has to be off for ${v} on RTX 40 cards. Set Latency mode to Reflex Boost instead.`);
        if(cur("mfg_unlocker")==="off")notes.push(`MFG Unlocker has to be on Auto for ${v} on RTX 40 cards, and it's off.`);
      }
    }
  }
  await api("/api/never",{keys:[k]}); await reload(true); TGT=null; tgtRefresh(true); render();
  const name=k==="upscaler_mode"?(UMN[v]||v):v==="off"?"Frame generation off":v+" frame generation";
  if(k==="frame_generation"&&needsUnlock(v)){
    if(await dialog({icon:"⚠️",tone:"warn",title:`${esc(v)} needs one more change`,body:`<ul>${notes.map(n=>`<li>${n}</li>`).join("")}</ul>The tuner can fix that for you.`,ok:"Fix it",cancel:"Not now"}))await unlockFg();
  }else if(notes.length)dialog({icon:"ℹ️",tone:"ok",title:`${esc(name)} picked`,body:`<ul>${notes.map(n=>`<li>${n}</li>`).join("")}</ul>${Object.keys(pending).length?"Click <b>Save</b> to apply it.":""}`,ok:"OK",cancel:null});
  else toast(`${name} picked. The tuner will leave it alone. ${Object.keys(pending).length?"Click Save to apply it.":""}`,"ok",5000);
}
const QNAME={low:"Low",medium:"Medium",high:"High",ultra:"Ultra"};
async function qualMenu(ev){
  ev.stopPropagation();
  const pop=document.getElementById("qualPop");
  if(pop.style.display!=="none"){pop.style.display="none";return}
  pop.innerHTML='<div class="spsub" style="padding:8px">Working it out…</div>'; pop.style.display="block";
  const P=await api("/api/quality",{values:pending})||{tiers:[]};
  const tgt=P.target;
  const R=P.last;
  pop.innerHTML=(R?`<div class="spsub" style="padding:6px 8px 0;word-break:normal">Last pick (${QNAME[R.tier]||""}): estimated ${R.lo}–${R.hi}, you got <b>${R.got}</b> real fps.</div>`:"")+`<div class="spsub" style="padding:6px 8px;word-break:normal">${tgt?`Fitted to your <b>${tgt} real fps</b> target.`:"No target FPS set: each level goes as high as your hardware allows."} Nothing is saved until you review and click <b>Save</b>.</div>`+
    P.tiers.map(t=>`<div class="sprow" style="cursor:pointer" onclick="qualPick('${t.tier}')"><div style="flex:1">
      <div class="spnm">${QNAME[t.tier]}</div>
      <div class="spsub" style="word-break:normal">${t.error?esc(t.error):`${t.est_fps?`<b style="color:${t.reachable?"var(--ok)":"var(--acc)"}">${t.est_lo}–${t.est_hi} real fps</b>${t.reachable?"":" · target out of reach"} · `:""}${t.count?`${t.count} change${t.count===1?"":"s"}`:"already there"}${t.lowered?` · ${t.lowered} lowered for the target`:""}`}</div></div>
      <span class="btn small">Preview</span></div>`).join("")+
    `<div class="spsub" style="padding:8px 8px 4px;border-top:1px solid var(--line);margin-top:4px;word-break:normal">Estimates come from your own sessions and get closer with each one, most of all after you change upscaling or DLSS 5. Frame generation, DLSS 5 and other look-only settings stay as you set them, and so does the DLSS mode if you picked one.</div>${(P.sessions||[]).length?`<details style="padding:4px 8px 6px"><summary class="spsub" style="cursor:pointer">Sessions used for the estimate (untick to ignore one)</summary>${P.sessions.map(x=>`<label class="spsub" style="display:flex;gap:6px;align-items:center;margin-top:5px"><input type="checkbox" ${x.ignored||x.capped?"":"checked"} ${x.capped?"disabled":""} onchange="qualIgnore(${x.id})">${esc(fmtT(x.start))} · ${x.fps} real fps${x.capped?" · at the frame rate cap, not used":""}</label>`).join("")}</details>`:""}`;
}
async function qualIgnore(id){await api("/api/quality/ignore",{id});const p=document.getElementById("qualPop");p.style.display="none";qualMenu({stopPropagation(){}})}
async function qualPick(tier){
  document.getElementById("qualPop").style.display="none";
  const P=await api("/api/quality",{tier,values:pending});
  if(!P||!P.ok){toast((P&&P.error)||"Couldn't work it out","bad");return}
  const lab=k=>((S.schema||[]).find(s=>s.key===k)||{}).label||k;
  const keys=Object.keys(P.changes);
  if(!keys.length){dialog({icon:"✅",tone:"ok",title:`Already at ${QNAME[tier]}`,body:"Your settings already match this level.",ok:"OK",cancel:null});return}
  const list=keys.map(k=>{const c=P.changes[k];return `${lab(k)}: ${c.frm} → ${c.to}${c.why&&c.why!==tier+" level"?"  ("+c.why+")":""}`});
  const yes=await dialog({icon:"📊",tone:"ok",title:`${QNAME[tier]} quality: ${keys.length} change${keys.length===1?"":"s"}`,
    body:`${P.est_fps?`Estimated <b>${P.est_lo}–${P.est_hi} real fps</b> (newest session ${P.base_fps})${P.target?`, target ${P.target}`:""}.`:""}<ul>${P.notes.map(n=>`<li>${esc(n)}</li>`).join("")}</ul>They load as unsaved changes. Nothing is written until you click <b>Save</b>, and your file is backed up when you do.`,
    list, ok:"Load these changes", cancel:"Cancel"});
  if(!yes)return;
  for(const k of keys){const v=P.changes[k].to; if(v===saved(k))delete pending[k]; else pending[k]=v}
  if(P.est_fps)api("/api/quality/picked",{tier,est_lo:P.est_lo,est_hi:P.est_hi,values:{...S.values,...pending}});
  onlyChanged=true; go("tune");
  toast(`${QNAME[tier]}: ${keys.length} settings loaded as unsaved changes. Review, then Save.`,"ok",6000);
}
document.addEventListener("click",e=>{const p=document.getElementById("qualPop");if(p&&p.style.display!=="none"&&!p.contains(e.target))p.style.display="none"});
function launcher(){
  const L=S.launcher, rows=Object.entries(L).map(([k,v])=>`<tr><td class="mono">${esc(k)}</td><td class="mono">${esc(JSON.stringify(v))}</td></tr>`).join("");
  const env=Object.entries(S.env).map(([k,v])=>`<tr><td class="mono">${esc(k)}</td><td class="mono">${esc(v)}</td></tr>`).join("");
  const lc=launcherChecks();
  return `<div class="banner info">${IS_VODKA()?`These are the launcher's own options (<span class="mono">${esc(S.launcher_config_path||"launcher-config.json not found")}</span>). They're turned into LARP_* variables when you press Play, and those beat settings.ini. Change them in the launcher. This tool only reads them.`
     :`${esc(RN())} starts from series-x.cmd / series-s.cmd, which read <span class="mono">options.ini</span> (frame cap, stream budget) and then <span class="mono">user.env</span> / <span class="mono">user.ps1</span>. Their LARP_* variables beat settings.ini. Sammich Tuner writes the frame cap into options.ini for you; anything set in user.env shows as "overridden" on the setting.`}</div>
   ${IS_LMB()?nrCard(false):""}
   ${lc.length?`<div class="issues" style="margin-bottom:14px">${lc.map(i=>`<div class="iss ${i.sev}"><span class="sev ${i.sev}">${i.sev}</span>${esc(i.text)}<span class="src">· ${SRC[i.src]}</span></div>`).join("")}</div>`:""}
   <div class="grid2"><div><div class="secthead"><h2>${IS_VODKA()?"Launcher options":IS_LMB()?"Launcher values (lmb.toml)":"options.ini"}</h2></div><table>${rows}</table></div>
   <div><div class="secthead"><h2>${IS_VODKA()?"LARP_* variables in your Windows environment":"LARP_* variables from user.env / user.ps1"}</h2></div>${env?`<table>${env}</table>`:`<div class="empty">None. Good: nothing silently overrides settings.ini.</div>`}
   <div class="secthead" style="margin-top:16px"><h2>Runtimes found</h2></div><table>${Object.entries(S.runtimes).filter(([k])=>k!=="d3d12_mtime").map(([k,v])=>`<tr><td>${k}</td><td>${v?"<span class='sev ok'>present</span>":"<span class='sev caution'>missing</span>"}</td></tr>`).join("")}</table>
   <div class="secthead" style="margin-top:16px"><h2>Which settings.ini</h2></div>
   <table>${S.candidates.map(c=>`<tr><td class="mono" style="font-size:11px">${esc(c.path)}<div class="muted">${esc(c.why)}${c.exists?" · "+fmtT(c.mtime):" · missing"}</div></td><td>${c.path===S.settings_path?"<span class='sev ok'>editing</span>":c.exists?`<button class="btn small" onclick="useSettings('${esc(c.path.replace(/\\/g,"\\\\"))}')">edit this</button>`:""}</td></tr>`).join("")}</table></div></div>`;
}
function shareBar(){ return `<div class="iss info" style="display:flex;align-items:center;gap:10px;margin:8px 0"><span style="flex:1">Crashes or odd results? Sharing a report helps make the tuner better for everyone. You review it first, and nothing personal is included.</span><button class="btn small primary" onclick="shareReport()">📤 Share report</button></div>`; }
function backups(){
  const prof=S.profiles.map(p=>`<tr><td>${esc(p.name)}</td><td class="mono" style="font-size:11px">${esc(Object.entries(p.values).filter(([k,v])=>!isDef(v)).map(([k,v])=>k+"="+v).join(", "))}</td>
    <td><button class="btn small" onclick="loadProfile('${esc(p.name)}')">Load (review before saving)</button> <button class="btn small" onclick="delProfile('${esc(p.name)}')">Delete</button></td></tr>`).join("");
  const bk=S.backups.map(b=>`<tr><td class="mono">${esc(b.name)}</td><td class="mono" style="font-size:11px">${esc(Object.entries(b.values).filter(([k,v])=>!isDef(v)).map(([k,v])=>k+"="+v).join(", "))}</td>
    <td><button class="btn small" onclick="restore('${esc(b.name)}')">Restore</button></td></tr>`).join("");
  return `<div class="card" style="display:flex;align-items:center;gap:10px;margin-bottom:14px"><div style="flex:1"><div class="title">📋 Settings codes</div><div class="desc">Share your current settings as a short code anyone with Sammich Tuner can paste, or load someone else's. You always review before saving.</div></div><button class="btn" onclick="presetCopy()">Copy my settings code</button><button class="btn" onclick="presetPaste()">Paste a code…</button></div>
   <div class="secthead"><h2>Profiles</h2><div class="spacer"></div><input id="pname" placeholder="profile name" style="background:var(--panel);border:1px solid var(--line);border-radius:7px;padding:5px 9px"><button class="btn" onclick="saveProfile()">Save current (incl. unsaved) as profile</button></div>
   ${prof?`<table>${prof}</table>`:`<div class="empty">No profiles yet. Profiles let you flip between e.g. "max quality" and "smooth city".</div>`}
   <div class="secthead" style="margin-top:22px"><h2>Backups</h2><span class="muted">made automatically before every save · ${esc(S.tuner_dir)}</span><div class="spacer"></div><button class="btn small" onclick="resetGraphics()" title="Every graphics setting back to the runner's own default">↺ Reset graphics to default</button> <button class="btn small" onclick="api('/api/open',{target:S.tuner_dir,path:S.settings_path})">Open folder</button></div>
   ${bk?`<table>${bk}</table>`:`<div class="empty">No backups yet.</div>`}
   ${updatesSection()}
   <div class="secthead" style="margin-top:22px"><h2>Shortcut</h2></div>
   <p class="muted">Puts a <b>Sammich Tuner</b> shortcut with the sandwich icon on your desktop and in the Start menu. Right-click it → <b>Pin to taskbar</b> for a one-click sandwich on your taskbar.</p>
   ${(S.shortcuts||{}).desktop||(S.shortcuts||{}).start?`<div class="iss ok" style="margin-bottom:8px">✓ Shortcut already on ${[(S.shortcuts.desktop?"your desktop":""),(S.shortcuts.start?"the Start menu":"")].filter(Boolean).join(" and ")}. Making it again just refreshes it (for example after you move the tuner's folder).</div>`:""}
   <button class="btn" id="shortcutBtn" onclick="makeShortcut()">${(S.shortcuts||{}).desktop?"Make the shortcut again":"Create desktop + Start menu shortcut"}</button>
   <div class="secthead" style="margin-top:22px"><h2>Reset</h2></div>
   <button class="btn" onclick="resetAll()">Set everything to default (as pending changes)</button>`;
}
async function makeShortcut(){
  const b=$("#shortcutBtn"); if(b){b.disabled=true;b.textContent="Making it…";}
  const r=await api("/api/shortcut",{});
  await reload(true);
  if(!r.ok){ await dialog({icon:"⚠️",tone:"danger",title:"Couldn't make the shortcut",body:esc(r.error||"Unknown error"),ok:"OK",cancel:null}); return; }
  await dialog({icon:'<img src="/icon.png" width="30" height="30">',tone:"ok",title:"Shortcut made",
    body:`The sandwich icon is now ${[(r.desktop?"on your <b>desktop</b>":""),(r.start?"in the <b>Start menu</b> (search \"Sammich\")":"")].filter(Boolean).join(" and ")}. It may be hidden behind this window.<ul><li><b>Pin it to the taskbar:</b> right-click the desktop icon → <b>Show more options</b> → <b>Pin to taskbar</b>. Windows only lets you do that yourself.</li><li>Clicking it while the tuner is already open just brings up its window.</li></ul>`,ok:"Got it",cancel:null});
}
function render(){
  chips();navbar();tgtTop();modeTop();
  const m=$("#main"), y=window.scrollY;
  m.innerHTML=view==="tune"?tune():view==="live"?liveView():view==="nvidia"?nvidiaView():view==="driver"?driverView():view==="stable"?stableView():view==="problems"?problems():view==="logs"?logs():view==="launcher"?launcher():backups();
  window.scrollTo(0,y);
  if(q&&view==="tune"){const s=$("#srch");s.focus();s.setSelectionRange(s.value.length,s.value.length)}
}
// ------------------------------------------------------------------ actions
function setv(k,v){if(v===saved(k))delete pending[k];else pending[k]=v;render()}
function discard(){pending={};render()}
function resetAll(){for(const x of S.schema){if(!isDef(saved(x.key)))pending[x.key]="default"}go("tune")}
function lastSaveText(){
  const h=(S.history||[]).filter(x=>x.diff&&Object.keys(x.diff).length).slice(-1)[0];
  if(!h) return "";
  const n=Object.keys(h.diff).length, ago=Math.round((Date.now()/1000-h.time)/60);
  return `Last save: <b>${n} setting${n>1?"s":""}</b> ${ago<1?"just now":ago<90?ago+" min ago":fmtT(h.time)} (${Object.keys(h.diff).slice(0,4).map(esc).join(", ")}${n>4?", …":""}).`;
}
function review(){
  const ks=Object.keys(pending);
  if(!ks.length){
    dialog({icon:"✅",tone:"ok",title:"Nothing to save",body:`Everything on screen is already in settings.ini. ${lastSaveText()}<ul><li>Change a setting on the <b>Tune</b> tab and this button turns into <b>Save N changes</b>.</li><li><b>Auto preset</b>, the <b>Troubleshooter</b> and the <b>NVIDIA</b> tab save on their own; they don't need this button.</li>${S.processes.game?"<li>The game is running: most changes only show up after you restart it.</li>":""}</ul>`,ok:"OK",cancel:null});
    return;
  }
  const newIss=ks.flatMap(k=>issues(k).filter(i=>["bad","risk"].includes(i.sev)).map(i=>({k,i})));
  const restart=ks.filter(k=>/next start/.test(SK()[k]?.effect||""));
  $("#modal").innerHTML=`<div class="modal" onclick="if(event.target===this)closeModal()"><div class="box"><h2 style="margin-top:0">Write ${ks.length} change${ks.length>1?"s":""} to settings.ini?</h2>
   <div class="mono muted" style="font-size:11px;margin-bottom:8px">${esc(S.settings_path)}</div>
   ${ks.map(k=>`<div class="diffline">${k}: <span class="o">${esc(saved(k))}</span> → <span class="n">${esc(pending[k])}</span></div>`).join("")}
   ${restart.length?`<div class="iss info" style="margin-top:10px">Needs a game restart: ${restart.join(", ")}</div>`:""}
   ${newIss.length?`<div style="margin-top:10px">${newIss.map(({k,i})=>`<div class="iss ${i.sev}" style="margin-bottom:4px"><b>${k}</b>: ${esc(i.text)}</div>`).join("")}</div>`:""}
   ${HAS_LAUNCHER()&&S.processes[LEXE()]?`<div class="iss risk" style="margin-top:10px">The launcher is open and may overwrite this file. Close it first, or reopen it after saving.</div>`:""}
   <p class="muted">A backup of the current file is made first. Comments and anything else in the file are kept.</p>
   <div style="display:flex;gap:8px;justify-content:flex-end"><button class="btn" onclick="$('#modal').innerHTML=''">Cancel</button><button class="btn primary" onclick="doSave()">Write it</button></div></div></div>`;
}
async function doSave(){
  const mine={...pending};
  closeModal(); await launcherGuard();
  let r=await api("/api/save",{path:S.settings_path,changes:pending,mtime:S.settings_mtime});
  if(!r.ok&&/changed on disk/.test(r.error||"")){
    // the launcher or F10 menu wrote the file meanwhile: load what it wrote, keep your edits on top, try once more
    await reload(true); for(const [k,v] of Object.entries(mine)) if(v!==saved(k)) pending[k]=v;
    r=await api("/api/save",{path:S.settings_path,changes:pending,mtime:S.settings_mtime});
    if(r.ok) r.retried=true;
  }
  closeModal();
  if(!r.ok){
    await dialog({icon:"⚠️",tone:"danger",title:"Couldn't save",body:esc(r.error||"Unknown error")+"<br><span class='muted'>Your changes are still here, unsaved. Try again, or press Reload first.</span>",ok:"OK",cancel:null});
    render(); return;
  }
  const n=Object.keys(r.diff||mine).length;
  pending={}; await reload(true);
  const sb=$("#saveBtn"); if(sb){sb.classList.remove("flashok"); void sb.offsetWidth; sb.classList.add("flashok");}
  const restart=Object.keys(mine).some(k=>/next start/.test(SK()[k]?.effect||""));
  toast(`✓ Saved ${n} change${n>1?"s":""} to settings.ini${r.retried?" (the launcher had touched the file; your edits were reapplied on top)":""}.`+
        (restart&&S.processes.game?" Restart the game to see them.":restart?" They apply the next time the game starts.":""),"ok",6000);
  await afterChange();
}
async function addNote(k){const t=$("#n_"+k).value.trim();if(!t)return;const v=$("#nv_"+k).value;
  (S.notes[k]=S.notes[k]||[]).push({value:v,text:t,time:Date.now()/1000});await api("/api/notes",{notes:S.notes});render()}
async function delNote(k,i){S.notes[k].splice(i,1);if(!S.notes[k].length)delete S.notes[k];await api("/api/notes",{notes:S.notes});render()}
async function saveProfile(){const n=$("#pname").value.trim();if(!n)return toast("Name it first");
  const vals={};for(const x of S.schema){vals[x.key]=cur(x.key)}await api("/api/profile",{name:n,values:vals});await reload(true);toast("Profile saved")}
async function presetCopy(){
  if(Object.keys(pending).length){toast("Save or discard your unsaved changes first, so the code matches what you're running");return}
  const r=await api("/api/preset/export",{});
  if(!r.ok){toast(r.error);return}
  let copied=false; try{await navigator.clipboard.writeText(r.code);copied=true}catch(e){}
  dialog({icon:"📋",tone:"ok",title:copied?"Settings code copied":"Your settings code",ok:"Done",cancel:null,
    body:`${copied?"It's on your clipboard. ":""}Paste it in Discord, Reddit or anywhere. Anyone with Sammich Tuner can load it with <b>Paste a code…</b>.
    <textarea readonly onclick="this.select()" style="width:100%;height:90px;margin-top:8px;font-family:var(--mono);font-size:11.5px">${esc(r.code)}</textarea>
    <div class="muted" style="font-size:12px;margin-top:6px">Contains your ${r.count} changed setting${r.count>1?"s":""}${r.card?` and your graphics card model (<b>${esc(r.card)}</b>) so people know what it was tuned on`:""}. No names, folders or other PC details.</div>`});
}
async function presetPaste(){
  const code=await dialog({icon:"📥",title:"Load a settings code",body:"Paste a code someone shared (it starts with <b class='mono'>SAMMICH1-</b>). You'll see every change before anything is saved.",input:{placeholder:"SAMMICH1-…"},ok:"Preview",cancel:"Cancel"});
  if(!code)return;
  const r=await api("/api/preset/import",{code});
  if(!r.ok){dialog({icon:"⚠️",tone:"danger",title:"Couldn't read that code",body:esc(r.error),ok:"OK",cancel:null});return}
  if(r.other_runner){dialog({icon:"⚠️",tone:"danger",title:"Made for another runner",body:`This code was made for <b>${esc(r.runner)}</b>, and you're using ${esc(RN())}. Their settings don't match, so it can't be loaded.`,ok:"OK",cancel:null});return}
  const row=c=>`<tr><td>${esc(c.label)}</td><td class="mono">${esc(c.cur)}</td><td class="mono"><b>${esc(c.new)}</b></td></tr>`;
  const from=[r.card&&`tuned on <b>${esc(r.card)}</b>`,r.runner_version&&`${esc(r.runner==="vodka"?"VODKA":r.runner)} ${esc(r.runner_version)}`].filter(Boolean).join(", ");
  const myVer=S.runner_version, vNote=r.runner_version&&myVer&&r.runner_version!==myVer?`<div class="iss info" style="margin-top:8px"><span class="sev info">version</span>Made on ${esc(r.runner_version)}; you're on ${esc(myVer)}. Settings that don't exist in your version are skipped.</div>`:"";
  const gpuNote=r.card&&S.gpu&&S.gpu.vram_mb&&/(\d+) GB$/.test(r.card)&&+r.card.match(/(\d+) GB$/)[1]>Math.round(S.gpu.vram_mb/1024)+2?`<div class="iss caution" style="margin-top:8px"><span class="sev caution">heads up</span>This was tuned on a card with more video memory than yours. If you get stutter or crashes, run <b>Auto preset</b> after a session to bring it back in line.</div>`:"";
  window._pcReset=true;
  const body=`${from?`<div class="muted" style="margin-bottom:6px">From a setup ${from}.</div>`:""}
    ${r.changes.length?`<table style="width:100%"><tr><th>Setting</th><th>Yours now</th><th>From the code</th></tr>${r.changes.map(row).join("")}</table>`:`<div class="muted">It doesn't change anything you have.</div>`}
    ${r.resets.length?`<label style="display:flex;gap:8px;margin-top:10px;align-items:flex-start"><input type="checkbox" checked onchange="window._pcReset=this.checked"><span>Also put my other <b>${r.resets.length}</b> changed setting${r.resets.length>1?"s":""} back to default, to match the code exactly <span class="muted">(${r.resets.slice(0,6).map(c=>esc(c.label)).join(", ")}${r.resets.length>6?"…":""})</span></span></label>`:""}
    ${r.skipped.length?`<details style="margin-top:8px"><summary class="muted">${r.skipped.length} skipped</summary><ul style="margin:4px 0;padding-left:18px;font-size:12.5px">${r.skipped.map(s=>`<li>${esc(s.label||s.key)} = ${esc(s.value)}: ${esc(s.why)}</li>`).join("")}</ul></details>`:""}
    ${vNote}${gpuNote}
    <div class="muted" style="font-size:12px;margin-top:8px">These load as <b>unsaved changes</b> on the Tune tab. Look them over, then press <b>Save changes</b>.${r.same?` ${r.same} setting${r.same>1?"s":""} already match.`:""}</div>`;
  if(!r.changes.length&&!r.resets.length){dialog({icon:"✅",tone:"ok",title:"Already the same",body,ok:"OK",cancel:null});return}
  const go_=await dialog({icon:"📥",title:`Load ${r.changes.length} setting${r.changes.length===1?"":"s"} from this code?`,body,ok:"Load as unsaved changes",cancel:"Cancel"});
  if(!go_)return;
  const keepResets=r.resets.length&&window._pcReset;
  for(const c of r.changes){if(c.new===saved(c.key))delete pending[c.key];else pending[c.key]=c.new}
  if(keepResets)for(const c of r.resets){pending[c.key]="default"}
  q="";autoJust=null;onlyChanged=true;go("tune");
  toast("Loaded as unsaved changes. Review them, then Save.");
}
function loadProfile(n){const p=S.profiles.find(p=>p.name===n);for(const [k,v] of Object.entries(p.values)){if(SK()[k]){if(v===saved(k))delete pending[k];else pending[k]=v}}toast("Loaded as unsaved changes: review, then Save");go("tune")}
async function delProfile(n){if(!await dialog({icon:"🗑️",tone:"danger",title:"Delete this profile?",body:`<b>${esc(n)}</b> will be removed. Your game settings aren't touched.`,ok:"Delete",danger:true}))return;await api("/api/profile",{name:n,delete:true});await reload(true)}

// every graphics setting back to the runner's default; personal settings (controls, display, HDR, frame cap) stay
function resetEligible(x){
  if(x.key==="frame_rate"||x.key==="resolution")return false;
  if(IS_LMB())return x.scope==="quality"&&!x.launcher_only;
  return !["Controller","Display"].includes(x.cat);
}
async function resetGraphics(){
  const list=(S.schema||[]).filter(x=>resetEligible(x)&&!isDef(pending[x.key]??saved(x.key)));
  if(!list.length){dialog({icon:"✅",tone:"ok",title:"Already at defaults",body:"Every graphics setting is already on the game's default.",ok:"OK",cancel:null});return}
  const yes=await dialog({icon:"↺",tone:"warn",title:`Reset ${list.length} graphics setting${list.length===1?"":"s"} to default?`,
    body:`They go back to ${esc(RN())}'s own defaults. You'll see them as unsaved changes first; nothing changes until you click <b>Save</b>, and your current file is backed up when you do.<ul><li><b>Kept as they are:</b> controls, display and HDR, the HUD, and your frame rate cap.</li>${IS_LMB()?"<li>Larp More Better's launcher-only options (console, memory mode, VRAM cap) aren't touched either.</li>":""}</ul>`,
    ok:"Load the reset",cancel:"Cancel"});
  if(!yes)return;
  for(const x of list){if(saved(x.key)==="default"||isDef(saved(x.key)))delete pending[x.key];else pending[x.key]="default"}
  q="";onlyChanged=true;go("tune");
  toast(`${list.length} settings set back to default as unsaved changes. Review, then Save.`,"ok",6000);
}
async function restore(n){if(!await dialog({icon:"⏪",tone:"warn",title:"Restore this backup?",body:`Your settings file gets replaced with <b>${esc(n)}</b>.<ul><li>Your current file is backed up first, so you can undo this.</li><li>Restart the game if it's running.</li></ul>`,ok:"Restore backup"}))return;
  const r=await api("/api/restore",{path:S.settings_path,name:n});toast(r.ok?"Restored":r.error);pending={};await reload(true)}
async function useSettings(p){await api("/api/use-settings",{path:p});pending={};await reload(true);toast("Now editing "+p)}
async function reload(quiet){
  const r=await fetch("/api/state?t="+TOKEN);const j=await r.json();
  if(j.error){$("#main").innerHTML=`<div class="banner">Error reading your files: ${esc(j.error)}<pre class="mono">${esc(j.trace)}</pre></div>`;return}
  S=j;for(const k of Object.keys(pending)) if(pending[k]===saved(k)) delete pending[k];
  render();if(!quiet)toast("Reloaded");
  if(S.ui&&!S.ui.tutorial_seen&&!window._welcomed){window._welcomed=true;setTimeout(welcome,400)}
  else if(S.ui&&!window._welcomed){window._welcomed=true;setTimeout(whatsNew,500)}
  if(!window._updChecked&&S.app_update&&S.app_update.configured&&S.app_update.auto&&(!S.app_update.checked||Date.now()/1000-S.app_update.checked>20*3600)){window._updChecked=true;setTimeout(()=>checkUpdate(true),3000)}
}

// ------------------------------------------------------------------ auto preset
let autoUntested=null, autoMode=null, autoRemax=false, autoIgnore=new Set(), autoReapply=null, autoExtra=null;
function closeModal(){$("#modal").innerHTML=""}
document.addEventListener("keydown",e=>{if(e.key!=="Escape")return; if($("#modal2").innerHTML)closeSetup(); else if($("#modal").innerHTML)closeModal()});
const KIND={restore:["ok","put back"],max:["caution","max preset"],initial:["info","hardware preset"],up:["ok","try higher"],revert:["bad","back to safe"],perf:["caution","ease load"]};
const VERD={good:["ok","Your last session(s) ran well"],bad:["bad","Your last session(s) had problems"],slow:["caution","Your last session(s) ran below the cap"],short:["none","Sessions too short to judge"],none:["none","No new play session to judge"]};
async function autoPlan(){
  if(Object.keys(pending).length){toast("Save or discard your unsaved changes first");return}
  $("#modal").innerHTML=`<div class="modal"><div class="box"><h2 style="margin-top:0">Auto preset</h2><p class="muted">Scanning your hardware and reading your play sessions…</p></div></div>`;
  const pl=await api("/api/auto/plan",{include_untested:autoUntested,mode:autoMode,remax:autoRemax,ignore:[...autoIgnore],reapply:autoReapply,include_extra:autoExtra});
  if(pl.ok===false){$("#modal").innerHTML=`<div class="modal" onclick="if(event.target===this)closeModal()"><div class="box"><h2 style="margin-top:0">Auto preset failed</h2><div class="iss bad">${esc(pl.error)}</div>${pl.trace?`<pre class="mono" style="white-space:pre-wrap;font-size:11px;color:var(--mute)">${esc(pl.trace)}</pre>`:""}<p class="muted">Send me a screenshot of this.</p><div style="text-align:right"><button class="btn" onclick="$('#modal').innerHTML=''">Close</button></div></div></div>`;return}
  autoUntested=pl.include_untested; autoMode=pl.mode; autoExtra=pl.include_extra; lastPlan=pl; window._lastRevisit=pl.revisit.map(r=>r.id);
  const h=pl.hardware,g=h.gpu, ch=Object.entries(pl.changes), v=VERD[pl.verdict]||["none",pl.verdict];
  const ses=pl.sessions.slice(-4).reverse().map(e=>`<tr><td>${fmtT(e.start)}<div class="muted">${fmtD(e.duration_s)}</div></td><td><span class="sev ${({good:"ok",crash:"bad",vram:"bad",stream:"risk",stutter:"risk",slow:"caution",short:"none"})[e.kind]}">${KIND_NAME[e.kind]||e.kind}</span>${fixBtn(e.kind)}</td>
     <td>${e.reasons.map(esc).join("<br>")}<div class="muted">${e.fps_median!=null?`fps ${e.fps_median.toFixed(0)} median / ${e.fps_low?.toFixed(0)} low · `:""}${e.vram_pct!=null?`VRAM ${e.vram_pct}% · `:""}${e.hitches_per_min_warm!=null?`${e.hitches_per_min_warm} GPU hitches/min`:""}</div></td></tr>`).join("");
  const learned=Object.entries(pl.learned).map(([k,x])=>`<tr><td class="mono">${k}</td><td class="mono">${esc(x.safe)}</td><td class="mono">${x.ceiling?esc(x.ceiling):"–"}</td><td class="mono" style="font-size:11px">${x.verified.map(esc).join(", ")||"–"}</td><td style="font-size:12px">${x.bad.slice(-2).map(b=>`${esc(b.value)} (${b.reason}, ${new Date(b.time*1000).toLocaleDateString()})`).join("<br>")||"–"}</td></tr>`).join("");
  $("#modal").innerHTML=`<div class="modal" onclick="if(event.target===this)closeModal()"><div class="box" style="max-width:900px">
   <h2 style="margin-top:0">Auto preset ${pl.steps?`<span class="muted" style="font-size:13px;font-weight:400">· step ${pl.steps+1}</span>`:`<span class="muted" style="font-size:13px;font-weight:400">· first run</span>`}</h2>
   <div class="chips" style="margin-bottom:10px">
    <span class="chip">GPU <b>${esc(g.name||"?")}</b>${g.vram_mb?` · <b>${Math.round(g.vram_mb/1024)} GB</b>`:""}</span>
    <span class="chip">CPU <b>${esc(h.cpu||"?")}</b>${h.cores?` · ${h.cores}C/${h.threads}T`:""}</span>
    ${h.ram_gb?`<span class="chip">RAM <b>${h.ram_gb} GB</b></span>`:""}
    <span class="chip">Display <b>${h.refresh_hz?h.refresh_hz+" Hz":"refresh unknown"}</b></span>
    ${outRes()?`<span class="chip">Output <b>${outRes().join("×")}</b></span>`:""}</div>
   <div class="appr">
    <div class="ac ${pl.mode==="climb"?"on":""}" onclick="openSetup('climb')"><div class="t">🪜 Recommended, climb up</div>
      <div class="d">Starts from a safe pick for your hardware, then raises one setting after each good session. Slow and steady: if something breaks, it knows exactly which setting did it.</div>
      <div class="go">${pl.mode==="climb"?"In use · change options →":"Choose this →"}</div></div>
    <div class="ac ${pl.mode==="max"?"on":""}" onclick="openSetup('max')"><div class="t">🚀 Start at max, scale back</div>
      <div class="d">Sets everything as high as your hardware might handle, then lowers whatever causes trouble after each session. Fast to the top, but a bad session can need 2–3 tries to pin down.</div>
      <div class="go">${pl.mode==="max"?"In use · change options →":"Choose this →"}</div></div>
   </div>
   <div class="setupsum"><span class="muted">Current setup:</span>
     <span class="pill on">${pl.mode==="max"?"Start at max":"Climb up"}</span>
     ${pl.mode==="max"&&autoRemax&&pl.steps?`<span class="pill on">jumping to max now</span>`:""}
     <span class="pill ${pl.include_untested?"on":""}">Untested settings: ${pl.include_untested?"on":"off"}</span>
     ${pl.target_fps?`<span class="pill on">🎯 Target: ${pl.target_fps} real fps</span>`:""}
     <span class="pill ${pl.include_extra?"on":""}">Extra graphics: ${pl.include_extra?"on":"off"}</span>
     <span class="muted">· Auto manages ${pl.managed_count} settings</span>
     <button class="btn small" style="margin-left:auto" onclick="openSetup('${pl.mode}')">Change options</button></div>
   <div class="iss ${v[0]}" style="margin-bottom:8px"><span class="sev ${v[0]}">${pl.verdict}</span>${v[1]}</div>
   ${ses?`<table style="margin-bottom:12px"><tr><th>Session</th><th>Result</th><th>Why</th></tr>${ses}</table>`:""}
   ${pl.notes.map(n=>`<div class="iss info" style="margin-bottom:4px">${esc(n)}</div>`).join("")}
   ${pl.revisit.length?`<h3 style="margin:14px 0 6px">Second look at earlier decisions</h3>
    <div class="muted" style="font-size:12px;margin-bottom:6px">These settings were lowered because a session was called "slow" under the old rule (below your cap). Those sessions ran at 30+ real fps, which counts as running well, so Auto offers to put them back. Untick any you'd rather keep lowered.</div>
    ${pl.revisit.map(r=>`<label class="iss ok" style="display:flex;gap:10px;margin-bottom:4px;cursor:pointer"><input type="checkbox" ${pl.reapply.includes(r.id)?"checked":""} onchange="toggleReapply('${r.id}',this.checked)">
      <span><b class="mono">${r.key}</b>: now ${esc(r.to)} → put back <b>${esc(r.frm)}</b> <span class="muted">· lowered ${fmtT(r.when)} after a ${r.fps.toFixed(0)} fps session</span></span></label>`).join("")}`:""}
   <h3 style="margin:14px 0 6px">Proposed changes</h3>
   ${ch.length?ch.map(([k,c])=>`<div class="iss ${KIND[c.kind][0]}" style="margin-bottom:4px;display:flex;gap:10px;align-items:flex-start"><div style="flex:1"><span class="sev ${KIND[c.kind][0]}">${KIND[c.kind][1]}</span><b class="mono">${k}</b>: ${esc(c.frm)} → <b>${esc(c.to)}</b> <span class="muted">· ${esc(c.why)}</span></div>
       <label class="tog" style="white-space:nowrap" title="Keep my current value; Auto tries other settings instead and won't touch this one again until you unlock it"><input type="checkbox" onchange="autoIgnore.add('${k}');autoPlan()">Ignore</label></div>`).join("")
     :`<div class="empty" style="padding:8px">No changes this time.</div>`}
   ${pl.locked.length?`<div class="iss info" style="margin-top:8px"><span class="sev info">kept</span>Auto won't change these, at your request: ${pl.locked.map(k=>`<b class="mono">${k}</b> <a href="#" style="color:var(--acc)" onclick="unlockAuto('${k}');return false">${autoIgnore.has(k)?"undo":"unlock"}</a>`).join(" · ")}${[...autoIgnore].length?`<div class="muted" style="font-size:12px;margin-top:3px">The changes listed above were recalculated without them. Ignored settings are remembered once you press Apply.</div>`:""}</div>`:""}
   ${pl.include_extra?`<div class="iss risk" style="margin:10px 0"><span class="sev risk">extra graphics on</span>These can cause stutter, streaming hitches, glitches or crashes, and Auto may not be able to tell which one did it. <b>Restore stable</b> or your hard save always gets you back.</div>`:""}
   <div class="muted" style="font-size:12px;margin:8px 0">Left to you, never changed by Auto: taste and display options (motion blur, vignette, HUD, gamma, window mode, first person), engine internals, and anything the runner found does nothing.</div>
   <details class="more"><summary>What Auto has learned per setting</summary>
    ${learned?`<table><tr><th>Setting</th><th>Last safe</th><th>Won't go above</th><th>Ran fine with</th><th>Caused trouble</th></tr>${learned}</table>`:`<div class="muted">Nothing yet.</div>`}
    <p class="muted" style="font-size:12px">How it works (both approaches): each click judges the sessions played since the last click (5+ min each, from the launcher log: fps every 5 s, VRAM every 30 s, GPU-bound hitches, crashes). Good → those values are marked safe and <b>one</b> setting goes up a step. Crash, VRAM or stutter → whatever went above its last safe value goes back down and gets a ceiling. Under 30 real fps (the stable line for these runners, 60 shown with 2x frame gen) → one step down (two when starting from max). Anywhere above 30 counts as running well. Starting from max, a problem scales back the 2–3 most likely culprits one step instead of reverting them. Shader-compile hitches are ignored.</p>
    <button class="btn small" onclick="dialog({icon:'🧹',tone:'warn',title:'Forget what Auto learned?',body:'Auto starts over: safe values, limits and kept settings are cleared. Your game settings stay as they are.<ul><li>A backup of what it learned is kept.</li></ul>',ok:'Forget it'}).then(y=>y&&api('/api/auto/forget',{}).then(()=>autoPlan()))">Forget what Auto learned</button></details>
   ${HAS_LAUNCHER()&&S.processes[LEXE()]?`<div class="iss risk" style="margin-top:10px">The launcher is open and may overwrite settings.ini. Close it, or reopen it after applying.</div>`:""}
   ${S.processes.game?`<div class="iss caution" style="margin-top:10px">The game is running. It reads these settings when it starts, so its F10 menu keeps showing the old values until you restart it. Changing something in F10 before then can write the old values back.</div>`:""}
   <div style="display:flex;gap:8px;justify-content:flex-end;margin-top:14px"><button class="btn" onclick="$('#modal').innerHTML=''">Cancel</button>
   <button class="btn primary" onclick="autoApply()">${ch.length?`Apply ${ch.length} change${ch.length>1?"s":""}`:(["good","bad","slow"].includes(pl.verdict)?"Record result":"OK")}</button></div></div></div>`;
}
function toggleReapply(id,on){
  const all=(window._lastRevisit||[]); 
  if(autoReapply===null) autoReapply=all.slice();
  autoReapply=autoReapply.filter(x=>x!==id); if(on) autoReapply.push(id);
  autoPlan();
}
async function unlockAuto(k){
  if(autoIgnore.has(k)) autoIgnore.delete(k); else await api("/api/auto/unlock",{key:k});
  autoPlan();
}
async function autoApply(){
  $("#modal").innerHTML=""; await launcherGuard();
  const r=await api("/api/auto/apply",{include_untested:autoUntested,mode:autoMode,remax:autoRemax,ignore:[...autoIgnore],reapply:autoReapply,include_extra:autoExtra});
  autoRemax=false; autoIgnore=new Set(); autoReapply=null;
  $("#modal").innerHTML="";
  if(!r.ok){toast(r.error||"Failed");return}
  const n=Object.keys(r.changes||{}).length;
  toast(n?`Applied ${n} change${n>1?"s":""}.${S.processes.game?" Restart the game to see them (and in its F10 menu).":""} Play 5+ minutes, then press Auto preset again.`:"Recorded. Play, then press Auto preset again.");
  await reload(true);
  if(n){autoJust=Object.keys(r.changes); q=""; view="tune"; render(); window.scrollTo(0,0)}
  await afterChange();
}


// ------------------------------------------------------------------ live session
let L=null, lastEnded=null;
function spark(series,cap){
  if(!series||series.length<2) return `<div class="muted" style="padding:30px;text-align:center">Waiting for frame data… (the runner logs fps every 5 s)</div>`;
  const W=1300,H=150,t0=series[0][0],t1=series[series.length-1][0]||1, mx=Math.max(cap*1.15,...series.map(p=>p[1]));
  const x=t=>((t-t0)/Math.max(1,t1-t0))*W, y=f=>H-(f/mx)*H;
  const pts=series.map(p=>`${x(p[0]).toFixed(1)},${y(p[1]).toFixed(1)}`).join(" ");
  return `<svg viewBox="0 0 ${W} ${H+18}" preserveAspectRatio="xMinYMid meet" style="width:100%;height:170px">
   <line x1="0" x2="${W}" y1="${y(cap)}" y2="${y(cap)}" stroke="var(--acc)" stroke-dasharray="4 4" opacity=".7"/>
   <text x="${W-4}" y="${y(cap)-4}" fill="var(--acc)" font-size="11" text-anchor="end">cap ${cap}</text>
   <line x1="0" x2="${W}" y1="${y(30)}" y2="${y(30)}" stroke="var(--ok)" stroke-dasharray="2 6" opacity=".6"/>
   ${cap!==30?`<text x="${W-4}" y="${y(30)-4}" fill="var(--ok)" font-size="11" text-anchor="end">stable 30</text>`:""}
   <polyline points="${pts}" fill="none" stroke="var(--info)" stroke-width="2"/>
   <text x="0" y="${H+14}" fill="var(--mute)" font-size="11">${Math.round(t0/60)} min</text>
   <text x="${W}" y="${H+14}" fill="var(--mute)" font-size="11" text-anchor="end">${Math.round(t1/60)} min</text></svg>`;
}
const mmss=s=>s==null?"–":`${Math.floor(s/60)}:${String(Math.floor(s%60)).padStart(2,"0")}`;
function vramNote(){
  const card=S.gpu&&!S.gpu.vram_guess?S.gpu.vram_mb:null, bud=L&&L.vram_budget;
  if(!card||!bud) return "";
  const held=card-bud;
  if(held<card*0.15) return "";
  return `<div class="iss info" style="margin-top:8px"><span class="sev info">video memory</span>Your card has <b>${(card/1024).toFixed(0)} GB</b>, but Windows is only letting the game use <b>${(bud/1024).toFixed(1)} GB</b>. About <b>${(held/1024).toFixed(1)} GB</b> is held by other programs and the desktop: browsers, Discord, wallpaper apps, recording/overlay software and extra monitors are the usual ones. Closing them before playing gives the game more room. The tuner judges memory against what the game may use, since that's when it runs out.</div>`;
}
function liveView(){
  if(!L||!L.have) return `<div class="empty">No play session found yet for ${esc(RN())}. Start the game ${IS_VODKA()?"from the VODKA launcher":IS_LMB()?"from larp-launcher.exe":"with series-x.cmd / series-s.cmd"} and this page follows it live.</div>`;
  const vr=L.vram_mb&&L.vram_budget?Math.round(100*L.vram_mb/L.vram_budget):null;
  const st=L.running&&!L.ended?`<span class="sev ok">● live</span>`:`<span class="sev none">${L.ended?"session ended":"game not running"}</span>`;
  const big=(label,val,sub,col)=>`<div class="card" style="margin:0;padding:10px 14px"><div class="muted" style="font-size:12px">${label}</div><div style="font-size:26px;font-weight:700;${col?`color:${col}`:""}">${val}</div><div class="muted" style="font-size:12px">${sub||""}</div></div>`;
  const vcol=vr==null?"":vr>=90?"var(--bad)":vr>=80?"var(--caution)":"var(--ok)";
  const fcol=L.fps_30==null?"":L.fps_30>=30?"var(--ok)":L.fps_30>=27?"var(--caution)":"var(--risk)";
  const prog=Math.min(1,(L.elapsed||0)/L.judged_after);
  const V={good:"ok",crash:"bad",vram:"bad",stream:"risk",stutter:"risk",slow:"caution",short:"none"}[L.verdict]||"none";
  return `<div class="secthead"><h2>Live session</h2>${st}<span class="muted">started ${fmtT(L.start)} · ${mmss(L.elapsed)} played</span></div>
   ${(L.ended||!L.running?[]:L.alerts).map(a=>`<div class="iss ${a.sev}" style="margin-bottom:5px"><span class="sev ${a.sev}">${a.sev==="ok"?"ok":"heads up"}</span>${esc(a.text)}</div>`).join("")}
   ${vramNote()}
   <div style="display:grid;grid-template-columns:repeat(5,1fr);gap:10px;margin:12px 0">
    ${big("FPS (last 30 s)",L.fps_30??"–",`now ${L.fps_now??"–"} · cap ${L.cap}${L.settings.frame_generation&&L.settings.frame_generation!=="off"?` · ×${L.settings.frame_generation[0]} shown`:""}`,fcol)}
    ${big("FPS median / low",`${L.fps_median??"–"} / ${L.fps_low??"–"}`,L.warm?"warming up (first 3 min not counted)":"after warm-up")}
    ${big("Video memory (of what the game may use)",vr!=null?vr+"%":"–",L.vram_mb?`${(L.vram_mb/1024).toFixed(1)} of ${(L.vram_budget/1024).toFixed(1)} GB allowed${S.gpu&&S.gpu.vram_mb?` (card: ${Math.round(S.gpu.vram_mb/1024)} GB)`:""} · peak ${(L.vram_peak/1024).toFixed(1)}`:"",vcol)}
    ${L.hitch_logging?big("GPU hitches",L.gpu_hitches,`${L.gpu_hitches_2min} in last 2 min · worst ${Math.round(L.worst_hitch)} ms`,L.gpu_hitches_2min>=4?"var(--risk)":"")
       :big("GPU busy",L.gpu_busy_now!=null?L.gpu_busy_now+"%":"–",L.gpu_busy!=null?`median ${L.gpu_busy}% · lower = more headroom`:"",L.gpu_busy_now>=95?"var(--caution)":"")}
    ${L.hitch_logging?big("Shader-compile hitches",L.compile_hitches,"not blamed on settings"):big("Hitches","n/a","this runner doesn't log them")}
   </div>
   <div class="card">${spark(L.fps_series,L.cap)}</div>
   <div class="card"><div style="display:flex;justify-content:space-between;align-items:center"><b>${L.ended||!L.running?"Auto calls this session: ":"If the session ended now, Auto would call it: "}<span class="sev ${V}" style="font-size:12px">${KIND_NAME[L.verdict]||L.verdict}</span>${L.ended||!L.running?fixBtn(L.verdict):""}</b>
     <span class="muted" style="font-size:12px">${prog<1?`${mmss(L.judged_after-(L.elapsed||0))} more until it counts`:"long enough to judge"}</span></div>
     <div style="height:6px;background:var(--panel2);border-radius:3px;margin:8px 0"><div style="height:6px;width:${prog*100}%;background:var(--acc);border-radius:3px"></div></div>
     <div class="muted" style="font-size:13px">${L.verdict_reasons.map(esc).join("<br>")}</div></div>
   <div class="grid2"><div class="card"><b>Recent hitches</b>${L.hitch_logging?"":`<div class="muted" style="font-size:12px">${esc(RN())} doesn't log hitches.</div>`}${L.recent_hitches.length?`<table style="margin-top:6px">${L.recent_hitches.slice().reverse().map(h=>`<tr><td class="mono">${mmss(h.t)}</td><td>${Math.round(h.ms)} ms</td><td class="muted">${h.compile?"shader compile":esc(CAUSE[h.cause]||h.cause)}</td></tr>`).join("")}</table>`:`<div class="muted">None.</div>`}
     ${L.events.length?`<div style="margin-top:10px"><b>Errors & warnings</b>${L.events.slice().reverse().map(e=>`<div class="iss ${e.kind==="error"?"bad":"risk"}" style="margin-top:4px"><span class="mono">${mmss(e.t)}</span> ${esc(e.text)}</div>`).join("")}</div>`:""}</div>
    <div class="card"><b>Settings this session is using</b><div class="mono" style="font-size:12px;margin-top:6px">${Object.entries(L.settings).map(([k,v])=>`${esc(k)} = ${esc(v)}`).join("<br>")||"all defaults"}</div>
     ${Object.keys(L.env).length?`<div class="mono" style="font-size:12px;color:var(--risk);margin-top:6px">${Object.entries(L.env).map(([k,e])=>`${k}=${esc(e.value)} (${e.var})`).join("<br>")}</div>`:""}</div></div>`;
}
async function livePoll(){
  const j=await api("/api/live",null,8000); if(j.ok===false) return;
  const wasRunning=L&&L.running; L=j;
  for(const e of (j.ended_events||[])) {lastEnded=e;
    toast(`Session ended${e.exit&&e.exit!=="0"?" (exit "+e.exit+")":""}. Verdict: ${j.verdict}. Press Auto preset to apply what it learned.`);
    reload(true);}
  const lc=$("#livechip");
  if(lc) lc.innerHTML=j.running&&j.have&&!j.ended?`<span class="chip good" style="cursor:pointer;color:var(--ok)" onclick="go('live')">● LIVE ${j.fps_30??"…"} fps${j.vram_mb?` · VRAM ${Math.round(100*j.vram_mb/j.vram_budget)}%`:""}${j.alerts.some(a=>a.sev!=="ok")?' · <span style="color:var(--risk)">!</span>':""}</span>`:"";
  if(view==="live") {const y=window.scrollY;$("#main").innerHTML=liveView();window.scrollTo(0,y)}
  if(!!wasRunning!==!!j.running) navbar();
}
setInterval(livePoll,2000); setTimeout(livePoll,400);
const ping=()=>fetch("/api/ping?t="+TOKEN).catch(()=>{});
setInterval(ping,3000); ping();
// tell the tuner the window is closing (a reload pings again right away, so it stays running)
addEventListener("pagehide",()=>{try{fetch("/api/bye?t="+TOKEN,{keepalive:true})}catch(e){}});
// coming back from the game: catch up at once instead of waiting for the next tick
document.addEventListener("visibilitychange",()=>{if(!document.hidden){ping();livePoll()}});

// ------------------------------------------------------------------ stable snapshots
function snapDiff(s){return Object.entries(s.values).filter(([k,v])=>v!==saved(k)).map(([k,v])=>`${k}: ${saved(k)} → ${v}`)}
function stableView(){
  const list=S.stable||[];
  return `<div class="secthead"><h2>Stable settings</h2><span class="muted">saved automatically from every session that ran well · newest first · keeps ${10}</span></div>
   <div class="banner info">If a change made the game unplayable, or you're done troubleshooting, pick one of these and press <b>Restore</b>. All ${S.schema.length} settings get set back exactly as they were in that session. A backup of the current file is made first. Pin a snapshot so it never drops off the list.</div>
   ${list.length?list.map((s,i)=>{const d=snapDiff(s),m=s.metrics||{},nondef=Object.entries(s.values).filter(([k,v])=>v!=="default");
     return `<div class="card ${i===0?"changed":""}"><div class="row"><div class="l"><span class="title">${s.label?esc(s.label)+" · ":""}${fmtT(s.time)}</span>${i===0&&!s.label?' <span class="tag rebuild">latest stable</span>':""}${s.pinned?' <span class="tag exp">pinned</span>':""}
       <span class="muted" style="margin-left:8px">${s.label?"saved by you, not yet played":`${s.good_sessions} good session${s.good_sessions>1?"s":""}`}</span>
       <div class="desc">${m.minutes==null?"":""}${m.fps_median!=null?`${m.fps_median} fps median (cap ${m.cap}) · `:""}${m.vram_pct!=null?`VRAM ${m.vram_pct}% · `:""}${m.hitches_per_min!=null?`${m.hitches_per_min} GPU hitches/min · `:""}${m.minutes!=null?m.minutes+" min":""}</div>
       <details class="more"><summary>${nondef.length} non-default settings</summary><div class="mono" style="font-size:12px">${nondef.map(([k,v])=>`${esc(k)} = ${esc(v)}`).join("<br>")||"all defaults"}</div></details>
       <div class="prev">${d.length?`Restoring changes ${d.length}: ${esc(d.slice(0,6).join(" · "))}${d.length>6?" …":""}`:"This is exactly what you have now."}</div></div>
       <div style="display:flex;flex-direction:column;gap:6px"><button class="btn ${d.length?"primary":""}" ${d.length?"":"disabled"} onclick="restoreStable(${s.id})">Restore</button>
       <button class="btn small" onclick="pinStable(${s.id},${!s.pinned})">${s.pinned?"Unpin":"Pin"}</button></div></div></div>`}).join("")
   :`<div class="empty">None yet. Play a session of 5+ minutes that runs well and it shows up here.</div>`}`;
}
function safeMenu(){go("stable")}
async function restoreStable(id){
  const s=S.stable.find(x=>x.id===id), d=snapDiff(s);
  if(HAS_LAUNCHER()&&S.processes[LEXE()]&&!await dialog({icon:"⚠️",tone:"warn",title:"The launcher is open",body:"The VODKA launcher may write over settings.ini. Close it first, or reopen it after restoring.",ok:"Restore anyway"}))return;
  if(!await dialog({icon:"⏪",tone:"ok",title:`Restore ${s.label?esc(s.label):"these stable settings"}?`,
     body:`From <b>${fmtT(s.time)}</b>. These ${d.length} setting${d.length>1?"s":""} change back:`,list:d,
     ok:"Restore",cancel:"Cancel"}))return;
  const r=await api("/api/stable/restore",{id}); toast(r.ok?`Restored ${r.count} setting${r.count===1?"":"s"}. Restart the game if it's running.`:r.error); pending={}; await reload(true);
}
async function pinStable(id,p){await api("/api/stable/pin",{id,pinned:p});await reload(true)}


// ------------------------------------------------------------------ setup window for the two approaches
let SU=null, lastPlan=null;
function openSetup(mode){
  const pl=lastPlan||{};
  SU={mode, remax: mode==="max" ? (autoMode!=="max" || !!autoRemax) : false,
      unt: !!(autoUntested ?? pl.include_untested), extra: !!(autoExtra ?? pl.include_extra),
      hard: !(autoExtra ?? pl.include_extra), wasExtra: !!(autoExtra ?? pl.include_extra)};
  renderSetup();
}
function sw(on,fn){return `<label class="switch" onclick="event.stopPropagation()"><input type="checkbox" ${on?"checked":""} onchange="${fn}"><span></span></label>`}
function renderSetup(){
  const pl=lastPlan||{}, m=SU.mode, first=!pl.steps;
  const nU=pl.untested_count||70, nX=pl.extra_count||3;
  const jump = m==="max" ? `
   <div class="opt ${SU.remax||first?"on":""}" onclick="${first?"":"SU.remax=!SU.remax;renderSetup()"}">
     ${first?`<span class="risk-b low" style="margin-top:4px">auto</span>`:sw(SU.remax,"SU.remax=this.checked;renderSetup()")}
     <div class="tx"><div class="tt">Jump to max now <span class="risk-b med">medium risk</span></div>
       <div class="dd">${first?"This is your first run, so everything goes to the top right away.":"Puts every setting Auto manages at the top of its scale <b>right now</b>, instead of waiting for the next session."}</div>
       <ul><li>Limits Auto already learned are kept: anything that caused trouble stays capped.</li>
       <li>Leave it off to just keep scaling back from where you are.</li></ul></div></div>` : "";
  $("#modal2").innerHTML=`<div class="modal" onclick="if(event.target===this)closeSetup()"><div class="box setup">
   <h2>${m==="max"?"🚀 Start at max, scale back":"🪜 Recommended, climb up"}</h2>
   <p class="lead">${m==="max"
     ? "Auto sets things as high as your hardware might handle. After each play session (5+ minutes) it reads the log and lowers the likely culprits of any crash, video-memory overflow, stutter or drop under 30 fps. Whatever ran well is OK'd and kept."
     : "Auto starts from a safe pick for your hardware and raises <b>one</b> setting after each good play session (5+ minutes). If a session goes badly, that one setting goes back to its last safe value and won't be tried again."}</p>
   ${jump}
   <div class="opt ${SU.unt?"on":""}" onclick="SU.unt=!SU.unt;renderSetup()">
     ${sw(SU.unt,"SU.unt=this.checked;renderSetup()")}
     <div class="tx"><div class="tt">Include untested settings <span class="risk-b med">medium risk</span> <span class="muted" style="font-weight:400;font-size:12px">${nU} settings</span></div>
       <div class="dd">Most of the game's quality options: shadows, global illumination, lighting, reflections, ray tracing, water, fog, particles, trees and draw distances. The runner reads them, but nobody has checked what each one does on PC.</div>
       <ul><li>Without this, Auto only has a handful of settings to work with (frame cap, upscaler, textures, draw distance).</li>
       <li>A few may do nothing or look odd. Ones that crash get found and scaled back.</li></ul></div></div>
   <div class="opt ${SU.extra?"on":""}" onclick="SU.extra=!SU.extra;renderSetup()">
     ${sw(SU.extra,"SU.extra=this.checked;renderSetup()")}
     <div class="tx"><div class="tt">Extra graphics <span class="risk-b high">higher risk</span> <span class="muted" style="font-weight:400;font-size:12px">${nX} settings + no distance caps</span></div>
       <div class="dd">Goes past the safe limits: detail and texture distances with no 2x cap (4x and beyond), map multisampling, and faster texture sharpening.</div>
       <ul><li>Can cause stutter, streaming hitches, lower fps in the city, glitches or crashes.</li>
       <li>Many settings move at once, so Auto may not be able to tell which one caused a problem.</li></ul>
       ${SU.extra&&!SU.wasExtra?`<div class="sub" onclick="event.stopPropagation()">${sw(SU.hard,"SU.hard=this.checked")}<div><b>Make a hard save first</b> (recommended)<br><span class="muted">Saves your current settings exactly as they are and pins them in Stable settings, so one click always gets you back.</span></div></div>`:""}
     </div></div>
   <div style="display:flex;gap:8px;justify-content:flex-end;margin-top:14px">
     <button class="btn" onclick="closeSetup()">Back</button>
     <button class="btn primary" onclick="confirmSetup()">Show the changes →</button></div>
   <p class="muted" style="font-size:12px;margin:10px 0 0">Nothing is saved yet. Next you'll see every proposed change and can Ignore any of them before pressing Apply.</p>
  </div></div>`;
}
function closeSetup(){$("#modal2").innerHTML="";SU=null}
async function confirmSetup(){
  const s=SU;
  if(s.extra&&!s.wasExtra){
    const go=await dialog({icon:"🛟",tone:s.hard?"warn":"danger",title:s.hard?"Back up first, then go extra":"Extra graphics without a backup?",
      body:`Extra graphics push detail past the safe limits. They can cause <b>stutter, streaming hitches, glitches or crashes</b>, and with many settings moving at once Auto may not be able to tell which one did it.
        ${s.hard?`<ul><li>A <b>hard save</b> of your current settings is made first and pinned in Stable settings.</li><li>If things go wrong, restoring it puts back exactly what you have now.</li></ul>`
                :`<ul><li>You switched the hard save off, so there's no one-click way back to exactly this setup.</li><li>Your last stable settings and automatic backups still work.</li></ul>`}`,
      ok:s.hard?"Make the hard save and continue":"Continue without a backup",cancel:"Go back",danger:!s.hard});
    if(!go) return;
  }
  closeSetup();
  if(s.extra&&!s.wasExtra&&s.hard){
    const r=await api("/api/hardsave",{label:"Hard save before extra graphics"});
    if(r.ok) await dialog({icon:"✅",tone:"ok",title:"Hard save made",body:"Your current settings are saved and pinned at the top of <b>Stable settings</b>. One click on Restore there puts them all back.",ok:"Got it",cancel:null});
    else await dialog({icon:"⚠️",tone:"danger",title:"Couldn't make the hard save",body:esc(r.error||"Unknown error")+"<br>Extra graphics weren't turned on.",ok:"OK",cancel:null});
    await reload(true);
    if(!r.ok) return;
  }
  autoMode=s.mode; autoRemax=s.mode==="max"&&s.remax; autoUntested=s.unt; autoExtra=s.extra;
  autoPlan();
}


// ------------------------------------------------------------------ pretty dialogs (instead of the browser's plain ones)
function dialog({icon="💬",tone="",title,body="",list=null,ok="OK",cancel="Cancel",danger=false,input=null}){
  return new Promise(res=>{
    const done=v=>{$("#dlg").innerHTML="";document.removeEventListener("keydown",kd,true);res(v)};
    const kd=e=>{if(e.key==="Escape"){e.stopPropagation();done(input?null:false)} if(e.key==="Enter"&&!(e.target.tagName==="TEXTAREA")){e.stopPropagation();done(input?($("#dlgIn")?.value??""):true)}};
    window._dlgDone=done;
    $("#dlg").innerHTML=`<div class="modal" onclick="if(event.target===this)_dlgDone(${input?"null":"false"})"><div class="box dbox">
      <div class="dh"><div class="ic ${tone}">${icon}</div><h2>${title}</h2></div>
      <div class="db">${body}</div>
      ${list&&list.length?`<div class="dl">${list.map(esc).join("<br>")}</div>`:""}
      ${input?`<input class="din" id="dlgIn" type="${input.secret?"password":"text"}" autocomplete="off" placeholder="${esc(input.placeholder||"")}" value="${esc(input.value||"")}">`:""}
      <div class="df">${cancel?`<button class="btn" onclick="_dlgDone(${input?"null":"false"})">${cancel}</button>`:""}
      <button class="btn ${danger?"danger":"primary"}" onclick="_dlgDone(${input?"$('#dlgIn').value":"true"})">${ok}</button></div></div></div>`;
    document.addEventListener("keydown",kd,true);
    setTimeout(()=>{const i=$("#dlgIn"); if(i)i.focus(); else $("#dlg .df .btn:last-child")?.focus()},30);
  });
}

// ------------------------------------------------------------------ guided tour
const TOUR=[
 {sel:"#runnerSel",t:"Pick your runner",p:"Choose which runner to tune: VODKA, LarpCity and any others found on this PC. Switching scans its settings, logs and crash files automatically. Use \u201cAdd a runner folder\u2026\u201d for one it didn't find."},
 {sel:"#scanBtn",t:"Scan for runners",p:"Looks for runners again, for example after you install, update or move one."},
 {sel:"#chips",t:"Your setup at a glance",p:"Your graphics card and its memory, the resolution the game outputs and renders at, and a \u201cgame running\u201d tag while you play."},
 {sel:"#tab_tune",t:"Tune",p:"Every setting, grouped by category. Pick values from the dropdowns. Each one says what it does, when it takes effect and any known problems. Nothing is written until you press Save changes."},
 {sel:"#tab_live",t:"Live session",p:"Follows the game while you play: fps, video memory and GPU hitches (or how busy the GPU is), with warnings as things happen and what Auto would make of the session so far."},
 {sel:"#tab_problems",t:"Problems",p:"Everything worth a look with your current settings, in one list: settings that won't work with your other choices, known crash paths and likely costs."},
 {sel:"#tab_logs",t:"Sessions & crashes",p:"Every play session from the logs with its fps, hitches and how it ended, plus crash reports explained in plain words."},
 {sel:"#tab_launcher",t:"Launcher options",p:"The runner's own launch options and anything that overrides settings.ini (frame cap, LARP_* variables). Read-only here; change those in the runner itself."},
 {sel:"#tab_nvidia",t:"NVIDIA",p:"NVIDIA driver settings just for this game, like the NVIDIA app's Program settings: anisotropic filtering, texture quality, power mode, a driver frame cap and DLSS model overrides. Includes a one-click Best image quality preset."},
 {sel:"#tab_stable",t:"Stable settings",p:"Settings from sessions that ran well are saved here automatically, along with your hard saves. Restore puts everything back in one click."},
 {sel:"#tab_backups",t:"Backups & profiles",p:"Backups made automatically before every save, your own named profiles, a desktop shortcut maker, and a reset to defaults."},
 {sel:"#notesBtn",t:"What's new",p:"When VODKA updates, the tuner reads its update notes, explains them in plain words and points out settings you might change now, like workarounds the update made unnecessary or caps Auto can lift. A red dot means there's an update you haven't looked at."},
 {sel:"#launchBtn",t:"Open VODKA",p:"Opens the VODKA launcher; press Play there and the tuner watches the session. While the launcher is open this turns into Close VODKA, since the launcher can save over your settings."},
 {sel:"#updBtn",t:"Updates",p:"Checks for a newer Sammich Tuner. When one is out, this turns into an Update button that installs it and keeps all your settings."},
 {sel:"#grpTune",t:"Tune settings",p:"<b>Auto preset</b> picks settings for your hardware and learns from each play session: play a while, close the game, press it again. <b>Restore stable</b> takes you back to settings that ran well."},
 {sel:"#grpFix",t:"Troubleshooter",p:"Saw ghosting, flicker, pop-in, stutter or a crash? Open the <b>Troubleshooter</b>, tick what you noticed, and it changes one likely setting at a time. After your next session it asks if things got better and tries the next idea if not."},
 {sel:"#grpSave",t:"Your changes",p:"Changes you make on the Tune tab wait here until you press <b>Save changes</b>. <b>Discard</b> throws them away, and <b>Reload</b> re-reads the files if you changed something in the game's F10 menu or the launcher."},
 {sel:"#stableBtn",t:"Restore stable",p:"Your quick way back when something breaks or you're done troubleshooting: jumps straight to your stable settings."},
 {sel:"#autoBtn",t:"Auto preset",p:"Scans your hardware, judges your last play sessions from the logs and proposes changes. Choose \u201cclimb up\u201d or \u201cstart at max\u201d. Play 5+ minutes between clicks so it has something to judge."},
 {sel:"#reloadBtn",t:"Reload",p:"Re-reads everything from disk. The tuner also notices on its own when the runner or the game's F10 menu changes the file."},
 {sel:"#saveBtn",t:"Save changes",p:"Writes the changes you picked on the Tune tab. You'll see exactly what changes first, and the file is backed up before anything is written."},
];
const TOUR_TUT=[{sel:"#tabHelp",t:"Help on each tab",p:"The first time you open a tab, a short tour explains it. Click this <b>?</b> to see the current tab's tour again."},
 {sel:"#tutBtn",t:"Need help later?",p:"Click Tutorial any time to take this tour again. That's it, enjoy your sammich! 🥪",last:true}];
let tourSteps=null, ti=0, MAIN_RUN=null, tourAfter=null;
function tourEl(s){ try{ return typeof s.sel==="function"?s.sel():document.querySelector(s.sel) }catch(e){ return null } }
const byHead=t=>()=>[...document.querySelectorAll("#main .secthead")].find(h=>h.textContent.includes(t));
const byText=(css,t)=>()=>[...document.querySelectorAll(css)].find(e=>e.textContent.includes(t));
function startTour(steps,after){
  closeModal(); closeSetup();
  tourSteps=(steps||TOUR).filter(s=>tourEl(s)); ti=0;
  MAIN_RUN=(!steps||steps===TOUR)?tourSteps:null;
  tourAfter=after||null;
  if(!tourSteps.length){ if(after) after(); return; }
  showStep(); window.addEventListener("resize",showStep);
}
function endTour(){ $("#tour").innerHTML=""; window.removeEventListener("resize",showStep);
  const wasMain=tourSteps===MAIN_RUN; tourSteps=null; const after=tourAfter; tourAfter=null;
  if(after) setTimeout(after,250);
  if(wasMain) setTimeout(()=>startTour(TOUR_TUT),250); }
function showStep(){
  if(!tourSteps) return;
  const s=tourSteps[ti], el=tourEl(s); if(!el){ return tourNext(); }
  if(!s.noScroll){ const rr=el.getBoundingClientRect(); if(rr.top<70||rr.bottom>innerHeight-40){ el.scrollIntoView({block:"center"}); } }
  const r=el.getBoundingClientRect(), pad=6, W=340, vw=innerWidth, vh=innerHeight;
  const below = r.bottom+pad+14+190 < vh;
  let left=Math.min(Math.max(12, r.left+r.width/2-W/2), vw-W-12);
  const top = below ? r.bottom+pad+14 : Math.max(12, r.top-pad-14-200);
  const ax=Math.min(Math.max(16, r.left+r.width/2-left-7), W-30);
  const last = ti===tourSteps.length-1, single=tourSteps.length===1;
  $("#tour").innerHTML=`<div class="catch"></div>
   <div class="spot" style="left:${r.left-pad}px;top:${r.top-pad}px;width:${r.width+pad*2}px;height:${r.height+pad*2}px"></div>
   <div class="tip ${below?"":"above"}" id="tourTip" style="left:${left}px;top:${top}px;--ax:${ax}px">
     <div class="st">${single?"Tip":`Step ${ti+1} of ${tourSteps.length}`}</div><h3>${s.t}</h3><p>${s.p}</p>
     <div class="tf"><div class="dots">${single?"":tourSteps.map((_,i)=>`<i class="${i===ti?"on":""}"></i>`).join("")}</div>
       ${!single&&!last?`<button class="btn small" onclick="endTour()">Skip</button>`:""}
       ${ti>0?`<button class="btn small" onclick="ti--;showStep()">Back</button>`:""}
       <button class="btn small primary" onclick="${last?"endTour()":"tourNext()"}">${last?"Close":"Next"}</button></div></div>`;
  if(!below){ const tip=$("#tourTip"); tip.style.top=Math.max(12, r.top-pad-14-tip.offsetHeight)+"px"; }
}
function tourNext(){ ti++; if(ti>=tourSteps.length) return endTour(); showStep(); }
document.addEventListener("keydown",e=>{ if(!tourSteps) return;
  if(e.key==="ArrowRight"||e.key==="Enter"){e.preventDefault(); ti===tourSteps.length-1?endTour():tourNext()}
  if(e.key==="ArrowLeft"&&ti>0){ti--;showStep()} if(e.key==="Escape"){e.stopPropagation();endTour()} },true);

// ------------------------------------------------------------------ "what's new in Sammich Tuner" + per-tab tutorials
const vnum=v=>String(v||"0").split(".").map(Number);
const vcmp=(a,b)=>{const x=vnum(a),y=vnum(b);for(let i=0;i<Math.max(x.length,y.length);i++){const d=(x[i]||0)-(y[i]||0);if(d)return d}return 0};
const FEATURES=[
 {v:"2.5.0",sel:"#tab_nvidia",t:"NVIDIA driver settings",p:"Set driver options just for the game: anisotropic filtering, texture filtering quality, power mode, a driver frame cap, G-SYNC and DLSS model overrides. <b>Best image quality</b> fills in the recommended values, and <b>Back to driver defaults</b> puts back whatever was there before."},
 {v:"2.6.0",sel:"#bugBtn",t:"Troubleshooter",p:"Saw ghosting, flicker, black squares, odd lighting, stutter or a crash? Click here and tick what you noticed. The tuner suggests one setting change per problem, starting with the ones you changed most recently."},
 {v:"2.6.0",sel:"#bugBtn",t:"It follows up after you play",p:"After your next session a badge shows up here and a banner on Tune asks <b>Was it better?</b> Yes keeps the fix. No asks if it got better, worse or stayed the same, undoes what didn't help and offers the next idea."},
 {v:"2.7.0",sel:"#notesBtn",t:"What's new in VODKA",p:"When VODKA updates, this reads its update notes, rewrites them in plain words and points out settings worth changing because of it. A red dot means there's an update you haven't looked at."},
 {v:"2.7.0",sel:"#bugBtn",t:"Clean-up after a fix",p:"When you answer <b>Yes, fixed</b>, the tuner offers to put back the other changes it kept while troubleshooting that problem. The change that fixed it stays."},
 {v:"2.7.3",sel:"#appver",t:"Version number",p:"The tuner's version shows here and in the window title, so you can tell an update loaded."},
 {v:"2.8.0",sel:()=>byText(".chip","CPU")(),t:"CPU and RAM count now",p:"Your CPU and memory show next to the GPU. Auto now tells CPU-side stutter from GPU-side stutter and lowers the right settings, and caps memory-hungry settings on PCs with less RAM."},
 {v:"2.8.1",sel:"#saveBtn",t:"Clearer saving",p:"This button now says <b>✓ All saved</b> when nothing is waiting, flashes when a save goes through, and merges your edits if the launcher changed the file in the meantime."},
 {v:"2.8.2",sel:"#autoBtn",t:"Auto respects your fixes",p:"Settings you lowered to fix a problem in the <b>Troubleshooter</b> become limits. Auto won't raise them back, even in Jump to max."},
 {v:"2.15.2",sel:"#tab_logs",t:"Clearer reports",p:"Session reports now show the FPS cap each session <b>actually ran with</b>, separate from your current settings, and list what caused hitches (CPU, GPU or other) with counts instead of a blank when there's no single cause."},
 {v:"2.15.3",sel:"#tab_logs",t:"Pop-in has its own diagnosis",p:"When VODKA runs short of room for textures, it throws out cached ones and has to load them again: that's the pop-in you see. Sessions like that are now marked <b>crowded textures</b> instead of being blamed on running out of video memory, and Auto lowers draw distance and texture detail for them."},
 {v:"2.19.0",sel:"#tab_driver",t:"AMD and Intel driver settings",p:"On AMD and Intel cards, the NVIDIA tab is replaced by one for your card. AMD's driver can only change settings for every game, so the tuner asks first, switches them in only while VODKA is open, and switches them back afterwards. It always shows your normal settings so you can check. This is experimental."},
 {v:"2.18.0",sel:"#grpFix",t:"Buttons are grouped now",p:"The buttons up top are sorted into <b>Tune settings</b> (Auto preset, Restore stable), <b>Fix problems</b> and <b>Your changes</b> (Reload, Discard, Save). <b>Report a problem</b> is now called the <b>🩺 Troubleshooter</b>: it works the same, testing setting changes for issues you see in game. It doesn't send anything to the developer."},
 {v:"2.17.0",sel:"#tab_tune",t:"AMD and Intel cards",p:"The tuner now works with AMD Radeon and Intel Arc cards. It detects your card automatically, with nothing to set. On those cards it uses FSR or XeSS instead of DLSS, never changes NVIDIA-only settings, and hides the NVIDIA tab. VODKA's Radeon support is still experimental."},
 {v:"2.16.0",sel:"#bugBtn",t:"Ready for VODKA 0.7.2",p:"VODKA 0.7.2 adds experimental DLSS 5 <b>Neural Rendering</b>. It costs fps and video memory, so Auto never turns it on. If you turn it on yourself and something looks off, the <b>Troubleshooter</b> tries turning it off first."},
 {v:"2.15.0",sel:"#bugBtn",t:"Share a report",p:"Found a fix, or hit a crash? <b>📤 Share report</b> (in the Troubleshooter and on Sessions &amp; crashes) puts together your setup and results, lets you read and edit it, then opens a ready-to-submit report on GitHub. No GitHub account? Copy it instead. Nothing personal is included."},
 {v:"2.14.1",sel:"#runnerSel",t:"VODKA first",p:"Sammich Tuner is built around VODKA. Other runners like LarpCity are marked <b>experimental</b>: the tuner can change their settings, but they've only had quick trials."},
 {v:"2.14.0",sel:"#updBtn",t:"Updates up top",p:"<b>Check for updates</b> now lives up here. When a new version is out, it turns into an <b>Update</b> button."},
 {v:"2.13.0",sel:"#tab_backups",t:"Updates",p:"The tuner can now update itself. When a new version is out, a banner shows what's new and an <b>Update</b> button installs it. Your settings and history stay as they are. Check any time under <b>Backups &amp; profiles → Updates</b>."},
 {v:"2.12.0",sel:"#bugBtn",t:"Never change a setting",p:"Love a setting no matter what, like 2x frame generation? Click <b>🚫 Never change this</b> on a suggested fix, or <b>🔓 keep as is</b> on any setting in Tune. The Troubleshooter and Auto preset will work around it."},
 {v:"2.10.0",sel:"#launchBtn",t:"Open and close VODKA",p:"Opens the VODKA launcher so you can press Play, or closes it while you tune so it can't save over your settings. After a save the tuner asks if you'd like to launch VODKA, and before a save it offers to close the launcher if it's open."},
 {v:"2.9.0",sel:"#tabHelp",t:"Tutorials for every tab",p:"The first time you open a tab, a short tour explains what you're looking at. Click <b>?</b> any time to see it again."},
 {v:"2.25.0",sel:"#tab_tune",t:"Controller settings",p:"VODKA 0.7.7 added stick sensitivity and response curves. They're in the new <b>Controller</b> group on Tune. Quadratic makes small moves gentler for finer aiming; a full push still does the full amount. Auto never changes these."},
 {v:"2.26.0",sel:"#tab_tune",t:"VODKA 0.8 settings",p:"New in Display: where the F9 overlay sits, how big the F10 menu is and how see-through both are. The frame cap now goes to 120, and there's a new NIS sharpening filter that works with DLSS or FSR. Auto leaves all of these alone."},
 {v:"2.27.0",sel:"#srch",t:"Video memory estimate",p:"Under the categories, a card shows how much video memory your settings need, using VODKA's own estimate, so the tuner and VODKA's launcher agree. It updates as you change settings, shows your last measured peak, and lists what VODKA would trim if it doesn't fit (click one to apply it). Needs VODKA 0.8.0 or newer."},
 {v:"2.28.0",sel:"#tab_tune",t:"Frame rate cap and frame generation",p:"Since VODKA 0.8, the frame rate cap counts generated frames: a 60 cap with 2x frame generation means 30 real fps. With frame generation on and a 120 Hz+ display, use the <b>120</b> cap for up to 60 real. Auto now does this for you."},
 {v:"2.29.0",sel:"#tab_tune",t:"🎯 Frame rate target",p:"Pick the real fps you want under the categories on the Tune tab. Auto then aims for it instead of the 30 fps stable line, sets the frame rate cap it needs, and the card lists what would help most, including Neural Rendering and native resolution, which Auto leaves to you. Click a suggestion to apply it."},
 {v:"2.30.0",sel:"#runnerSel",t:"Larp More Better",p:"The tuner now supports Larp More Better. Pick it at the top of the window. Its settings come from <b>lmb.toml</b>, the same file its launcher and F10 menu use, and the tuner keeps a history of its sessions, which LMB itself doesn't. Its logs don't include video memory or stutter details, so Auto goes by frame rate and crashes there."},
 {v:"2.31.0",sel:"#tab_launcher",t:"DLSS 5 for Larp More Better",p:"Larp More Better doesn't include the DLSS 5 Neural Rendering file. On RTX 50 cards, the <b>Launcher options</b> tab can install NVIDIA's signed file, copied from VODKA or downloaded from the same source, and checked before it goes in."},
 {v:"2.33.0",sel:"#savesBtn",t:"Find your saves",p:"<b>💾 Saves</b> lists where each runner keeps your game progress, when you last saved, and opens the folder. It can also copy your progress to another launcher, with both sides backed up first."},
 {v:"2.34.0",sel:"#qualBtn",t:"Quality levels and target FPS",p:"<b>📊 Quality</b> sets everything to Low, Medium, High or Ultra, held to what your PC and past sessions can run and fitted to your <b>🎯 Target FPS</b> (real frames, before frame generation). Each level shows an estimated frame rate, and the changes load as unsaved so you can review them first."},
];
const TAB_TOURS={
 tune:[
  {sel:"aside",t:"Categories and search",p:"Settings are grouped by what they affect. The number on each group is how many you've changed; a red dot means something there needs a look. Search finds any setting by name or description."},
  {sel:()=>document.querySelector("#main section .secthead"),t:"The group you're in",p:"The checkboxes on the right narrow the list to settings you've changed, or ones with a warning."},
  {sel:()=>document.querySelector("#main .card"),t:"One setting",p:"Pick a value on the right. Tags show when it takes effect (<i>live</i> or <i>next start</i>) and which launch option can override it. Colored notes warn about known crashes, visual costs or values the runner ignores. Open <i>add your own note</i> to keep notes on what you tried."},
  {sel:"#saveBtn",t:"Then save",p:"Changes here wait until you save. This button shows how many are waiting, and lets you review them before anything is written. The file is backed up first."},
 ],
 live:[
  {sel:byHead("Live session"),t:"Live session",p:"Watches the runner's log while you play: real fps, video memory, and hitches as they happen. It starts fresh each time the game launches."},
  {sel:()=>document.querySelector("#main .card"),t:"The numbers",p:"Real fps is before frame generation (30+ is the stable line). Memory is the card's use against the runner's budget. Warnings pop up here if something drifts into trouble."},
  {sel:byText("#main .card","Auto calls this session"),t:"How Auto will judge it",p:"A live preview of the verdict Auto preset will give this session: good, slow, stutter, video memory or crash. Sessions under 5 minutes count as too short to judge."},
  {sel:byText("#main .card","Recent hitches"),t:"Recent hitches",p:"Each long frame and what it waited on: the CPU preparing the frame, the GPU, memory uploads, or shaders compiling. Shader compiles fade as the cache fills and aren't blamed on settings."},
 ],
 problems:[
  {sel:byHead("Everything worth a look"),t:"Problems",p:"Every warning for your current settings in one list: values that crash, values the runner overrides or ignores, and visual costs. Fix them here instead of hunting through Tune."},
  {sel:"#main table",t:"Work down the list",p:"Most severe first. Click a setting to jump to it on the Tune tab."},
 ],
 logs:[
  {sel:byText("#main button","Share report"),t:"Share a report",p:"Sends your setup and results to the tuner's GitHub page so problems can be fixed for everyone. You read and edit it first, and nothing personal is included."},
  {sel:byHead("Play sessions"),t:"Play sessions",p:"Every launch from the runner's log: how long it ran, real fps, memory and hitches, and the settings it used. This is what Auto preset reads."},
  {sel:byHead("Crashes"),t:"Crashes",p:"Crash reports in plain words, with what usually causes each kind. Crashes from setup problems (pagefile, game files) are marked so they aren't blamed on graphics settings."},
  {sel:byHead("Changes made with this tuner"),t:"Your change history",p:"Every save the tuner made, newest first, with a backup for each so you can undo it from Backups & profiles."},
 ],
 launcher:[
  {sel:byHead("Launcher options"),t:"Launcher options",p:"What the runner's own launcher is set to: resolution, DLSS preset, ray tracing mode and so on. Shown here so the tuner's advice takes them into account. Change them in the launcher itself."},
  {sel:byHead("LARP_"),t:"Launch variables",p:"Windows environment variables starting with LARP_ override settings.ini. If one is set, the matching setting in Tune does nothing, and Tune marks it."},
  {sel:byHead("Which settings.ini"),t:"Which file is being edited",p:"The settings.ini files the tuner found. The one marked in use is the one it edits."},
 ],
 driver:[
  {sel:()=>document.querySelector("#main .banner"),t:"Experimental",p:"These change your AMD or Intel graphics driver directly. They haven't been tested on a real card yet, so check the result in your driver's own app."},
  {sel:()=>document.querySelector("#main .iss.risk")||document.querySelector("#main .iss.info"),t:"How it works",p:"<b>AMD</b> settings apply to every game, so the tuner only switches them in while VODKA is open and switches them back when it closes, and only if you allow it. <b>Intel</b> settings are stored for this game only."},
  {sel:byText("#main button","Recommended for VODKA"),t:"Pick and save",p:"<b>Recommended for VODKA</b> fills in values that suit the runner. <b>Leave as is</b> means the tuner never touches that setting."}],
 nvidia:[
  {sel:byHead("NVIDIA driver"),t:"Driver settings for the game only",p:"These go into the NVIDIA profile for the game's exe, so other games and your global settings aren't touched. If the exe is already in a profile, such as one the runner made, the tuner uses that one."},
  {sel:byText("#main button","Best image quality"),t:"One-click presets",p:"<b>Best image quality</b> fills in the recommended values. <b>Back to driver defaults</b> puts back whatever was in the profile before the tuner changed it."},
  {sel:()=>document.querySelector("#main .card"),t:"Each setting",p:"Notes explain the cost and any catch. For example, driver texture overrides don't always reach DirectX 12 games, so compare a screenshot before and after."},
  {sel:byText("#main button","to NVIDIA driver"),t:"Apply",p:"Writes the changes to the driver. They take effect the next time the game starts."},
 ],
 stable:[
  {sel:byHead("Stable settings"),t:"Stable settings",p:"After sessions that ran well, the tuner snapshots the settings. When tuning goes wrong, roll back to one of these instead of troubleshooting."},
  {sel:()=>document.querySelector("#main .card"),t:"A snapshot",p:"Shows when it was taken, how it ran and what differs from now. <b>Restore</b> writes it back (your current file is backed up first). <b>Pin</b> keeps it from being replaced by newer snapshots."},
 ],
 backups:[
  {sel:byHead("Profiles"),t:"Profiles",p:"Save your current settings under a name (say, \"ultra screenshots\" or \"smooth driving\") and load them later as unsaved changes to review."},
  {sel:byHead("Backups"),t:"Backups",p:"A copy of settings.ini is made before every save. Restore any of them here; the current file is backed up first, so restoring can be undone too."},
  {sel:byHead("Updates"),t:"Updates",p:"Shows if a newer tuner is out, with what's new, and installs it in one click. Updates are only installed if they carry the publisher's signature."},
  {sel:byHead("Shortcut"),t:"Desktop shortcut",p:"Adds a Sammich Tuner shortcut with the sandwich icon to your desktop and Start menu."},
 ],
};
let tabsSeen=null;
function tabTour(force){
  const steps=TAB_TOURS[view]; if(!steps||tourSteps) return;
  if(!tabsSeen) tabsSeen=new Set((S.ui&&S.ui.tabs_seen)||[]);
  if(!force&&tabsSeen.has(view)) return;
  tabsSeen.add(view); api("/api/prefs",{tab_seen:view});
  startTour(steps);
}
function maybeTabTour(){
  if(!S.ui||!S.ui.tutorial_seen||tourSteps||window._whatsnewOpen||$("#dlg").innerHTML||$("#modal").innerHTML||$("#modal2").innerHTML) return;
  if(!tabsSeen) tabsSeen=new Set(S.ui.tabs_seen||[]);
  if(tabsSeen.has(view)) return;
  setTimeout(()=>{ if(!tourSteps&&!$("#dlg").innerHTML&&!$("#modal").innerHTML) tabTour(false) },350);
}
async function whatsNew(){
  const ui=S.ui||{}, test=ui.whatsnew_test;
  const from=(test&&test.from)||ui.last_seen_version||"2.4.0", to=(test&&test.to)||S.app_version;
  const feats=FEATURES.filter(f=>vcmp(f.v,from)>0&&vcmp(f.v,to)<=0);
  const done=()=>{api("/api/prefs",{last_seen_version:S.app_version,clear_whatsnew_test:true}); S.ui.last_seen_version=S.app_version; S.ui.whatsnew_test=null; window._whatsnewOpen=false;};
  if(!feats.length){ if(vcmp(from,S.app_version)!==0||test) done(); return; }
  window._whatsnewOpen=true;
  const titles=[...new Set(feats.map(f=>f.t))];
  const yes=await dialog({icon:'<img src="/icon.png" width="30" height="30">',title:`Sammich Tuner updated to v${esc(to)}`,
    body:`New since v${esc(from)}:<ul>${titles.map(t=>`<li>${esc(t)}</li>`).join("")}</ul>Want a quick look at ${titles.length>1?"them":"it"}?`,ok:"Show me",cancel:"Later"});
  done();
  if(yes) setTimeout(()=>startTour(feats.map(f=>({sel:f.sel,t:"New: "+f.t,p:f.p})),maybeTabTour),150);
  else maybeTabTour();
}


// ------------------------------------------------------------------ open / close the VODKA launcher
function launchBox(){
  const el=$("#launchBox"); if(!el) return;
  if(!HAS_LAUNCHER()){ el.innerHTML=""; return; }
  const P=S.processes||{};
  el.innerHTML=P.game?`<button class="btn" id="launchBtn" disabled title="The game is running">🎮 Game running</button>`
    :P[LEXE()]?`<button class="btn" id="launchBtn" onclick="closeVodka()" title="Close the launcher so it can't write over your settings">✕ Close ${LNAME()}</button>`
    :`<button class="btn" id="launchBtn" onclick="openVodka()" title="Open the launcher, then press Play there">▶ Open ${LNAME()}</button>`;
}
async function procs(){ const p=await api("/api/processes",{}); if(p&&!p.error){ S.processes={...S.processes,...p,game:IS_LMB()?(p["larp.exe"]||p["larp-znver5.exe"]):p["vodka.exe"]}; launchBox(); } return S.processes; }
async function openVodka(quiet){
  const r=await api("/api/runner/launch",{});
  if(!r.ok){ await dialog({icon:"⚠️",tone:"danger",title:`Couldn't open ${LNAME()}`,body:esc(r.error||""),ok:"OK",cancel:null}); return false; }
  toast(`Opening the ${LNAME()} launcher. Press Play there; the tuner watches the session.`,"ok",6000);
  setTimeout(procs,4000); return true;
}
async function closeVodka(){
  const r=await api("/api/runner/close",{});
  if(!r.ok){ await dialog({icon:"⚠️",tone:"warn",title:"Launcher left open",body:esc(r.error||""),ok:"OK",cancel:null}); await procs(); return false; }
  if(r.closed) toast(r.forced?`${LNAME()} launcher closed (it didn't answer, so it was ended).`:`${LNAME()} launcher closed.`,"ok");
  await procs(); return true;
}
let _dontAsk=false;
const dontAskBox=label=>`<label style="display:flex;gap:6px;align-items:center;margin-top:10px;font-size:12.5px;color:var(--mute);cursor:pointer"><input type="checkbox" onchange="_dontAsk=this.checked"> ${label}</label>`;
// before writing settings.ini: the launcher can write its own values over ours
async function launcherGuard(){
  if(!HAS_LAUNCHER()||!(S.ui||{}).close_prompt) return;
  const P=await procs(); if(!P[LEXE()]||P.game) return;
  _dontAsk=false;
  const yes=await dialog({icon:"🍸",tone:"warn",title:`Close the ${LNAME()} launcher first?`,
    body:`The launcher is open, and it can save its own copy of the settings over what you save here. Closing it now keeps your changes safe; the tuner offers to open it again afterwards.${dontAskBox("Don't ask again (I'll handle the launcher myself)")}`,
    ok:"Close it",cancel:"Keep it open"});
  if(_dontAsk){ api("/api/prefs",{close_prompt:false}); S.ui.close_prompt=false; }
  if(yes) await closeVodka();
}
// after a save: offer to start a test session
async function afterChange(){
  if(!HAS_LAUNCHER()||!(S.ui||{}).launch_prompt) return;
  const P=await procs(); if(P.game||P[LEXE()]) return;
  _dontAsk=false;
  const yes=await dialog({icon:"▶️",title:`Would you like to launch ${LNAME()}?`,
    body:`Opens the ${LNAME()} launcher so you can press <b>Play</b> and try these settings. The tuner watches the session and judges it when you're done.${dontAskBox("Don't ask after saving")}`,
    ok:`Open ${LNAME()}`,cancel:"Not now"});
  if(_dontAsk){ api("/api/prefs",{launch_prompt:false}); S.ui.launch_prompt=false; }
  if(yes) await openVodka();
}


// ------------------------------------------------------------------ updates for friends (from the publisher's GitHub)
function updatesSection(){
  const A=S.app_update||{}, P=S.publisher||{};
  const status=A.available?`<div class="iss ok"><span class="sev ok">new</span><b>v${esc(A.latest)}</b> is available (you have v${esc(A.current)}).${A.notes.length?`<ul style="margin:6px 0 0">${A.notes.map(n=>`<li>${esc(n)}</li>`).join("")}</ul>`:""}</div>
       <button class="btn primary" style="margin-top:8px" onclick="installUpdate()">Update to v${esc(A.latest)}</button>`
    :`<p class="muted">You're on <b>v${esc(A.current||S.app_version)}</b>${A.checked&&!A.error?`, the newest as of ${fmtT(A.checked)}`:""}.${A.error?` <span style="color:var(--risk)">Last check failed: ${esc(A.error)}</span>`:""}</p>`;
  return `<div class="secthead" style="margin-top:22px"><h2>Updates</h2></div>
   ${status}
   <div style="display:flex;gap:10px;align-items:center;margin-top:6px"><button class="btn${A.available?"":" primary"}" onclick="checkUpdate(false)">⟳ Check for updates</button>
     ${A.configured?`<label class="muted" style="font-size:12.5px;display:flex;gap:6px;align-items:center"><input type="checkbox" ${A.auto?"checked":""} onchange="api('/api/prefs',{auto_update_check:this.checked})"> Check once a day</label>`:""}</div>
   ${A.configured?`<p class="muted" style="font-size:12px">Updates are only installed if they carry the publisher's signature. Your settings, history and notes stay as they are; the old version is kept in the tuner's data folder.</p>`:""}
   ${P.ready?`<details class="more pubbox" style="margin-top:8px"><summary>Publishing (only shown on your PC)</summary>
     <p>Publishing to <b>github.com/${esc(P.repo)}</b>${P.last?` · last published v${esc(P.last)}`:""} · key ${esc(P.fingerprint)}…</p>
        <label class="muted" style="font-size:12.5px">Release summary, one change per line. Start a line with <b>Added:</b>, <b>Changed:</b> or <b>Fixed:</b> to file it under that heading. Filled in with everything since your last release; edit freely.</label>
        <textarea id="pubNotes" rows="8" style="width:100%;margin:4px 0 8px">${esc(defaultNotes(P.last).join("\n"))}</textarea>
        ${P.has_token?`<button class="btn primary" id="pubGhBtn" onclick="publishGitHub()">Publish v${esc(S.app_version)} to GitHub</button>
            <button class="btn" onclick="setToken()">Replace token</button> <button class="btn" onclick="publishNow()">Manual steps instead</button>`
          :`<button class="btn primary" onclick="publishNow()">Publish v${esc(S.app_version)} (manual upload)</button>
            <button class="btn" onclick="setToken()">🔑 Publish in one click</button>`}
        <button class="btn" onclick="setupPublishing(true)">Change repository</button>

     <p class="muted" style="font-size:12px">Keep this PC's tuner data folder backed up: without the signing key, you can't publish updates that existing copies accept.</p>
   </details>`:""}`;
}
// Release summary: every version adds its lines here. Publish fills the summary from everything since the last published version.
const KIND_NAME={stream:"crowded textures",vram:"out of video memory"};
const CHANGES=[
 {v:"2.14.0",k:"Added",t:"Check for updates button at the top of the window"},
 {v:"2.14.1",k:"Changed",t:"VODKA is the main runner; LarpCity and other runners are marked experimental"},
 {v:"2.15.0",k:"Added",t:"Share report: send your setup and results as a GitHub issue, or copy it if you don't have an account"},
 {v:"2.15.1",k:"Added",t:"Publish button in the header when a new version is ready (publisher only)"},
 {v:"2.15.1",k:"Fixed",t:"Text boxes were white with unreadable text"},
 {v:"2.15.1",k:"Fixed",t:"Tuner failed to start on Python 3.10 and 3.11"},
 {v:"2.15.2",k:"Changed",t:"Reports label current settings separately from past sessions, and show the FPS cap each session actually ran with"},
 {v:"2.15.2",k:"Changed",t:"Hitch causes show counts (CPU, GPU, other) instead of a blank \"Limited by\" when there's no single cause"},
 {v:"2.15.3",k:"Added",t:"New session result: crowded textures (VODKA throwing out and reloading textures, a cause of pop-in). Auto lowers world and texture detail for it"},
 {v:"2.15.3",k:"Fixed",t:"Sessions with lots of pop-in were wrongly blamed on video memory running out"},
 {v:"2.15.4",k:"Added",t:"New problem in the Troubleshooter: shimmering trees and leaves"},
 {v:"2.16.0",k:"Added",t:"Works with VODKA 0.7.2 and 0.7.3: new settings show up, and Auto never turns on the experimental ones (DLSS 5 Neural Rendering, Frame Warp)"},
 {v:"2.16.0",k:"Added",t:"The Troubleshooter tries turning off Neural Rendering and Frame Warp first when they're on"},
 {v:"2.16.0",k:"Added",t:"Reads VODKA 0.7.2's new memory pressure level, so running out of video memory is caught sooner"},
 {v:"2.16.0",k:"Added",t:"Finds VODKA installed in portable mode (logs and settings next to the launcher)"},
 {v:"2.16.0",k:"Fixed",t:"Pop-in sessions now explain the cause correctly (texture memory crowding, not the game's streaming memory)"},
 {v:"2.17.0",k:"Added",t:"AMD Radeon and Intel Arc support: the tuner detects your card from VODKA's log or Windows, with no setup"},
 {v:"2.17.0",k:"Added",t:"AMD and Intel cards get FSR or XeSS frame generation, and Auto never changes NVIDIA-only settings on them"},
 {v:"2.17.0",k:"Added",t:"Radeon tips in the Troubleshooter for car windows (RX 6000) and crashes"},
 {v:"2.17.0",k:"Changed",t:"The NVIDIA tab only shows on NVIDIA cards"},
 {v:"2.17.0",k:"Changed",t:"Ready for VODKA 0.7.3"},
 {v:"2.37.3",k:"Added",t:"VODKA 0.9.2: checked, and the performance overlay is now a setting on the Tune tab. The new DualSense and button remapping options stay in VODKA's own F10 menu"},
 {v:"2.37.3",k:"Fixed",t:"The check for new VODKA versions works again. When VODKA's source can't be reached, it tries the official mirror, then checks the program on your PC"},
 {v:"2.37.3",k:"Fixed",t:"Switching frame gen in the middle of a session is no longer reported as 3x or 4x failing"},
 {v:"2.37.2",k:"Fixed",t:"VODKA: 3x and 4x could still run as 2x, because MFG-Unlocker keeps its own multiplier and it wins over VODKA's. The tuner now spots that and sets it to follow the game"},
 {v:"2.37.1",k:"Fixed",t:"VODKA: picking 3x or 4x frame gen on RTX 20, 30 and 40 cards now offers to turn on Unlock frame generation for you, and a banner shows when it's off and VODKA is really running 2x. Estimates also go by the multiplier that really ran"},
 {v:"2.37.0",k:"Added",t:"Pick your own DLSS mode and frame gen multiplier next to Target FPS. Quality levels, Auto and the target work around your pick, and you're told what a multiplier needs and the most real fps it allows. Tuner picks hands it back"},
 {v:"2.36.0",k:"Added",t:"💾 Saves can copy your progress from one launcher to another. Both sides are backed up and checked first, slots only the other launcher has are kept, and you can undo it from the same menu"},
 {v:"2.36.0",k:"Fixed",t:"Larp More Better and LarpCity: quality levels, target FPS and Auto can now read the settings, full length and Reflex timing of your sessions, so frame rate estimates work there too"},
 {v:"2.35.1",k:"Fixed",t:"Quality levels: the level you pick now comes first. A target FPS can take a setting one step down at most (Ultra to High, never to Low). If that isn't enough, nothing is lowered and it tells you what would get you there"},
 {v:"2.35.0",k:"Fixed",t:"Quality levels: the frame rate estimate was far too high. It guessed CPU or graphics card from a few stutters; it now reads Reflex's own numbers, learns from all your sessions, shows a range, and says so when your target is out of reach and what would get you closer. You can untick sessions it shouldn't use"},
 {v:"2.35.0",k:"Changed",t:"Auto preset and the frame rate target use the same CPU or graphics card reading"},
 {v:"2.34.0",k:"Added",t:"📊 Quality levels (Low, Medium, High, Ultra) next to Auto preset: every graphics setting as high as that level, held to what your hardware and past sessions allow, and fitted to your target FPS, with an estimated frame rate for each. And a 🎯 Target FPS dropdown right in the toolbar (real fps, before frame generation)"},
 {v:"2.33.0",k:"Added",t:"💾 Saves button (top right): a list of every runner's save folder (VODKA, Larp More Better, LarpCity) with when you last saved, and an Open button for each"},
 {v:"2.32.1",k:"Added",t:"VODKA 0.9.1: Raw reflections (sharper reflections cleaned by Ray Reconstruction), with a warning when Ray Reconstruction is off. Auto leaves it to you"},
 {v:"2.32.0",k:"Added",t:"VODKA 0.9.0 settings: Smooth frame pacing, eight DLSS 5 controls (style, strength, detail, local tone, skin detail, auto mask, preset, passes), Texture sharpness, 16x anisotropic filtering, Full-detail reflections and the Colour filter. Auto leaves the look-only ones to you; the frame rate target can suggest dropping extra DLSS 5 passes or full-detail reflections"},
 {v:"2.31.1",k:"Fixed",t:"Larp More Better: DLSS 5 install is now RTX 50 only. LMB accepts only NVIDIA-signed DLSS 5 files, so the RTX 20/30/40 build stopped it from starting. The tuner now finds a refused file and removes it in one click"},
 {v:"2.31.0",k:"Added",t:"Larp More Better: install the DLSS 5 Neural Rendering file it needs (Launcher options tab). It picks the right build for your card, copies it from VODKA when you have it (no download) or downloads VODKA's pinned archive, and checks the fingerprint before installing"},
 {v:"2.30.2",k:"Added",t:"Reset graphics to default (Backups & profiles): every graphics setting back to the runner's own default as unsaved changes you can review; controls, display, HDR, the HUD and your frame rate cap stay"},
 {v:"2.30.2",k:"Fixed",t:"Larp More Better backups didn't show in Backups & profiles (they're .toml files), and some backups were saved with the wrong file type"},
 {v:"2.30.1",k:"Fixed",t:"Larp More Better: Auto changed settings it should never touch (VSync, controller, HDR, HUD and LMB's experimental features). It now only changes what LMB itself calls quality settings, plus the frame rate cap"},
 {v:"2.30.1",k:"Fixed",t:"Auto's max preset could lower texture and detail distances (on Larp More Better far textures went 16 → 2, which looks blurry). It now measures each scale against its own normal value and never lowers a setting you already run higher"},
 {v:"2.30.1",k:"Fixed",t:"Larp More Better counts generated frames against the frame rate cap, like VODKA 0.8: Auto now uses 120 with frame generation, so 2x can reach 60 real fps instead of 30"},
 {v:"2.30.0",k:"Added",t:"Larp More Better support: the tuner finds LMB, reads and writes its lmb.toml (launcher and F10 stay in sync), explains all of its settings, opens and closes its launcher, keeps a history of its sessions, and works with Auto, the Troubleshooter and the frame rate target"},
 {v:"2.29.0",k:"Added",t:"Frame rate target: pick the real fps you want on the Tune tab. Auto tunes toward it (sets the right cap, lowers one setting per session until you get there) and a card lists the changes most likely to close the gap, biggest first, with one-click apply"},
 {v:"2.28.0",k:"Fixed",t:"VODKA 0.8 changed the frame rate cap: with frame generation it now counts generated frames, so a 60 cap with 2x meant only 30 real fps. Auto now uses the 120 cap with frame generation on 120 Hz+ displays, raises it when a session is held by the cap, and no longer calls that session slow"},
 {v:"2.28.0",k:"Added",t:"Live session and the Tune tab say when the frame rate cap, not your PC, is limiting real fps"},
 {v:"2.27.1",k:"Added",t:"Share report includes each session's system RAM (game peak and the PC's lowest free memory), to help track down stutter and crashes on 16 GB PCs"},
 {v:"2.27.1",k:"Added",t:"Warning when a fix you confirmed in the Troubleshooter is no longer in place (changed by hand, a settings code, or frozen by \"keep as is\"), with a one-click way to set it back; Share report lists it too"},
 {v:"2.27.0",k:"Added",t:"Video memory card on the Tune tab using VODKA's own estimate (the same one its launcher shows), updated live as you change settings, with your last measured peak and one-click trims"},
 {v:"2.27.0",k:"Changed",t:"Auto preset checks its first picks against VODKA's video memory estimate and trims in VODKA's order if they wouldn't fit"},
 {v:"2.26.0",k:"Added",t:"Ready for VODKA 0.8.0/0.8.1: F9 overlay position, F10 menu size and overlay opacity on the Tune tab, the 120 fps cap, and the NIS sharpening filter (now with DLSS or FSR)"},
 {v:"2.26.0",k:"Fixed",t:"Graphics card detection from VODKA's log works again (VODKA 0.7.7 changed the line's format)"},
 {v:"2.26.0",k:"Fixed",t:"Session history keeps older sessions when VODKA moves a big launcher.log to launcher.log.1"},
 {v:"2.26.0",k:"Changed",t:"VODKA update check also reads the new overlay settings file"},
 {v:"2.25.0",k:"Added",t:"Ready for VODKA 0.7.7: new Controller group on the Tune tab with left and right stick sensitivity and response curve (Auto never touches them)"},
 {v:"2.25.0",k:"Changed",t:"Works with VODKA 0.7.7 launcher profiles: the tuner edits whichever profile is active"},
 {v:"2.24.0",k:"Added",t:"Troubleshooter fixes have a dropdown: go one or two steps lower instead of straight back to default (the suggestion stays preselected)"},
 {v:"2.23.0",k:"Added",t:"Ready for VODKA 0.7.6: HDR peak brightness, black level, brightness and HUD brightness, and Perf Alerts on the Tune tab (Auto leaves them alone)"},
 {v:"2.23.0",k:"Added",t:"Reads VODKA 0.7.6's own performance advisor: its warnings show in Live session and session results, and a VRAM-full alert from VODKA counts as out of video memory"},
 {v:"2.23.0",k:"Fixed",t:"The VODKA update self-check now understands number-list settings, so new sliders like these get picked up automatically"},
 {v:"2.22.2",k:"Changed",t:"The Troubleshooter waits until you've played a session with a fix before asking whether it helped (you can still answer early if you already checked)"},
 {v:"2.22.1",k:"Fixed",t:"The tuner could close itself a few minutes into a play session, because Windows slows its window down behind a fullscreen game. It now only closes when you close its window, and never on its own while VODKA is open"},
 {v:"2.22.0",k:"Added",t:"Ready for VODKA 0.7.5: new settings Frame Warp reach and Rain Fix, the 25% Neural Rendering resolution, and Frame Warp guidance updated (it now works with DLSS frame generation and installs from Get Runtimes)"},
 {v:"2.22.0",k:"Added",t:"Uses VODKA's new system RAM numbers to flag sessions where your PC ran low on RAM"},
 {v:"2.22.0",k:"Fixed",t:"Real fps was misread when VODKA's 5-second frame count covered 4 or 6 seconds"},
 {v:"2.21.0",k:"Added",t:"Troubleshooter problem: out of video memory. It frees memory one setting at a time, starting with the ones you'd notice least"},
 {v:"2.21.0",k:"Added",t:"Fix this button on sessions the tuner flags (out of video memory, crowded textures, stutter, low fps, crash) that opens the Troubleshooter ready to go"},
 {v:"2.20.1",k:"Fixed",t:"Sessions that used a lot of video memory but never hit the card's budget were wrongly called out of video memory"},
 {v:"2.20.0",k:"Added",t:"VODKA update self-check: when VODKA updates, the tuner compares the new version's settings with its own list, adds new ones (Auto leaves them alone), and checks your first session on it can be read"},
 {v:"2.20.0",k:"Added",t:"Compare two sessions side by side: fps, lows, stutter, video memory and the settings that differed"},
 {v:"2.20.0",k:"Added",t:"Preset codes: copy your settings as a short code, or paste a friend's to load theirs (you review before saving)"},
 {v:"2.19.1",k:"Added",t:"The tuner's code is now in the GitHub repo too, updated with every release, so anyone can read it before downloading"},
 {v:"2.19.0",k:"Added",t:"AMD and Intel driver settings tab (experimental). AMD settings switch in only while VODKA is open and switch back when it closes, with your permission. Intel settings are set for the game only"},
 {v:"2.18.0",k:"Changed",t:"Top buttons are grouped into Tune settings, Fix problems and Your changes"},
 {v:"2.18.0",k:"Changed",t:"Report a problem is renamed the Troubleshooter, so it's clear it tests fixes on your PC rather than reporting a bug"},
 {v:"2.17.1",k:"Fixed",t:"VODKA's newer settings were missing from the Tune tab: Neural Rendering (DLSS 5), its resolution, Reflex 2 Frame Warp, first-person field of view and overlay size"},
];
function defaultNotes(last){
  const c=CHANGES.filter(x=>vcmp(x.v,last||"0")>0&&vcmp(x.v,S.app_version)<=0);
  return ["Added","Changed","Fixed"].flatMap(k=>c.filter(x=>x.k===k).map(x=>`${k}: ${x.t}`));
}
async function checkUpdate(quiet){
  const r=await api("/api/update/check",{}); await reload(true);
  if(r.configured===false){ if(!quiet) toast("This copy can't check for updates. Get the latest version from whoever shared the tuner with you.","bad",6000); return r; }
  if(!quiet){ toast(r.available?`v${r.latest} is available.`:r.error?"Couldn't check: "+r.error:"You're up to date.",r.available?"ok":r.error?"bad":"ok",5000); }
  return r;
}
async function installUpdate(){
  const A=S.app_update||{};
  if(!await dialog({icon:'<img src="/icon.png" width="30" height="30">',title:`Update to v${esc(A.latest)}?`,body:`${A.notes.length?`New in this version:<ul>${A.notes.map(n=>`<li>${esc(n)}</li>`).join("")}</ul>`:""}The tuner downloads it, checks the publisher's signature, then restarts. Your settings and history stay as they are.`,ok:"Update now",cancel:"Later"})) return;
  if(Object.keys(pending).length&&!await dialog({icon:"⚠️",tone:"warn",title:"Unsaved changes",body:"You have unsaved changes on the Tune tab. Updating restarts the tuner and drops them.",ok:"Update anyway",cancel:"Cancel"})) return;
  const r=await api("/api/update/install",{});
  if(!r.ok){ await dialog({icon:"⚠️",tone:"danger",title:"Update not installed",body:esc(r.error||""),ok:"OK",cancel:null}); return; }
  $("#dlg").innerHTML=""; document.body.insertAdjacentHTML("beforeend",`<div class="modal" style="z-index:99"><div class="box" style="max-width:420px;text-align:center"><img src="/icon.png" width="40"><h2>Updating to v${esc(r.version)}…</h2><p class="muted">The new version opens in its own window in a few seconds. This one closes by itself.</p></div></div>`);
  setTimeout(()=>{ try{ window.close() }catch(e){} },6000);
}
async function setupPublishing(change){
  const repo=await dialog({icon:"📦",title:change?"Change repository":"Set up publishing",body:`Type the GitHub repository your friends' tuners will check, as <b>name/repository</b>. Use an account that isn't tied to you, since anyone with the tuner can see this name.`,input:{placeholder:"e.g. sammich-maker/sammich-tuner"},ok:"Save"});
  if(!repo) return;
  const r=await api("/api/publish/setup",{repo}); if(!r.ok){ toast(r.error,"bad",6000); return; }
  await reload(true); toast("Publishing is set up. Your signing key stays on this PC.","ok",5000);
}
async function publishNow(){
  const notes=($("#pubNotes").value||"").split("\n").map(x=>x.trim()).filter(Boolean);
  const r=await api("/api/publish/build",{notes}); if(!r.ok){ toast(r.error,"bad",6000); return; }
  await reload(true);
  await dialog({icon:"📦",tone:"ok",title:`v${esc(r.version)} is ready to publish`,body:`A folder with <b>sammich_tuner.py</b> and <b>manifest.json</b> just opened, and so did your repository's <b>new release</b> page.<ol><li>Drag both files into the release page's attachment box.</li><li>Click <b>Publish release</b>.</li></ol>Friends' tuners pick it up the next time they check. The very first time, send your friends the <b>sammich_tuner.py</b> from that folder (not the one on your desktop): it's the copy that knows where to look.`,ok:"Got it",cancel:null});
}


function updBox(){
  const el=$("#updBox"); if(!el) return;
  const A=S.app_update||{}, P=S.publisher||{};
  if(A.available) el.innerHTML=`<button class="btn primary" id="updBtn" onclick="installUpdate()" title="Install the new version">⬆ Update to v${esc(A.latest)}</button>`;
  else { const fresh=P.ready&&P.last!==S.app_version;
    el.innerHTML=(fresh?`<button class="btn primary" id="pubBtn" onclick="publishFromHeader()" title="Publish this version to your friends">📦 Publish v${esc(S.app_version)}</button> `:"")+
      `<button class="btn" id="updBtn" onclick="checkUpdate(false)" title="Look for a newer Sammich Tuner">⟳ Check for updates</button>`; }
}
async function publishFromHeader(){
  const P=S.publisher||{};
  if(P.last===S.app_version&&!await dialog({icon:"📦",title:`v${esc(S.app_version)} is already published`,body:"Publish it again? This replaces the files on the existing release, for example to fix the zip.",ok:"Publish again",cancel:"Cancel"})) return;
  view="backups"; render(); window.scrollTo(0,document.body.scrollHeight);
  const d=document.querySelector("details.pubbox"); if(d) d.open=true;
  if(P.has_token){ await publishGitHub(); }
}
async function setToken(){
  const t=await dialog({icon:"🔑",title:"Let the tuner publish to GitHub",body:`Create a token on GitHub that can only touch this one repository:<ol><li>GitHub → your picture → <b>Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token</b>.</li><li>Name it "Sammich Tuner", pick an expiration, and under <b>Repository access</b> choose <b>Only select repositories → ${esc((S.publisher||{}).repo||"")}</b>.</li><li>Under <b>Permissions → Repository permissions</b>, set <b>Contents</b> to <b>Read and write</b>. Nothing else.</li><li>Generate, copy it, and paste it here.</li></ol><span class="muted">It's saved only on this PC, next to your signing key, and is only ever sent to GitHub.</span>`,input:{placeholder:"github_pat_…",secret:true},ok:"Save token"});
  if(!t) return;
  const r=await api("/api/publish/token",{token:t}); if(!r.ok){ await dialog({icon:"⚠️",tone:"danger",title:"Token not saved",body:esc(r.error||""),ok:"OK",cancel:null}); return; }
  await reload(true); toast("Token saved. Publish now creates the release for you.","ok",5000);
}
async function publishGitHub(){
  const notes=(($("#pubNotes")||{}).value||"").split("\n").map(x=>x.trim()).filter(Boolean);
  if(!notes.length&&!await dialog({icon:"📝",title:"No what's-new lines",body:"Your friends will see an update with no description. Publish anyway?",ok:"Publish",cancel:"Add notes"})) return;
  const b=$("#pubGhBtn"); if(b){b.disabled=true;b.textContent="Publishing…";}
  const r=await api("/api/publish/github",{notes},120000);
  await reload(true);
  if(!r.ok){ await dialog({icon:"⚠️",tone:"danger",title:"Not published",body:esc(r.error||"")+(r.folder?"<br><span class='muted'>The signed files are in the release folder if you'd rather upload them by hand.</span>":""),ok:"OK",cancel:null}); return; }
  await dialog({icon:"✅",tone:"ok",title:`v${esc(r.version)} is live`,body:`Published to github.com/${esc(r.repo)} with all three files: the update, its signature file and the download zip. Your friends' tuners will offer it at their next check.${r.source&&r.source.ok?(r.source.unchanged?"<br><br>The code in the repo was already up to date.":"<br><br>The code is also in the repo now, so anyone can read it on GitHub."):r.source?`<br><br><b>Note:</b> the release is up, but the code couldn't be added to the repo (${esc(r.source.error||"unknown error")}). The release still has it.`:""}`,ok:"Nice",cancel:null});
}


// ------------------------------------------------------------------ Share report (GitHub issue or clipboard)
let shareData=null;
async function shareReport(focus){
  const r=await api("/api/report/build",{focus:focus||null});
  if(!r.ok){ toast(r.error||"Couldn't build the report","bad"); return; }
  shareData=r;
  $("#modal2").innerHTML=`<div class="modal" style="z-index:60" onclick="if(event.target===this)closeShare()"><div class="box" style="max-width:780px">
    <h2 style="margin-top:0">📤 Share a report</h2>
    <p class="muted" style="margin-top:-6px">Helps improve the tuner for everyone. Nothing is sent until <b>you</b> submit it on GitHub. You can edit anything below first.</p>
    <label style="font-weight:600;font-size:13px">What happened? <span class="muted" style="font-weight:400">(optional, in your own words)</span></label>
    <textarea id="shareNote" rows="3" style="width:100%;margin:4px 0 10px" placeholder="e.g. Black squares on lit walls at night, mostly downtown. Went away after the lamp-shadow fix."></textarea>
    <label style="font-weight:600;font-size:13px">Report <span class="muted" style="font-weight:400">· no names, paths or PC name; only the hardware and results shown here</span></label>
    <textarea id="shareBody" rows="14" class="mono" style="width:100%;margin-top:4px;font-size:12px">${esc(r.body)}</textarea>
    <div style="display:flex;gap:8px;align-items:center;margin-top:12px;flex-wrap:wrap">
      <span class="muted" style="font-size:12px;flex:1">${r.repo?`<b>Open on GitHub</b> fills in a new report on github.com/${esc(r.repo)}; you sign in and click Submit. No GitHub account? Use <b>Copy report</b> and paste it to whoever gave you the tuner.`:`This copy isn't linked to a GitHub page, so use <b>Copy report</b> and paste it to whoever gave you the tuner.`}</span>
      <button class="btn" onclick="closeShare()">Cancel</button>
      <button class="btn" onclick="copyShare()">📋 Copy report</button>
      ${r.repo?`<button class="btn primary" onclick="openShare()">Open on GitHub</button>`:""}
    </div></div></div>`;
}
function closeShare(){ $("#modal2").innerHTML=""; shareData=null; }
function shareText(){
  let body=$("#shareBody").value, note=($("#shareNote").value||"").trim();
  if(note){ const i=body.lastIndexOf("<sub>"); const add=`### What happened (in the user's words)\n${note}\n\n`; body=i>=0?body.slice(0,i)+add+body.slice(i):body+"\n\n"+add; }
  return body;
}
async function copyText(t){
  try{ await navigator.clipboard.writeText(t); return true; }catch(e){}
  try{ const ta=document.createElement("textarea"); ta.value=t; document.body.appendChild(ta); ta.select(); const ok=document.execCommand("copy"); ta.remove(); return ok; }catch(e){ return false; }
}
async function copyShare(){ const ok=await copyText(`**${shareData.title}**\n\n`+shareText()); toast(ok?"Report copied. Paste it anywhere (Ctrl+V).":"Couldn't copy; select the report text and press Ctrl+C.",ok?"ok":"bad",5000); }
async function openShare(){
  const body=shareText(); await copyText(body);
  const r=await api("/api/report/open",{title:shareData.title,body});
  if(!r.ok){ toast(r.error,"bad",6000); return; }
  closeShare();
  await dialog({icon:"📤",tone:"ok",title:"Almost done",body:`GitHub's new report page just opened in your browser${r.short?", and the report is on your clipboard: click the big text box and press <b>Ctrl+V</b>":" with the report filled in"}.<ol><li>Sign in to GitHub if it asks.</li><li>Read it over, then click <b>Create</b> (or <b>Submit new issue</b>).</li></ol>Thanks, this really helps!`,ok:"OK",cancel:null});
}

async function welcome(){
  const yes=await dialog({icon:'<img src="/icon.png" width="30" height="30">',title:"Welcome to Sammich Tuner",
    body:"Want a quick tour? It shows what each tab and button does, and takes about a minute.<br><span class='muted' style='font-size:12.5px'>You can take it again any time with the 🎓 Tutorial button.</span>",
    ok:"Yes, show me",cancel:"No thanks"});
  api("/api/prefs",{tutorial_seen:true,last_seen_version:S.app_version,clear_whatsnew_test:true});
  S.ui.tutorial_seen=true; S.ui.last_seen_version=S.app_version; S.ui.whatsnew_test=null;
  if(!tabsSeen) tabsSeen=new Set(S.ui.tabs_seen||[]);
  tabsSeen.add("tune"); api("/api/prefs",{tab_seen:"tune"});   // the main tour already covers the Tune tab
  setTimeout(()=>startTour(yes?TOUR:TOUR_TUT),150);
}


// ------------------------------------------------------------------ NVIDIA driver settings for the runner's exe
let nvPending={};
// ------------------------------------------------------------------ AMD / Intel driver tab (experimental)
const DRV=()=>S.drv||{};
const VNAME=()=>({amd:"AMD",intel:"Intel"})[DRV().vendor]||"GPU";
let drvPending=null, drvAck=false;
function drvLabel(s,v){if(v==null)return"not supported";if(v==="leave")return"leave as is";const o=(s.options||[]).find(o=>o[0]===v);return o?o[1]:v}
function drvWanted(){return drvPending||Object.assign({},DRV().wanted||{})}
function drvSet(k,v){const w=drvWanted();if(v==="leave")delete w[k];else w[k]=v;drvPending=w;render()}
function drvDirty(){return drvPending&&JSON.stringify(drvPending)!==JSON.stringify(DRV().wanted||{})}
function drvPriorTable(vals){const d=DRV();const rows=(d.settings||[]).filter(s=>vals&&vals[s.key]!=null);
  if(!rows.length)return`<div class="muted">Nothing recorded yet.</div>`;
  return`<table class="mono" style="width:100%;border-collapse:collapse;font-size:13px">${rows.map(s=>`<tr><td style="padding:3px 8px 3px 0;font-family:inherit">${esc(s.label)}</td><td style="padding:3px 0"><b>${esc(drvLabel(s,vals[s.key]))}</b>${s.key==="frtc"&&vals._frtc_fps&&vals.frtc==="off"?` <span class="muted">(target remembered as ${vals._frtc_fps} fps)</span>`:""}</td></tr>`).join("")}</table>`}
function driverView(){
  const d=DRV(), av=d.available||{}, amd=d.vendor==="amd";
  const head=`<div class="secthead"><h2>${VNAME()} driver settings</h2><span class="tag" style="background:#3a2f12;color:var(--acc)">🧪 experimental</span>
    <span class="muted">${amd?"apply to <b>every game</b> while VODKA is open":`for <b class="mono">${esc(d.exe||"vodka.exe")}</b> only`}</span><div class="spacer"></div>
    <button class="btn small" onclick="drvRefresh()">🔄 Read driver again</button></div>
   <div class="banner" style="border-color:#7a5a1a;background:#2a2312"><b>🧪 Experimental.</b> This hasn't been tested on a real ${VNAME()} card yet. If something looks off, change it back in ${amd?"<b>AMD Software: Adrenalin Edition → Gaming → Graphics</b>":"<b>Intel Graphics Software → Gaming</b>"} and use <b>📤 Share report</b> so it can be fixed.</div>`;
  if(!av.ok) return head+`<div class="banner">${esc(av.why||"Driver not found")}. This tab needs the ${VNAME()} graphics driver on Windows.</div>`;
  const w=drvWanted(), cur=d.current||{};
  let top="";
  if(amd){
    top+=`<div class="iss risk" style="margin:12px 0"><span class="sev risk">read this</span><div>
      <b>AMD driver settings can't be set for one game.</b> AMD's driver applies them to <b>every game on this PC</b>. So the tuner works like this:
      <ul style="margin:6px 0 0 0;padding-left:18px"><li>When VODKA (the launcher or the game) <b>opens</b>, the tuner writes down your current AMD settings, then switches to the choices below. Your screen may go black for a moment.</li>
      <li>When VODKA <b>closes</b>, it puts your own settings back and reads them again to check.</li>
      <li>If the tuner is closed while VODKA is open, it puts them back the next time it starts.</li>
      <li><b>Please check yourself</b> after playing that your settings are back to normal. Your normal settings are listed below so you know what to look for.</li></ul></div></div>`;
    if(d.consent==="yes") top+=`<div class="iss ok"><span class="sev ok">allowed</span>The tuner may change your AMD settings while VODKA is open. <a href="#" style="color:var(--acc)" onclick="drvConsent('no');return false">Stop and don't touch my AMD settings</a></div>`;
    else if(d.consent==="no") top+=`<div class="iss none"><span class="sev none">opted out</span>The tuner won't change your AMD settings. <a href="#" style="color:var(--acc)" onclick="S.drv.consent=null;render();return false">Change my mind</a></div>`;
    else top+=`<div class="card" style="border-color:var(--acc)"><label style="display:flex;gap:10px;align-items:flex-start;cursor:pointer"><input type="checkbox" ${drvAck?"checked":""} onchange="drvAck=this.checked;render()" style="margin-top:3px">
      <span>I understand these AMD settings change for <b>every game</b> while VODKA is open, that the tuner switches them back when VODKA closes, and that I should check afterwards that they're back to normal.</span></label>
      <div style="display:flex;gap:8px;justify-content:flex-end;margin-top:10px"><button class="btn" onclick="drvConsent('no')">No thanks, don't touch my AMD settings</button>
      <button class="btn primary" ${drvAck?"":"disabled"} onclick="drvConsent('yes')">Allow the tuner to change them</button></div></div>`;
    if(d.snapshot) top+=`<div class="iss caution"><span class="sev caution">on now</span>VODKA is open, so your tuner choices are active. They switch back when VODKA closes. <button class="btn small" onclick="drvRestoreNow()">Put my settings back now</button></div>`;
    const lr=d.last_restore;
    if(lr&&!d.snapshot){
      if(lr.error) top+=`<div class="iss bad"><span class="sev bad">couldn't switch back</span>${esc(lr.error)}. Set these back by hand in AMD Software: ${drvPriorTable(lr.expected)}</div>`;
      else if(lr.mismatches&&Object.keys(lr.mismatches).length) top+=`<div class="iss bad"><span class="sev bad">check these</span>After switching back, these didn't match your normal settings:<ul style="margin:4px 0 0;padding-left:18px">${Object.entries(lr.mismatches).map(([k,m])=>{const s=(d.settings||[]).find(x=>x.key===k)||{label:k};return`<li>${esc(s.label)}: should be <b>${esc(drvLabel(s,m.expected))}</b>, is <b>${esc(drvLabel(s,m.now))}</b></li>`}).join("")}</ul></div>`;
      else top+=`<div class="iss ok"><span class="sev ok">switched back</span>${new Date(lr.time*1000).toLocaleString()} (${esc(lr.reason||"")}). The tuner read them again and they match. Still worth a quick look in AMD Software.</div>`;
    }
    const pr=d.prior&&d.prior.values;
    top+=`<div class="card"><div class="title">📝 Your normal AMD settings</div><div class="desc" style="margin-bottom:6px">${pr?`What the tuner saw before it changed anything (${new Date(d.prior.time*1000).toLocaleString()}). After you close VODKA, these should be back in AMD Software → Gaming → Graphics.`:"Recorded the first time the tuner switches settings. Until then, here's what the driver says right now:"}</div>${drvPriorTable(pr||cur)}</div>`;
  } else {
    top+=`<div class="iss info" style="margin:12px 0"><span class="sev info">per game</span>Intel's driver can store settings for one program, so these only apply to <b class="mono">${esc(d.exe||"vodka.exe")}</b>. Your other games aren't affected. They take effect the next time the game starts.</div>`;
    const pr=d.prior; if(pr&&Object.keys(pr).length) top+=`<div class="card"><div class="title">📝 Before the tuner</div><div class="desc">What these were for ${esc(d.exe||"vodka.exe")} before the tuner changed them. Choosing <b>Leave as is</b> puts that value back.</div>${drvPriorTable(pr)}</div>`;
  }
  const groups=[...new Set((d.settings||[]).map(s=>s.group))];
  const card=s=>{const v=w[s.key]||"leave", now=cur[s.key];
    const opts=[["leave","Leave as is"],...s.options].map(([val,lab])=>`<option value="${esc(val)}" ${val===v?"selected":""}>${esc(lab)}${val===s.best?" (recommended)":""}</option>`).join("");
    return`<div class="card ${v!=="leave"?"changed":""}"><div class="row"><div class="l"><span class="title">${esc(s.label)}</span>
      <div class="desc">${esc(s.desc)}</div>
      <div class="tags"><span class="tag">driver now: ${esc(drvLabel(s,now))}</span>${amd?`<span class="tag restart">while VODKA is open</span>`:`<span class="tag restart">next game start</span>`}</div></div>
      <div><select ${now===null?"disabled":""} onchange="drvSet('${s.key}',this.value)">${opts}</select></div></div></div>`};
  const blocked=amd&&d.consent!=="yes";
  return head+top+`<div class="secthead" style="margin-top:14px"><h3 style="margin:0">${amd?"Use these while VODKA is open":"Settings for "+esc(d.exe||"vodka.exe")}</h3><div class="spacer"></div>
     <button class="btn small" onclick="drvBest()">✨ Recommended for VODKA</button>
     <button class="btn small" onclick="drvPending={};render()">Leave all as is</button>
     <button class="btn primary" ${drvDirty()?"":"disabled"} onclick="drvSaveNow()">${amd?"Save choices":"Apply to "+VNAME()+" driver"}</button></div>
   ${blocked?`<div class="muted" style="font-size:12.5px;margin-bottom:6px">You can pick and save choices now. They're only used once you allow the tuner to change your AMD settings above.</div>`:""}
   ${groups.map(g=>`<h3 style="margin:16px 0 8px">${esc(g)}</h3>${(d.settings||[]).filter(s=>s.group===g).map(card).join("")}`).join("")}`;
}
function drvBest(){const w={};(DRV().settings||[]).forEach(s=>{if(DRV().current&&DRV().current[s.key]!==null)w[s.key]=s.best});drvPending=w;render()}
async function drvConsent(c){const r=await api("/api/drv",{consent:c});if(r.ok===false&&r.error)toast(r.error);drvAck=false;await reload(true);
  if(c==="yes")toast("Allowed. Your choices switch in the next time VODKA opens.");else toast("Got it: your AMD settings won't be touched."+(r.mismatches?" Your normal settings were put back.":""))}
async function drvSaveNow(){const r=await api("/api/drv",{wanted:drvPending||{}});
  if(r.ok===false){dialog({icon:"⚠️",tone:"danger",title:"Couldn't save",body:esc(r.error||"")});return}
  drvPending=null;await reload(true);
  toast(DRV().vendor==="amd"?(DRV().consent==="yes"?"Saved. They switch in the next time VODKA opens.":"Saved. Allow the tuner above to use them."):"Applied to the Intel driver for "+(DRV().exe||"vodka.exe")+". Restart the game to use them.")}
async function drvRefresh(quiet){const j=await api("/api/drv/refresh",{});if(j&&j.vendor){S.drv=j;if(view==="driver")render();if(!quiet)toast("Read the driver again.")}}
async function drvRestoreNow(){const r=await api("/api/drv/restore",{});await reload(true);
  toast(r.ok?"Your AMD settings are back. Check them in AMD Software.":"Couldn't fully switch back: see the Driver tab.")}
let drvNoticeShown=null;
async function drvNotice(){const d=DRV();if(!d.notice||drvNoticeShown===d.notice+(d.last_restore&&d.last_restore.time))return;
  drvNoticeShown=d.notice+(d.last_restore&&d.last_restore.time);const lr=d.last_restore||{};
  if(d.notice==="restore_check") await dialog({icon:"↩️",tone:"ok",title:"VODKA closed: AMD settings switched back",ok:"I'll check",cancel:null,
     body:`The tuner put your own AMD settings back and they read back correctly. Please take a quick look in <b>AMD Software → Gaming → Graphics</b> that these match:${drvPriorTable(lr.expected)}`});
  else await dialog({icon:"⚠️",tone:"danger",title:"Check your AMD settings",ok:"Open the "+VNAME()+" tab",cancel:"Later",
     body:`${lr.error?"The tuner couldn't switch your AMD settings back ("+esc(lr.error)+").":"Some AMD settings didn't come back as expected."} Set these by hand in <b>AMD Software → Gaming → Graphics</b>:${drvPriorTable(lr.expected)}`}).then(ok=>{if(ok)go("driver")});
  api("/api/drv/notice_seen",{});
}
const NV=()=>S.nvidia||{settings:[],applied:{},available:{ok:false}};
const nvCur=k=>k in nvPending?nvPending[k]:(NV().applied[k]??NV().settings.find(s=>s.key===k).default);
const nvCount=()=>Object.keys(nvPending).length;
function nvSet(k,v){const s=NV().settings.find(x=>x.key===k); const base=NV().applied[k]??s.default;
  if(v===base) delete nvPending[k]; else nvPending[k]=v; render()}
function nvPreset(which){for(const s of NV().settings){nvSet(s.key, which==="best"?s.best:s.default)}}
function nvidiaView(){
  const n=NV(), av=n.available||{};
  if(!av.ok) return `<div class="secthead"><h2>NVIDIA driver settings</h2></div><div class="banner">${esc(av.why||"NVIDIA driver not found")}. This tab needs an NVIDIA graphics card and driver on Windows.</div>`;
  const groups=[...new Set(n.settings.map(s=>s.group))];
  const card=s=>{const v=nvCur(s.key), base=n.applied[s.key]??s.default, ch=v!==base;
    const opts=s.options.map(([val,lab])=>`<option value="${esc(val)}" ${val===v?"selected":""}>${esc(lab)}</option>`).join("");
    const notes=[];
    if(s.dx12) notes.push(`<div class="iss caution"><span class="sev caution">may not apply</span>Driver texture overrides don't always reach DirectX 12 games, and these runners draw through DX12. Compare a screenshot of a road or floor at a sharp angle before and after.</div>`);
    if(s.caution&&v!=="off") notes.push(`<div class="iss risk"><span class="sev risk">heads up</span>${IS_VODKA()&&S.launcher.dlssPreset?`VODKA's launcher already sets DLSS preset ${esc(S.launcher.dlssPreset)}. `:""}A driver override can fight the runner's own DLSS choice or its bundled DLSS files. If DLSS looks wrong or won't start, set this back to Off.</div>`);
    if(s.key==="power"&&v==="max") notes.push(`<div class="iss info"><span class="sev info">note</span>Only while this game runs: more power draw and heat, and fans spin up sooner.</div>`);
    if(s.key==="fpscap"&&v!=="off") notes.push(`<div class="iss info"><span class="sev info">note</span>This caps the frames you see, including generated ones. The runner's own frame cap (${esc(cur("frame_rate"))}) is separate. Use one or the other unless you know you want both.</div>`);
    if(s.key==="neglod"&&v==="clamp"&&cur("upscaler")==="dlss") notes.push(`<div class="iss caution"><span class="sev caution">with DLSS</span>DLSS asks for a negative texture bias on purpose. Clamping it makes textures softer under DLSS.</div>`);
    return `<div class="card ${ch?"pending":(base!==s.default?"changed":"")}"><div class="row"><div class="l"><span class="title">${esc(s.label)}</span>
      <div class="desc">${esc(s.desc)}</div>
      <div class="tags"><span class="tag restart">next game start</span>${n.applied[s.key]?`<span class="tag" style="background:#3a2f12;color:var(--acc)">set by Sammich Tuner</span>`:""}</div></div>
      <div><select onchange="nvSet('${s.key}',this.value)">${opts}</select>${ch?`<div class="prev">was: ${esc(s.options.find(o=>o[0]===base)?.[1]||base)}</div>`:""}</div></div>
      ${notes.length?`<div class="issues">${notes.join("")}</div>`:""}</div>`};
  return `<div class="secthead"><h2>NVIDIA driver settings</h2><span class="muted">for <b class="mono">${esc(n.exe)}</b> only · your global NVIDIA settings aren't touched</span><div class="spacer"></div>
     <button class="btn small" onclick="nvPreset('best')">✨ Best image quality</button>
     <button class="btn small" onclick="nvPreset('default')">Back to driver defaults</button>
     <button class="btn primary" ${nvCount()?"":"disabled"} onclick="nvApply()">${nvCount()?`Apply ${nvCount()} to NVIDIA driver`:"Apply to NVIDIA driver"}</button></div>
   <div class="banner info">These are the same settings as <b>NVIDIA app → Graphics → Program settings</b> and NVIDIA Control Panel's <b>Manage 3D settings</b>. Sammich Tuner puts them in a driver profile named <b class="mono">${esc(n.profile)}</b> for ${esc(RN())}'s exe. They take effect the next time the game starts.${n.applied_time?` Last applied ${fmtT(n.applied_time)}.`:""}<br><span class="muted">The tuner shows what it last applied. If you change these in the NVIDIA app afterwards, this tab won't see it.</span></div>
   ${groups.map(g=>`<h3 style="margin:16px 0 8px">${esc(g)}</h3>${n.settings.filter(s=>s.group===g).map(card).join("")}`).join("")}`;
}
async function nvApply(){
  const n=NV(), ks=Object.keys(nvPending);
  const lab=(k,v)=>{const s=n.settings.find(x=>x.key===k);return `${s.label}: ${s.options.find(o=>o[0]===v)?.[1]||v}`};
  if(!await dialog({icon:"🟩",title:"Write these to the NVIDIA driver?",
     body:`For <b class="mono">${esc(n.exe)}</b>, in ${n.profile_existing?"the NVIDIA profile that already holds it,":"the driver profile"} <b class="mono">${esc(n.profile)}</b>. If ${esc(n.exe)} is already in another profile (VODKA can make one), the tuner uses that one. Your other games and global settings stay as they are.<ul><li>Takes effect the next time the game starts.</li><li>To undo, use <b>Back to driver defaults</b> and apply again. That puts back whatever was there before.</li></ul>`,
     list:ks.map(k=>lab(k,nvPending[k])),ok:"Apply to driver"})) return;
  const r=await api("/api/nvidia",{values:nvPending});
  if(r.ok){nvPending={}; await reload(true);
    await dialog({icon:"✅",tone:"ok",title:"NVIDIA settings applied",body:`Saved to the driver${r.log&&r.log.length?":<ul>"+r.log.map(x=>"<li>"+esc(x)+"</li>").join("")+"</ul>":"."}${S.processes.game?"<br>Restart the game to use them.":""}`,ok:"Nice",cancel:null});}
  else await dialog({icon:"⚠️",tone:"danger",title:"The driver didn't accept it",body:esc(r.error||"Unknown error")+"<br><span class='muted'>Nothing was half-applied: the driver only saves when every setting goes through.</span>",ok:"OK",cancel:null});
}



function bugCleanCard(){
  const c=bugClean, kl=k=>(SK()[k]?.label)||k, si=SYM_INFO[c.fixed.symptom]||{ic:"🐞",lab:c.fixed.symptom};
  return `<div class="fu" style="border-color:var(--ok)"><b>🎉 ${esc(si.lab)}: fixed by ${esc(kl(c.fixed.key))} (${esc(c.fixed.frm)} → ${esc(c.fixed.to)})</b>
   <div style="font-size:13px;margin-top:4px">While troubleshooting, ${c.list.length>1?"these changes were":"this change was"} kept because ${c.list.length>1?"they":"it"} seemed to help. Now that the real fix is in, put ${c.list.length>1?"them":"it"} back to how ${c.list.length>1?"they were":"it was"} before? The fix itself stays.</div>
   ${c.list.map((x,i)=>`<label style="display:flex;gap:8px;align-items:center;margin-top:6px;font-size:13px;cursor:pointer"><input type="checkbox" ${x.back?"checked":""} onchange="bugClean.list[${i}].back=this.checked">
     <span>Put <b>${esc(x.label||kl(x.key))}</b> back: <span class="mono">${esc(x.to)} → <b>${esc(x.frm)}</b></span> <span class="muted">· was tried because ${esc(x.why)}</span></span></label>`).join("")}
   <div class="q"><button class="btn small primary" onclick="bugCleanGo()">Put the ticked ones back</button><button class="btn small" onclick="bugCleanGo(true)">Keep everything as is</button></div></div>`;
}
async function bugCleanGo(keepAll){
  const ids=keepAll?[]:bugClean.list.filter(x=>x.back).map(x=>x.id), keep=bugClean.list.filter(x=>keepAll||!x.back).map(x=>x.id);
  const r=await api("/api/bugs/cleanup",{ids,keep}); if(!r.ok){toast(r.error||"Failed");return}
  bugClean=null; toast(r.count?`Put ${r.count} setting${r.count>1?"s":""} back. The fix stays.`:"Kept everything."); await reload(true); bugRender();
}

// ------------------------------------------------------------------ runner update notes
let notesAsked=false;
function notesAuto(){ const U=S.updates; if(!U||notesAsked) return;
  if(U.missing&&U.missing.length&&U.online_allowed&&(!U.last_fetch||Date.now()/1000-U.last_fetch>6*3600)){notesAsked=true; notesFetch(true)} }
async function notesFetch(quiet){const r=await api("/api/updates/fetch",{}); if(!quiet) toast(r.ok?"Checked GitHub for notes":"Couldn't reach GitHub: "+(r.error||"")); await reload(true); if($("#notesBox")) notesOpen(true);}
async function notesOpen(again){
  const U=S.updates; if(!U) return;
  if(U.unread&&!again){await api("/api/updates/read",{}); U.unread=false; runnerBox();}
  const TIPK={bug:["🩹","Your workaround may not be needed"],retry:["⬆️","Can try higher again"],native:["🤖","Runner handles it now"],new:["✨","New setting"],info:["ℹ️","Worth a look"]};
  const src=U.sources.length?(U.sources.includes("github")&&!U.sources.includes("changelog")?"from the release notes on GitHub":"from the CHANGELOG that came with the runner"):"";
  const groups=U.groups.map(g=>g.kind==="other"?`<details class="more ngroup" style="margin-top:10px"><summary>Good to know (${g.items.filter(n=>!n.sub).length} smaller changes)</summary><ul style="margin:6px 0 0;padding-left:18px">${g.items.map(n=>`<li class="${n.sub?"sub":""}">${esc(n.plain)}</li>`).join("")}</ul></details>`:`<div class="ngroup"><h4>${esc(g.label)}</h4><ul style="margin:0;padding-left:18px">${g.items.map(n=>`<li class="${n.sub?"sub":""}">${U.versions.length>1&&!n.sub?`<span class="muted mono">v${esc(n.version)}</span> `:""}${esc(n.plain)}</li>`).join("")}</ul></div>`).join("");
  const tips=(U.tips||[]).map(t=>{const k=TIPK[t.kind]||TIPK.info;
    return `<div class="tip"><div><b>${k[0]} ${esc(t.label)}</b> <span class="muted">· ${k[1]}</span>${t.current!=null&&t.current!==undefined?` <span class="mono muted">now ${esc(String(t.current))}</span>`:""}</div>
     <div style="font-size:13px;margin-top:3px">${esc(t.text)}</div>${t.src?`<div class="src">Because: ${esc(t.src)}</div>`:""}
     <div class="q" style="display:flex;gap:6px;margin-top:6px">${t.action==="set"?`<button class="btn small primary" onclick="notesTip('${esc(t.id)}','apply')">Set to ${esc(t.value)}</button>`:t.action==="retry"?`<button class="btn small primary" onclick="notesTip('${esc(t.id)}','apply')">Let Auto try higher</button>`:""}
     <button class="btn small" onclick="notesTip('${esc(t.id)}','dismiss')">${t.action?"Leave it":"Got it"}</button></div></div>`}).join("");
  $("#modal").innerHTML=`<div class="modal" onclick="if(event.target===this)closeModal()"><div class="box" id="notesBox" style="max-width:820px">
   <h2 style="margin-top:0">📰 VODKA ${esc(U.version||"")}: what's new</h2>
   <div class="muted" style="font-size:13px">${U.update?`Updated from <b>${esc(U.update.frm)}</b> on ${fmtT(U.update.at)}${U.versions.length>1?` (covers ${U.versions.length} versions)`:""}. `:""}${src?"Rewritten in plain words "+src+".":""}</div>
   ${U.headline?`<div style="margin-top:8px;font-weight:600">${esc(U.headline[0].toUpperCase()+U.headline.slice(1))}.</div>`:""}
   ${tips?`<h3 style="margin:14px 0 6px">Settings worth a look</h3>${tips}`:U.groups.length?`<div class="iss ok" style="margin-top:12px">Nothing in this update points at your settings. No changes needed.</div>`:""}
   ${groups?`<h3 style="margin:14px 0 2px">What changed</h3>${groups}`:`<div class="iss info" style="margin-top:12px">No notes found for ${esc(U.missing.join(", ")||U.version||"this version")} yet.${U.fetch_error?` Last GitHub check failed (${esc(U.fetch_error)}).`:""}</div>`}
   ${U.raw.length?`<details class="more" style="margin-top:12px"><summary>Original notes</summary>${U.raw.map(r=>`<div class="muted mono" style="margin-top:8px">v${esc(r.version)}${r.date?" · "+esc(r.date):""}</div><pre style="white-space:pre-wrap;font-size:12px;max-height:300px;overflow:auto">${esc(r.body)}</pre>`).join("")}</details>`:""}
   <div style="display:flex;gap:8px;align-items:center;margin-top:14px;flex-wrap:wrap">
     <label class="muted" style="font-size:12px;display:flex;gap:6px;align-items:center" title="Only fetches the public release page. Nothing about you or your PC is sent."><input type="checkbox" ${U.online_allowed?"checked":""} onchange="notesAllow(this.checked)"> Check GitHub when notes aren't included</label>
     <span class="spacer" style="flex:1"></span>
     <button class="btn small" onclick="notesFetch()">Check GitHub now</button>
     <button class="btn small" onclick="api('/api/open_notes',{url:'${esc((U.raw[0]||{}).url||U.page)}'})">Open release page</button>
     <button class="btn" onclick="closeModal()">Close</button></div></div></div>`;
}
async function notesTip(id,what){const r=await api("/api/updates/"+what,{id}); if(!r.ok){toast(r.error||"Failed");return}
  if(what==="apply") toast("Done."+(S.processes.game?" Restart the game to use it.":"")); await reload(true); notesOpen(true);}
async function notesAllow(on){await api("/api/prefs",{online_notes:on}); await reload(true);}

// ------------------------------------------------------------------ Troubleshooter (symptoms -> fixes -> "was it better?")
const SYMS=[
 ["Look",[["lighting","💡","Lighting looks wrong","too dark or blown out, light leaks, odd colors"],["flicker","⚡","Flickering lights or shadows","blinking, popping, crawling shadows"],["blocky","🔲","Blocky or pixelated shadows","stair-stepped edges, shadows popping in as boxes"],
   ["shimmer","✨","Shimmering or jaggy edges","fences and wires crawl or sparkle"],["trees","🌲","Shimmering trees and leaves","leaves sparkle, crawl or boil, more when moving"],["artifacts","🟥","Glitches, blocks or colored squares","garbage pixels, black or colored squares"],
   ["textures","🧱","Blurry or missing textures","low-res or blank surfaces that stay that way"],["popflicker","🚗","Things popping in and out","cars, trees or lights appearing and vanishing"],["popin","🌳","Far things appear late","distant objects show up only up close"],
   ["glass","🚘","Car windows flickering","shimmering, blinking or patchy car glass"],["reflections","🪞","Reflections wrong or missing","mirrors, glass, puddles"],["noise","🌫️","Grainy or noisy shadows/lighting","speckled, boiling, sandy light"],
   ["water","🌊","Water looks wrong","foam, waves, edges, color"],["fog","💨","Fog, smoke or explosions look wrong","blocky fog, bright squares"],
   ["oversharp","🔪","Over-sharpened or halos","bright outlines, crunchy look"],["dark","🌑","Picture too dark or washed out","crushed blacks, grey haze"]]],
 ["Motion",[["ghosting","👻","Ghosting or trails","copies or trails behind moving things"],["smear","🫥","Blurry or smeary in motion","sharp when still, smudgy when moving"],
   ["hud","🔤","HUD or text smearing","map, text or icons jitter while moving"]]],
 ["Performance",[["stutter","🐢","Stutter or hitches","short freezes, jerky camera"],["lowfps","📉","Low frame rate","under 30, or slower than you'd like"],["lag","🎮","Input lag","controls feel floaty or delayed"]]],
 ["Stability",[["vram","🧠","Out of video memory","flagged by the tuner, or big hitches and blurry textures after a while"],["crash","💥","Crashes or freezes","game closes, locks up, black screen"]]],
];
const SYM_INFO=Object.fromEntries(SYMS.flatMap(([g,l])=>l.map(([id,ic,lab])=>[id,{ic,lab}])));
let bugSel=new Set(), bugPlan=null, bugNo={}, bugNext={}, bugClean=null;
let bugEarly={};
// the value a fix goes to: a dropdown when there's more than one step to choose from (nearest first)
function fixPick(f,set){
  if(f.group_options&&f.group_options.length>1){
    const tgt=set.split(".fix.to=")[0]+".fix";
    return`<select style="padding:2px 4px;font-size:12.5px" title="How far to move all of them" onclick="event.stopPropagation()" onchange="{const g=${tgt}.group_options[this.selectedIndex];${tgt}.group=g.group;${tgt}.to=g.label}">${f.group_options.map(g=>`<option ${g.label===f.to?"selected":""}>${esc(g.label)}${g.label===f.suggested?" (suggested)":""}</option>`).join("")}</select>`}
  const o=f.options||[f.to];
  if(o.length<2)return`<b class="mono">${esc(f.to)}</b>`;
  return`<select class="mono" style="padding:2px 4px;font-size:12.5px" title="Pick how far to go: nearest steps first" onclick="event.stopPropagation()" onchange="${set}">${o.map((v,j)=>`<option value="${esc(v)}" ${v===f.to?"selected":""}>${esc(v)}${j===0&&o.length>1?" (one step)":""}${v==="default"?" (game default)":""}${v===f.suggested?" (suggested)":""}</option>`).join("")}</select>`}
const bugWaiting=()=>(S.bugs||[]).filter(b=>b.status==="testing");
function bugBadge(){const n=bugWaiting().filter(b=>b.played_since).length, t=bugWaiting().length;
  const el=$("#bugBadge"); if(el) el.innerHTML=t?`<span class="badge" style="${n?"":"background:#3a4150;color:#ddd"}">${t}</span>`:"";}
function bugOpen(){bugPlan=null; bugRender();}
// a flagged session -> the matching Troubleshooter problem
const VERDICT_FIX={vram:"vram",stream:"popflicker",stutter:"stutter",slow:"lowfps",crash:"crash"};
async function fixVerdict(v){const id=VERDICT_FIX[v];if(!id)return;bugSel=new Set([id]);bugPlan=null;bugRender();await bugFind();const h=document.getElementById("bugFixes");if(h)h.scrollIntoView({behavior:"smooth",block:"start"})}
const fixBtn=v=>VERDICT_FIX[v]?`<button class="btn small primary" style="margin-left:8px" onclick="event.stopPropagation();fixVerdict('${v}')">🩺 Fix this</button>`:"";
function bugRender(){
  const wait=bugWaiting(), done=(S.bugs||[]).filter(b=>b.status!=="testing").slice(-8).reverse();
  const keyLabel=k=>(SK()[k]?.label)||k;
  const STATUS={fixed:["ok","fixed, kept"],helped:["ok","helped, kept"],reverted:["risk","made it worse, undone"],no_effect:["none","no difference, undone"],closed:["none","closed"],undone_after_fix:["none","put back after the fix"]};
  const fu=wait.map(b=>{const si=SYM_INFO[b.symptom]||{ic:"🐞",lab:b.symptom}, nx=bugNext[b.id];
    return `<div class="fu"><div><b>${si.ic} ${esc(si.lab)}</b> <span class="muted">· tried ${fmtT(b.tried_at)}</span></div>
      <div style="margin-top:4px;font-size:13px">Changed <b>${esc(b.label||keyLabel(b.key))}</b> <span class="mono muted">${esc(b.frm)} → ${esc(b.to)}</span> <span class="muted">· ${esc(b.why)}</span></div>
      ${!b.played_since&&!bugEarly[b.id]?`<div class="q" style="align-items:center"><span class="sev none">⏳ testing</span><span style="font-size:13px">Play a session with this change (2+ minutes). You'll be asked here whether it helped once you're back.</span>
        <span class="spacer" style="flex:1"></span><a href="#" class="muted" style="font-size:12px" onclick="bugEarly['${b.id}']=true;bugRender();return false">I already checked, answer now</a></div></div>`
      :`<div class="q">${bugNo[b.id]
        ?`<span>Did it get</span><button class="btn small" onclick="bugAnswer('${b.id}','better')">Better (keep it, try more)</button><button class="btn small" onclick="bugAnswer('${b.id}','worse')">Worse (undo it)</button><button class="btn small" onclick="bugAnswer('${b.id}','same')">The same (undo it)</button><button class="btn small" onclick="bugNo['${b.id}']=false;bugRender()">←</button>`
        :`<b>Was it better?</b><button class="btn small primary" onclick="bugAnswer('${b.id}','yes')">Yes, fixed</button><button class="btn small" onclick="bugNo['${b.id}']=true;bugRender()">No</button><span class="spacer"></span><a href="#" class="muted" style="font-size:12px" onclick="bugAnswer('${b.id}','close');return false">stop tracking</a>`}</div></div>`}`}).join("");
  const nexts=Object.entries(bugNext).filter(([id,n])=>n&&!wait.some(b=>b.id===id)).map(([id,n])=>{const si=SYM_INFO[n.symptom]||{};
    return n.fix?`<div class="fu" style="border-color:var(--acc)"><b>${si.ic} Next fix to try for ${esc(si.lab)}</b>
      <div style="margin-top:4px;font-size:13px"><b>${esc(n.fix.label)}</b> <span class="mono muted">${esc(n.fix.frm)} → </span>${fixPick(n.fix,`bugNext['${id}'].fix.to=this.value`)} <span class="muted">· ${esc(n.fix.why)}</span></div>
      <div class="q"><button class="btn small primary" onclick="bugTryNext('${id}')">Try it</button><button class="btn small" onclick="delete bugNext['${id}'];bugRender()">Not now</button><span class="spacer" style="flex:1"></span><button class="btn small" title="Never suggest or change this setting (Auto preset too)" onclick="neverNext('${id}')">🚫 Never change this</button></div></div>`
     :`<div class="fu"><b>${si.ic} ${esc(si.lab)}</b><div class="muted" style="font-size:13px;margin-top:4px">No more setting changes left to try for this one.${n.kept?" The fixes that helped are kept.":""} If it's still bad, <b>Restore stable</b> goes back to a setup that ran well.</div>
      <div class="q"><button class="btn small" onclick="delete bugNext['${id}'];bugRender()">OK</button><button class="btn small" onclick="shareReport(['${n.symptom}'])">📤 Share this so it can be improved</button></div></div>`}).join("");
  const grid=SYMS.map(([g,l])=>`<div class="muted" style="font-size:12px;margin-top:10px;text-transform:uppercase;letter-spacing:.5px">${g}</div><div class="chipgrid">${l.map(([id,ic,lab,d])=>
    `<div class="sym ${bugSel.has(id)?"on":""}" onclick="bugSel.has('${id}')?bugSel.delete('${id}'):bugSel.add('${id}');bugPlan=null;bugRender()"><div class="sl">${ic} ${esc(lab)}</div><div class="sd">${esc(d)}</div></div>`).join("")}</div>`).join("");
  const plan=bugPlan?`<h3 id="bugFixes" style="margin:14px 0 6px">Fixes to try</h3>
     <div class="muted" style="font-size:12px;margin-bottom:6px">One setting per problem, so the tuner can tell what helped. Settings that changed recently are tried first. Untick any you'd rather not change.</div>
     ${bugPlan.map((p,i)=>p.fix?`<label class="iss info" style="display:flex;gap:10px;margin-bottom:4px;cursor:pointer"><input type="checkbox" ${p.use!==false?"checked":""} onchange="bugPlan[${i}].use=this.checked">
        <span style="flex:1"><b>${p.icon} ${esc(p.label)}:</b> ${esc(p.fix.label)} <span class="mono">${esc(p.fix.frm)} → ${fixPick(p.fix,`bugPlan[${i}].fix.to=this.value`)}</span> <span class="muted">· ${esc(p.fix.why)}${p.fix.recent?" · changed recently":""}${p.more?` · ${p.more} more idea${p.more>1?"s":""} if this doesn't help`:""}</span>${p.note?`<div class="muted" style="font-size:12px;margin-top:3px">ℹ️ ${esc(p.note)}</div>`:""}</span>
        <button class="btn small" style="align-self:center;white-space:nowrap" title="Never suggest or change this setting (Auto preset too)" onclick="event.preventDefault();event.stopPropagation();neverChange(${i})">🚫 Never change this</button></label>`
       :`<div class="iss none" style="margin-bottom:4px"><b>${p.icon} ${esc(p.label)}:</b> nothing to change. The likely settings are already at safe values${(S.bugs||[]).length?" or being tested":""}. Try <b>Restore stable</b>.${p.note?`<div class="muted" style="font-size:12px;margin-top:3px">ℹ️ ${esc(p.note)}</div>`:""}</div>`).join("")}
     <div style="display:flex;justify-content:flex-end;gap:8px;margin-top:10px"><button class="btn primary" ${bugPlan.some(p=>p.fix&&p.use!==false)?"":"disabled"} onclick="bugApply()">Try these fixes</button></div>`:"";
  $("#modal").innerHTML=`<div class="modal" onclick="if(event.target===this)closeModal()"><div class="box" style="max-width:860px">
   <div style="display:flex;align-items:center;gap:10px"><div style="flex:1"><h2 style="margin:0">🩺 Troubleshooter</h2><div class="muted" style="font-size:12.5px;margin-top:2px">Tick what went wrong in game. It tries one setting change per problem and checks after your next session whether it helped. Nothing is sent anywhere unless you press Share report.</div></div>
     <button class="btn" onclick="shareReport()" title="Send what you saw and what fixed it to the tuner's GitHub page">📤 Share report</button></div>
   ${bugClean?bugCleanCard():""}
   ${fu||nexts?`<h3 style="margin:6px 0 8px">${wait.length&&wait.every(b=>!b.played_since)&&!nexts?"Testing your last fixes":"Did the last fixes help?"}</h3>${nexts}${fu}`:""}
   <h3 style="margin:${fu||nexts?"16px":"0"} 0 2px">What went wrong${wait.length?" this time":""}?</h3>
   <div class="muted" style="font-size:13px">Pick everything you noticed. The tuner suggests which settings to change for each one.</div>
   ${grid}
   ${bugSel.size&&!bugPlan?`<div style="display:flex;justify-content:flex-end;margin-top:12px"><button class="btn primary" onclick="bugFind()">Find fixes for ${bugSel.size} problem${bugSel.size>1?"s":""} →</button></div>`:""}
   ${plan}
   ${(S.leave_alone||[]).length?`<div class="iss info" style="margin-top:12px"><span class="sev info">left alone</span>Never changed by the Troubleshooter or Auto preset: ${S.leave_alone.map(k=>`<b>${esc(SK()[k]?.label||k)}</b> <a href="#" onclick="allowAgain('${esc(k)}');return false" title="Let the tuner change it again">allow again</a>`).join(" · ")}</div>`:""}
   ${done.length?`<details class="more" style="margin-top:12px"><summary>Earlier reports</summary>${done.map(b=>{const si=SYM_INFO[b.symptom]||{ic:"🐞",lab:b.symptom},stt=STATUS[b.status]||["none",b.status];
      return `<div style="font-size:12.5px;margin-top:4px">${si.ic} ${esc(si.lab)}: ${esc(b.label||keyLabel(b.key))} ${esc(b.frm)} → ${esc(b.to)} <span class="sev ${stt[0]}">${stt[1]}</span></div>`}).join("")}</details>`:""}
   <div style="display:flex;justify-content:flex-end;margin-top:14px"><button class="btn" onclick="closeModal()">Close</button></div></div></div>`;
}

async function neverChange(i){
  const p=bugPlan[i]; if(!p||!p.fix) return;
  const keys=p.fix.group?Object.keys(p.fix.group):[p.fix.key];
  const ok=await dialog({icon:"🚫",title:`Never change ${esc(p.fix.label)}?`,body:`The Troubleshooter and Auto preset will leave <b>${esc(p.fix.label)}</b> exactly as you set it, and suggest something else instead. You can allow it again any time at the bottom of this window or in Auto preset.`,ok:"Never change it",cancel:"Cancel"});
  if(!ok){ bugRender(); return; }
  await api("/api/never",{keys}); await reload(true);
  const r=await api("/api/bugs/plan",{symptoms:[...bugSel].length?[...bugSel]:bugPlan.map(x=>x.symptom)});
  if(r.ok) bugPlan=r.plan; bugRender();
  toast(`${p.fix.label} will be left alone.`,"ok");
}
async function neverNext(id){
  const n=bugNext[id]; if(!n||!n.fix) return;
  const keys=n.fix.group?Object.keys(n.fix.group):[n.fix.key];
  if(!await dialog({icon:"🚫",title:`Never change ${esc(n.fix.label)}?`,body:`It will be skipped from now on, here and in Auto preset.`,ok:"Never change it",cancel:"Cancel"})) return;
  await api("/api/never",{keys}); await reload(true);
  const r=await api("/api/bugs/plan",{symptoms:[n.symptom],exclude:n.tried||[]});
  n.fix=r.ok&&r.plan[0]?r.plan[0].fix:null; bugRender();
}
async function keepTune(k){ await api("/api/never",{keys:[k]}); await reload(true); toast(`${SK()[k]?.label||k}: Auto preset and the Troubleshooter will leave it alone.`,"ok"); }
async function allowAgainTune(k){ await api("/api/auto/unlock",{key:k}); await reload(true); toast(`${SK()[k]?.label||k} can be changed by the tuner again.`); }
async function allowAgain(k){ await api("/api/auto/unlock",{key:k}); await reload(true); bugRender(); toast(`${SK()[k]?.label||k} can be changed again.`); }

async function bugFind(){const r=await api("/api/bugs/plan",{symptoms:[...bugSel]}); if(!r.ok){toast(r.error);return} bugPlan=r.plan; bugRender();}
async function bugApply(){
  const fixes=bugPlan.filter(p=>p.fix&&p.use!==false).map(p=>({symptom:p.symptom,key:p.fix.key,to:p.fix.to,why:p.fix.why,group:p.fix.group,frm:p.fix.frm,label:p.fix.label}));
  closeModal(); await launcherGuard();
  const r=await api("/api/bugs/apply",{fixes}); if(!r.ok){await dialog({icon:"⚠️",tone:"danger",title:"Couldn't apply",body:esc(r.error||""),ok:"OK",cancel:null});return}
  bugSel=new Set(); bugPlan=null; await reload(true); closeModal();
  await dialog({icon:"🧪",tone:"ok",title:`Trying ${r.count} fix${r.count>1?"es":""}`,body:`Saved.${S.processes.game?" Restart the game to use them.":""}<ul><li>Play a session (5+ minutes), ideally the same kind of place where you saw the problem.</li><li>Then click <b>🩺 Troubleshooter</b> and tell the tuner if it was better. It keeps what helped, undoes what didn't, and moves on to the next idea.</li></ul>`,ok:"Got it",cancel:null});
  await afterChange();
}
async function bugAnswer(id,ans){
  const r=await api("/api/bugs/answer",{id,answer:ans}); if(!r.ok){toast(r.error||"Failed");return}
  delete bugNo[id];
  if(ans==="better"||ans==="worse"||ans==="same") bugNext[id]={symptom:r.item.symptom,fix:r.next,tried:r.tried,kept:ans==="better"};
  if(ans==="yes"){ if(r.cleanup&&r.cleanup.length){bugClean={fixed:r.item,list:r.cleanup.map(c=>({...c,back:true}))}} else toast("Nice. That change is kept.");
    window._shareAfterFix=r.item.symptom; }
  if(ans==="worse"||ans==="same") toast(`Undone: ${r.item.key} is back to ${r.item.frm}.`);
  await reload(true); bugRender();
  if(window._shareAfterFix&&!bugClean){ const sym=window._shareAfterFix; window._shareAfterFix=null;
    if(await dialog({icon:"🎉",tone:"ok",title:"Fixed! Want to share what worked?",body:"A quick report tells the tuner's maker which fix worked on your PC, so it can be suggested first for others. You'll see everything before it's sent.",ok:"📤 Share report",cancel:"Not now"})) shareReport([sym]); }
}
async function bugTryNext(id){
  const n=bugNext[id]; const r=await api("/api/bugs/apply",{fixes:[{symptom:n.symptom,key:n.fix.key,to:n.fix.to,why:n.fix.why,tried:n.tried,group:n.fix.group,frm:n.fix.frm,label:n.fix.label}]});
  if(!r.ok){toast(r.error||"Failed");return} delete bugNext[id]; await reload(true); bugRender(); toast("Saved. Play a session, then answer here.");
}

// warn if the file changes underneath (launcher / F10)
setInterval(async()=>{if(!S)return;const r=await fetch("/api/state?t="+TOKEN);const j=await r.json();
  if(j.settings_mtime&&Math.abs(j.settings_mtime-S.settings_mtime)>0.5){
    if(!Object.keys(pending).length){S=j;render();toast("settings.ini changed on disk, reloaded")}
    else toast("settings.ini was changed by the launcher or F10 menu. Your unsaved edits are kept and go on top when you save.")}
  else if(JSON.stringify(j.processes)!==JSON.stringify(S.processes)){S.processes=j.processes;chips()}
  if(j.drv&&JSON.stringify(j.drv)!==JSON.stringify(S.drv)){S.drv=j.drv;if(view==="driver"&&!drvPending)render();else navbar()}
  if(S.drv&&S.drv.notice)drvNotice();
},5000);
window.addEventListener("beforeunload",e=>{if(Object.keys(pending).length){e.preventDefault();e.returnValue=""}});
reload(true);
</script></body></html>
'''
ICON_PNG = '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'
ICON_ICO = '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'

IS_WIN = os.name == "nt"
HOME = os.path.expanduser("~")
LOCAL = os.environ.get("LOCALAPPDATA") or os.path.join(HOME, "AppData", "Local")
ROAMING = os.environ.get("APPDATA") or os.path.join(HOME, "AppData", "Roaming")
TUNER_DIR = os.path.join(LOCAL, "SammichTuner")
_OLD_DIR = os.path.join(LOCAL, "VodkaTuner")
if os.path.isdir(_OLD_DIR) and not os.path.exists(TUNER_DIR):
    try:  # keep backups, notes, profiles, stable snapshots and what Auto learned from the old name
        os.rename(_OLD_DIR, TUNER_DIR)
    except OSError:
        try:
            import shutil as _sh
            _sh.copytree(_OLD_DIR, TUNER_DIR, ignore=_sh.ignore_patterns("window", "instance.json"))
        except OSError:
            pass
TITLE_ID = "7952987A"

def now_stamp():
    return datetime.datetime.now().strftime("%Y%m%d-%H%M%S")

def read_text(path, limit=None):
    try:
        with open(path, "rb") as f:
            data = f.read() if limit is None else f.read(limit)
        return data.decode("utf-8-sig", errors="replace")
    except OSError:
        return None

def read_log_tail(path, max_bytes=4_000_000):
    """launcher.log plus, when it's short, the end of launcher.log.1: VODKA 0.8.0+ moves a log over 5 MB to
    launcher.log.1 when the launcher starts, which would otherwise make older sessions vanish."""
    cur = read_tail(path, max_bytes)
    room = max_bytes - len((cur or "").encode("utf-8", "replace"))
    if room > 100_000:
        old = read_tail(path + ".1", room)
        if old:
            cur = old.rstrip("\r\n") + "\n" + (cur or "")
    return cur

def read_tail(path, max_bytes=4_000_000):
    try:
        size = os.path.getsize(path)
        with open(path, "rb") as f:
            if size > max_bytes:
                f.seek(size - max_bytes)
            return f.read().decode("utf-8", errors="replace")
    except OSError:
        return None

def load_json(path, default):
    try:
        with open(path, encoding="utf-8-sig") as f:   # also reads files saved with a byte order mark (Notepad)
            return json.load(f)
    except (OSError, ValueError):
        return default

def save_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)
    os.replace(tmp, path)

# ---------------------------------------------------------------- schema from commented ini
def extract_schema(text):
    """Parse VODKA's self-documenting settings.ini (comments above each key)."""
    out, section, comments = [], None, []
    for line in text.splitlines():
        s = line.strip()
        m = re.match(r"^\[(\w+)\]$", s)
        if m:
            section, comments = m.group(1), []
            continue
        if s.startswith(";"):
            comments.append(s[1:].strip())
            continue
        m = re.match(r"^(\w+)\s*=\s*(.*)$", s)
        if not (m and section):
            continue
        key = m.group(1)
        head = comments[0] if comments else ""
        valline = next((c for c in comments if c.startswith("Values:")), "")
        comments = []
        vm = re.match(r"Values:\s*(.*?)\.\s+Takes effect (.*?)\.(?:\s+(LARP_\w+) wins over it\.)?\s*$", valline)
        if not vm:
            continue
        lm = re.match(r"^(.*?)\.\s+(.*)$", head)
        label, desc = (lm.group(1), lm.group(2)) if lm else (key, head)
        rng = re.match(r"^default,\s*(-?\d+) to (-?\d+)$", vm.group(1))
        values = (["default"] + [str(i) for i in range(int(rng.group(1)), int(rng.group(2)) + 1)]) if rng \
            else [v.strip() for v in vm.group(1).split(",")]
        out.append(dict(key=key, section=section, label=label.rstrip("."), desc=desc, values=values,
                        effect=vm.group(2), env=vm.group(3)))
    return out

# ---------------------------------------------------------------- ini read/write (comment-preserving)
def parse_ini(text):
    values, section = {}, None
    for line in text.splitlines():
        s = line.strip()
        m = re.match(r"^\[(\w+)\]$", s)
        if m:
            section = m.group(1)
            continue
        if s.startswith(";") or not s:
            continue
        m = re.match(r"^(\w+)\s*=\s*(.*?)\s*$", s)
        if m:
            values[m.group(1)] = m.group(2)
    return values

def apply_changes(text, changes, schema_by_key):
    """Change only the `key = value` lines; keep every comment and unknown line."""
    nl = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines()
    done, section_end, section = set(), {}, None
    for i, line in enumerate(lines):
        s = line.strip()
        m = re.match(r"^\[(\w+)\]$", s)
        if m:
            section = m.group(1)
            section_end[section] = i + 1
            continue
        m = re.match(r"^(\s*)(\w+)(\s*=\s*)(.*?)\s*$", line)
        if m and not s.startswith(";"):
            if section:
                section_end[section] = i + 1
            k = m.group(2)
            if k in changes:
                lines[i] = f"{m.group(1)}{k}{m.group(3)}{changes[k]}"
                done.add(k)
    # keys not in the file yet: add them to their section
    pending = {}
    for k, v in changes.items():
        if k in done:
            continue
        sec = schema_by_key.get(k, {}).get("section", "picture")
        pending.setdefault(sec, []).append(f"{k} = {v}")
    for sec, new in pending.items():
        if sec in section_end:
            at = section_end[sec]
            # step back over trailing blank lines of that section
            while at > 0 and not lines[at - 1].strip():
                at -= 1
            lines[at:at] = new
            # shift the later sections' end markers
            for s2, e in section_end.items():
                if e >= at and s2 != sec:
                    section_end[s2] = e + len(new)
            section_end[sec] = at + len(new)
        else:
            if lines and lines[-1].strip():
                lines.append("")
            lines.append(f"[{sec}]")
            lines.extend(new)
            section_end[sec] = len(lines)
    out = nl.join(lines)
    if text.endswith(("\n", "\r\n")) or not text:
        out += nl
    return out

def atomic_write(path, text):
    tmp = path + ".vodkatuner.tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    os.replace(tmp, path)

# ---------------------------------------------------------------- discovery
def launcher_dir():
    # VODKA 0.7.2+ runs "portable" when its own folder holds launcher-config.json or vodka-portable.txt:
    # the config, logs and data then live next to vodka-launcher.exe instead of in AppData
    for d in (os.path.join(LOCAL, "VODKA"), os.path.join(LOCAL, "Programs", "VODKA")):
        if os.path.isfile(os.path.join(d, "vodka-portable.txt")) or os.path.isfile(os.path.join(d, "launcher-config.json")):
            return d
    return os.path.join(ROAMING, "app.skuza.vodka")

def read_launcher_config():
    path = os.path.join(launcher_dir(), "launcher-config.json")
    cfg = load_json(path, None)
    return path if cfg is not None else None, cfg or {}

def candidate_settings(cfg, forced=None):
    cands = []
    def add(p, why):
        p = os.path.normpath(p)
        if all(os.path.normcase(c["path"]) != os.path.normcase(p) for c in cands):
            cands.append(dict(path=p, why=why, exists=os.path.isfile(p),
                              mtime=os.path.getmtime(p) if os.path.isfile(p) else 0))
    if forced:
        add(forced, "chosen with --settings")
    if os.environ.get("LARP_DATA_DIR"):
        add(os.path.join(os.environ["LARP_DATA_DIR"], TITLE_ID, "settings.ini"), "LARP_DATA_DIR")
    dd = (cfg.get("paths") or {}).get("dataDir")
    if dd:
        add(os.path.join(dd, TITLE_ID, "settings.ini"), "launcher's data folder (what Play uses)")
    for base, why in ((os.path.join(launcher_dir(), "data"), "launcher default data folder"),
                      (os.path.join(LOCAL, "larp", "data"), "plain vodka.exe / LarpCity default")):
        for p in glob.glob(os.path.join(base, "*", "settings.ini")):
            add(p, why)
        add(os.path.join(base, TITLE_ID, "settings.ini"), why)
    return cands

def vodka_dir(cfg):
    exe = (cfg.get("paths") or {}).get("larpExe")
    if exe and os.path.isfile(exe):
        return os.path.dirname(exe)
    d = os.path.join(LOCAL, "VODKA")
    return d if os.path.isdir(d) else None

def vodka_version(vdir):
    if not vdir:
        return None
    text = read_text(os.path.join(vdir, "CHANGELOG.md"), 4000) or ""
    m = re.search(r"^##\s*v?(\d+\.\d+\.\d+)", text, re.M)
    return m.group(1) if m else None

def runtimes(vdir):
    if not vdir:
        return {}
    j = lambda *p: os.path.isfile(os.path.join(vdir, *p))
    return dict(d3d12=j("D3D12", "D3D12Core.dll"), dlss=j("dlss", "nvngx_dlss.dll"),
                dlssd=j("dlss", "nvngx_dlssd.dll"), streamline=j("streamline", "sl.interposer.dll"),
                mfg=j("mfg", "MFGUnlocker.dll"), fsr=j("fsr", "amd_fidelityfx_upscaler_dx12.dll"),
                xess=j("xess", "libxess.dll"), xess_fg=j("xess", "libxess_fg.dll") and j("xess", "libxell.dll"),
                sdl3=j("SDL3.dll"), d3d12_mtime=(os.path.getmtime(os.path.join(vdir, "D3D12", "D3D12Core.dll"))
                                                  if j("D3D12", "D3D12Core.dll") else 0))

def run_quiet(args, timeout=6):
    """Run a helper program without letting it hang the tuner: no stdin, output to a temp file."""
    import tempfile
    try:
        flags = 0x08000000 if IS_WIN else 0  # CREATE_NO_WINDOW
        with tempfile.TemporaryFile() as out:
            p = subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.DEVNULL,
                                 creationflags=flags)
            try:
                p.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                p.kill()
                return ""
            out.seek(0)
            return out.read().decode("utf-8", errors="replace")
    except Exception:
        return ""

_gpu_cache = {}
def gpu_info(vdir, hint=""):
    if _gpu_cache and (_gpu_cache.get("name") or not hint):
        return _gpu_cache
    info = dict(name=None, vram_mb=None, driver=None, source=None)
    out = run_quiet(["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader,nounits"], timeout=5)
    if out.strip():
        parts = [p.strip() for p in out.strip().splitlines()[0].split(",")]
        if len(parts) >= 2:
            info.update(name=parts[0], vram_mb=int(float(parts[1])) if parts[1].replace(".", "").isdigit() else None,
                        driver=parts[2] if len(parts) > 2 else None, source="nvidia-smi")
    if not info["name"] and hint:   # LarpCity's play.log: "gpu  NVIDIA GeForce RTX ... , 24138 MB of its own memory"
        m = re.search(r"^gpu\s+((?:NVIDIA|AMD|Intel)[^(\n]+?)\s*\(.*?driver ([^,]+),\s*(\d+) MB of its own memory", hint, re.M)
        if m:
            info.update(name=m.group(1).strip(), driver=m.group(2).strip(), vram_mb=int(m.group(3)), source="runner log")
    if not info["name"]:          # VODKA 0.7+ logs the card it actually uses: works for NVIDIA, AMD and Intel
        a = vodka_adapter()
        if a:
            info.update(a)
    if not info["name"]:
        info.update(registry_gpu())
    if not info["name"] and vdir:
        for log in sorted(glob.glob(os.path.join(vdir, "RTXMFG-*.log")), key=os.path.getmtime, reverse=True):
            m = re.search(r"Display adapter: (NVIDIA[^,\n]+|AMD[^,\n]+|Intel[^,\n]+), driver ([^\n]+?) dated",
                          read_text(log, 20000) or "")
            if m:
                info.update(name=m.group(1).strip(), driver=m.group(2), source=os.path.basename(log))
                break
    name = (info["name"] or "")
    if info["vram_mb"] is None and name:
        # well-known RTX sizes as a fallback; marked as a guess in the UI
        table = {"4090": 24576, "4080": 16384, "4070 Ti SUPER": 16384, "4070 Ti": 12288, "4070": 12288,
                 "4060 Ti": 8192, "4060": 8192, "3090": 24576, "3080 Ti": 12288, "3080": 10240, "3070": 8192,
                 "3060 Ti": 8192, "3060": 12288, "5090": 32768, "5080": 16384, "5070 Ti": 16384, "5070": 12288,
                 "5060 Ti": 16384, "5060": 8192, "2080 Ti": 11264, "2080": 8192, "2070": 8192, "2060": 6144,
                 "9070 XT": 16384, "9070": 16384, "9060 XT": 16384, "7900 XTX": 24576, "7900 XT": 20480,
                 "7900 GRE": 16384, "7800 XT": 16384, "7700 XT": 12288, "7600 XT": 16384, "7600": 8192,
                 "6950 XT": 16384, "6900 XT": 16384, "6800 XT": 16384, "6800": 16384, "6750 XT": 12288,
                 "6700 XT": 12288, "6650 XT": 8192, "6600 XT": 8192, "6600": 8192}
        for k in sorted(table, key=len, reverse=True):
            if k in name:
                info["vram_mb"], info["vram_guess"] = table[k], True
                break
    m = re.search(r"RTX\s*(\d)0", name)
    info["rtx_series"] = int(m.group(1)) * 10 if m else None
    vid = (info.get("vendor_id") or "").lower()
    if vid in ("0x10de", "0x1002", "0x8086"):
        info["vendor"] = {"0x10de": "nvidia", "0x1002": "amd", "0x8086": "intel"}[vid]
    else:
        info["vendor"] = None
    if not info["vendor"]:
      info["vendor"] = "nvidia" if "NVIDIA" in name.upper() else ("amd" if "AMD" in name.upper() or "RADEON" in name.upper()
                                                               else ("intel" if "INTEL" in name.upper() else None))
    if info["vendor"] == "amd":
        m = re.search(r"RX\s*(\d)\d{3}", name)
        info["rdna"] = {"6": 2, "7": 3, "9": 4}.get(m.group(1)) if m else None
    _gpu_cache.update(info)
    return info

def vodka_adapter():
    """The card VODKA picked, from its newest 'selected hardware adapter' log line (launcher.log, then launcher.log.1).
    Before 0.7.7: name="X" vendor=.. device=.. vram_mib=..; 0.7.7+: name=X luid=.. usage=.. driver_umd=.. nvidia=".." vendor=.."""
    base = os.path.join(launcher_dir(), "logs", "launcher.log")
    for log in (base, base + ".1"):
        try:
            with open(log, "rb") as f:
                f.seek(0, 2)
                f.seek(max(0, f.tell() - 16_000_000))
                tail = f.read().decode("utf-8", errors="replace")
        except OSError:
            continue
        lines = [ln for ln in tail.splitlines() if "selected hardware adapter" in ln]
        for ln in reversed(lines):
            rest = ln.split("selected hardware adapter", 1)[1]
            nm = re.search(r'\bname=(?:"([^"]+)"|(.+?))(?= [a-z_]+=)', rest)
            v, d, mb = (re.search(r"\b%s=(\S+)" % k, rest) for k in ("vendor", "device", "vram_mib"))
            if not (nm and v and d and mb and mb.group(1).isdigit()):
                continue
            out = dict(name=(nm.group(1) or nm.group(2)).strip(), vendor_id=v.group(1), device_id=d.group(1),
                       vram_mb=int(mb.group(1)), source="VODKA log")
            nv = re.search(r'\bnvidia="?([\d.]+)', rest)
            if nv:
                out["driver"] = nv.group(1)
            return out
    return None

def registry_gpu():
    """Windows' display driver list: the card with the most video memory (skips basic/virtual adapters)."""
    if not IS_WIN:
        return {}
    try:
        import winreg
        best = {}
        base = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base) as root:
            for i in range(64):
                try:
                    sub = winreg.EnumKey(root, i)
                except OSError:
                    break
                if not sub.isdigit():
                    continue
                try:
                    with winreg.OpenKey(root, sub) as k:
                        def q(n):
                            try:
                                return winreg.QueryValueEx(k, n)[0]
                            except OSError:
                                return None
                        name = q("DriverDesc") or ""
                        mem = q("HardwareInformation.qwMemorySize") or q("HardwareInformation.MemorySize")
                        if isinstance(mem, bytes):
                            mem = int.from_bytes(mem[:8], "little")
                        if not name or "Basic" in name or "Virtual" in name or not mem:
                            continue
                        if int(mem) > best.get("_b", 0):
                            best = dict(_b=int(mem), name=name, vram_mb=int(mem) >> 20, driver=q("DriverVersion"),
                                        source="Windows")
                except OSError:
                    continue
        best.pop("_b", None)
        return best
    except Exception:
        return {}

def larp_env():
    env = {k: v for k, v in os.environ.items() if k.startswith("LARP_")}
    if IS_WIN:
        try:
            import winreg
            for hive, sub in ((winreg.HKEY_CURRENT_USER, r"Environment"),
                              (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment")):
                try:
                    with winreg.OpenKey(hive, sub) as k:
                        i = 0
                        while True:
                            try:
                                n, v, _ = winreg.EnumValue(k, i)
                            except OSError:
                                break
                            if n.upper().startswith("LARP_"):
                                env.setdefault(n.upper(), str(v))
                            i += 1
                except OSError:
                    pass
        except ImportError:
            pass
    return env

def running_processes():
    names = {"vodka.exe": False, "vodka-launcher.exe": False, "larp.exe": False, "larp-znver5.exe": False,
             "larp-launcher.exe": False}
    if IS_WIN:
        out = run_quiet(["tasklist", "/FO", "CSV", "/NH"])
        low = out.lower()
        for n in names:
            names[n] = f'"{n}"' in low
    names["larp.exe"] = names["larp.exe"] or names["larp-znver5.exe"]     # LMB picks the Zen 5 build itself
    return names

# ---------------------------------------------------------------- logs
HITCH_RE = re.compile(r"hitch: frame interval exceeded threshold (.*)")
TS_RE = re.compile(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z)")

def hitch_kind(x):
    """What a long frame was waiting on. VODKA logs the time spent in each stage."""
    comp = {k: v for k, v in x.items() if k.endswith("_ms") and k != "dt_ms"}
    if x.get("making"):
        return "compile"                      # pipelines being built during that frame
    if not comp:
        return "other"
    top = max(comp, key=comp.get)
    if comp[top] < 0.25 * x.get("dt_ms", 0):
        return "other"                        # no stage stands out: game thread / Windows
    if top == "pso_wait_ms":
        return "compile"
    if top in ("prep_ms", "pre_prep_ms", "thin_wait_ms"):
        return "cpu"                          # CPU preparing or translating the frame
    if top == "heapfeed_ms":
        return "memory"
    return "gpu"                              # gpu_wait / present / frame_wait / reflex / dlssfg

def parse_settings_line(line):
    m = re.search(r"settings\s+(.+?(?:settings\.ini|\.toml)): (\d+) of (\d+) options set: (.*?)(?:; fixed by the environment: (.*))?$", line)
    if not m:
        return None
    vals = {}
    for part in m.group(4).split(", "):
        if "=" in part:
            k, v = part.split("=", 1)
            vals[k.strip()] = v.strip()
    env = {}
    for part in (m.group(5) or "").split(", "):
        mm = re.match(r"(\w+)=(.*?) \((LARP_\w+)\)", part.strip())
        if mm:
            env[mm.group(1)] = dict(value=mm.group(2), var=mm.group(3))
    return dict(path=m.group(1), count=int(m.group(2)), total=int(m.group(3)), values=vals, env=env)

def parse_ts(s):
    try:
        return datetime.datetime.strptime(s[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=datetime.timezone.utc).timestamp()
    except ValueError:
        return None

def parse_launcher_log(text):
    runs, cur = [], None
    for line in text.splitlines():
        if "\x1b" in line:
            line = ANSI_RE.sub("", line)
        m = re.match(r"^\[launcher\] (.+?) • (.*)$", line)
        if m:
            cur = dict(kind=m.group(1), exe=m.group(2), start=None, end=None, settings=None, hitches=[],
                       fg_paused={}, errors=[], warns=0, exit=None, finished=False, lines=0,
                       fps=[], vram=[], mem_pressure=0)
            runs.append(cur)
            continue
        if cur is None:
            continue
        cur["lines"] += 1
        m = re.match(r"^\[launcher\] (.+?) (finished|ended with exit code (.*))$", line)
        if m:
            cur["finished"] = True
            cur["exit"] = m.group(3)
            continue
        t = TS_RE.search(line[:60])
        ts = parse_ts(t.group(1)) if t else None
        if ts:
            cur["start"] = cur["start"] or ts
            cur["end"] = ts
        am = ADVISOR_RE.search(line) if "performance advisor" in line else None
        if am:
            cur.setdefault("advisor", []).append((ts, am.group(1), am.group(3), am.group(2)))
        fm5 = re.search(r"last (\d+) s: frames=(\d+)", line)   # VODKA measures the window: usually 5 s
        if fm5 and ts and int(fm5.group(1)) > 0:
            cur["fps"].append((ts, int(fm5.group(2)) / int(fm5.group(1))))
        lf = re.search(r"larp_gpu::host: ([\d.]+) fps, [\d.]+ ms/frame", line)
        if lf and ts:
            cur["fps"].append((ts, float(lf.group(1))))
            dr = re.search(r"(\d+) draws/frame", line)
            if dr:
                cur.setdefault("steady", []).append([ts, float(lf.group(1)), int(dr.group(1)), None])
            bz = re.search(r"the card about (\d+)% busy", line)
            if bz:
                cur.setdefault("busy", []).append((ts, int(bz.group(1))))
        rs = re.search(r"Reflex(?: since the last line)?: (\d+) sleeps before a game tick(?: since the last line)?, ([\d.]+) ms on average", line)
        if rs and ts:
            cur["_sleep"] = (ts, float(rs.group(2)))
            q = cur.get("steady")            # Larp More Better logs it right after the frame rate line, VODKA before
            if q and q[-1][3] is None and 0 <= ts - q[-1][0] < 2:
                q[-1][3] = cur["_sleep"][1]
        if lf and ts and cur.get("steady") and cur.get("_sleep") and ts - cur["_sleep"][0] < 2:
            cur["steady"][-1][3] = cur["_sleep"][1]
        lv = re.search(r"the card's own in use (\d+)[^,]*, its budget (\d+)", line)
        if lv and ts:
            cur["vram"].append((ts, int(lv.group(1)), int(lv.group(2))))
        vm = re.search(r"card_mb=(\d+) budget_mb=(\d+)", line)
        if vm and ts:
            cur["vram"].append((ts, int(vm.group(1)), int(vm.group(2))))
            for k, v in re.findall(r"\b(ram_mb|pc_ram_free_mb|pc_commit_free_mb)=(\d+)", line):
                cur.setdefault("ram", {}).setdefault(k, []).append(int(v))
            dm = {k: int(v) for k, v in re.findall(
                r"\b(moved|dropped|no_room|refused|window_refused|over_target_samples|at_budget_samples|level)=(\d+)", line)}
            # moved / dropped / no_room are running totals for VODKA's texture-heap compaction: textures moved to
            # tidy up the card's texture heaps, cached textures thrown out to make room, and moves refused for lack of room
            sc = cur.setdefault("stream_ctr", {})
            for k in ("moved", "dropped", "no_room"):
                if k in dm:
                    lo, hi = sc.get(k, (dm[k], dm[k]))
                    sc[k] = (min(lo, dm[k]), max(hi, dm[k]))
            # the card itself at or over its budget, or allocations refused
            # (VODKA 0.7.2+: streaming pressure level 3-4 means the card went over its budget and textures lost detail)
            if dm.get("over_target_samples") or dm.get("at_budget_samples") or dm.get("refused") or dm.get("window_refused") \
                    or dm.get("level", 0) >= 3:
                cur["mem_pressure"] += 1
        if "options set:" in line:
            cur["settings"] = parse_settings_line(line)
        if "first settings apply: ours put in:" in line:
            for k, v in re.findall(r"(\w+) \S+ \(the title's ([^)]+)\)", line.split("ours put in:", 1)[1]):
                cur.setdefault("title_defaults", {})[k] = v.strip()
        hm = HITCH_RE.search(line)
        if hm:
            d = {k: float(v) for k, v in re.findall(r"(\w+)=([\d.]+)", hm.group(1))}
            d["ts"] = ts
            cur["hitches"].append(d)
        if "menu: frame_generation " in line:
            cur["_fg_menu"] = True
        # the multiplier that really runs: a runner falls back to 2x when the card can't do more
        fe = re.search(r"DLSS frame generation: on, (\d+) generated to each frame", line)
        if fe:
            cur.setdefault("_fg", {}).setdefault(int(fe.group(1)) + 1, 0)
        # asked and "on" isn't shown: MFG-Unlocker can hold it at its own multiplier
        fe = re.search(r"DLSS frame generation: running .*\bpresented_each=([2-6])\b", line)     # real frame included; 1 = paused
        if fe:
            fg_ = cur.setdefault("_fg", {})
            fg_[int(fe.group(1))] = fg_.get(int(fe.group(1)), 0) + 1
        fe = re.search(r"slfg: fg_state .*\beff_mult=(\d+) .*status=ok", line)
        if fe:
            fg_ = cur.setdefault("_fg", {})
            fg_[int(fe.group(1))] = fg_.get(int(fe.group(1)), 0) + 1
        fm = re.search(r'DLSS frame generation: paused.*?reason="?(\w+)', line)
        if fm:
            cur["fg_paused"][fm.group(1)] = cur["fg_paused"].get(fm.group(1), 0) + 1
        if " ERROR " in line or "panicked" in line:
            msg = re.sub(r"^\[\w+\]\s*\S+\s+ERROR\s+", "", line).strip()[:300]
            if msg not in cur["errors"] and len(cur["errors"]) < 12:
                cur["errors"].append(msg)
        if "warn]" in line or " WARN " in line:
            cur["warns"] += 1
    out = []
    for r in runs:
        seen_fg, own = r.pop("_fg", None) or {}, r.pop("_fg_menu", False)
        eff, sv = max(seen_fg, key=seen_fg.get) if seen_fg else None, (r.get("settings") or {}).get("values") or {}
        ask = re.fullmatch(r"([2-6])x", str(sv.get("frame_generation", "")))
        if eff and eff >= 2 and ask and int(ask.group(1)) != eff:
            sv["frame_generation"] = f"{eff}x"
            if not own:                     # you didn't change it yourself in the F10 menu
                r["fg_asked"] = ask.group(0)
        h = r.pop("hitches")
        dur = (r["end"] - r["start"]) if r["start"] and r["end"] else None
        r["duration_s"] = dur
        r["hitch_count"] = len(h)
        r["hitch_worst_ms"] = max((x.get("dt_ms", 0) for x in h), default=0)
        r["hitches_per_min"] = round(len(h) / (dur / 60), 2) if dur and dur > 30 else None
        # what the hitches waited on most (biggest component per hitch)
        causes = {}
        for x in h:
            comp = {k: v for k, v in x.items() if k.endswith("_ms") and k != "dt_ms"}
            if comp:
                big = max(comp, key=comp.get)
                causes[big] = causes.get(big, 0) + 1
        r["hitch_causes"] = causes
        # numbers for the auto preset: skip the first 3 minutes (shader warm-up, loading)
        warm = (r["start"] or 0) + 180
        fps = sorted(f for t, f in r.pop("fps") if t >= warm)
        r["fps_median"] = fps[len(fps) // 2] if fps else None
        r["fps_low"] = fps[max(0, len(fps) // 10 - 1)] if len(fps) >= 10 else (fps[0] if fps else None)
        bz = sorted(b for t, b in r.pop("busy", []) if t >= warm)
        r["gpu_busy_median"] = bz[len(bz) // 2] if bz else None
        # steady gameplay only: menus and loading draw next to nothing, and the first readings in the world are warm-up
        r.pop("_sleep", None)
        sm = [x for x in r.pop("steady", []) if x[2] >= 1500][3:]
        r["steady_s"] = 5 * len(sm)
        r["steady_fps"] = statistics.median(x[1] for x in sm) if len(sm) >= 5 else None
        slp = [x[3] for x in sm if x[3] is not None]
        # how long Reflex held each frame back: time the CPU had to spare because the graphics card was still busy
        r["reflex_sleep_ms"] = statistics.median(slp) if len(slp) >= 5 else None
        r["hitch_logging"] = r["kind"] != "Play" or "larp.exe" not in (r.get("exe") or "")
        sc = r.pop("stream_ctr", {})
        span = {k: hi - lo for k, (lo, hi) in sc.items()}
        r["stream_drops"] = span.get("dropped", 0)          # cached textures thrown out to make room
        ram = r.pop("ram", {})
        r["game_ram_max_mb"] = max(ram.get("ram_mb") or [0]) or None          # the game's own RAM use
        r["pc_ram_free_min_mb"] = min(ram["pc_ram_free_mb"]) if ram.get("pc_ram_free_mb") else None
        r["pc_commit_free_min_mb"] = min(ram["pc_commit_free_mb"]) if ram.get("pc_commit_free_mb") else None
        r["tex_moved"] = span.get("moved", 0)
        vr = r.pop("vram")
        r["vram_peak_mb"] = max((c for _, c, _ in vr), default=None)
        r["vram_budget_mb"] = max((b for _, _, b in vr), default=None)
        def is_compile(x):
            return hitch_kind(x) == "compile"
        hw_all = [x for x in h if x.get("ts") and x["ts"] >= warm]
        r["compile_hitches_warm"] = sum(1 for x in hw_all if is_compile(x))
        hw = [x for x in hw_all if not is_compile(x)]  # what settings can change
        mix = {}
        for x in hw:
            k_ = hitch_kind(x)
            mix[k_] = mix.get(k_, 0) + 1
        r["hitch_mix"] = mix
        played = (r["end"] - warm) if r["end"] and r["end"] > warm else None
        r["hitches_after_warmup"] = len(hw)
        r["hitches_per_min_warm"] = round(len(hw) / (played / 60), 2) if played and played > 60 else None
        r["big_hitches_warm"] = sum(1 for x in hw if x.get("dt_ms", 0) >= 250)
        out.append(r)
    return out

CRASH_EXPLAIN = [
    (r"0x887E0003|SDK version configuration of the host exe is invalid",
     "D3D12 Agility SDK runtime missing or wrong next to the runner's exe (D3D12_ERROR_INVALID_REDIST). It needs "
     "Agility SDK 1.620.2+ in its D3D12 folder (VODKA: the launcher's Runtimes page).", "setup"),
    (r"0x887A0005|0x887A0006",
     "GPU device removed / hung (driver reset). Past cases in these runners were tied to async compute barriers and "
     "VRAM pressure; also check GPU overclocks and the PC Setup page.", "gpu"),
    (r"0x887A0001", "Invalid D3D12 call (an earlier one was SetResidencyPriority on placed mips, fixed in 0.5.0).", "gpu"),
    (r"os error 1455", "Windows ran out of pagefile / commit memory. Raise the pagefile (PC Setup can do it).", "memory"),
    (r"0xC0000409", "Fail-fast crash; the VODKA launcher links these to WaterTarget, an integrated GPU being used, "
     "or the pagefile.", "crash"),
    (r"0x80000003", "The game's own assertion. Offset +0x2237178 means appdata0.rpf is missing or corrupt.", "game"),
    (r"0xC0000005", "Access violation (memory read/write in the wrong place). Note what you were doing and which "
     "settings you'd just changed.", "crash"),
    (r"eWarnOutOfVRAM|out of video memory|OutOfVRAM", "Ran out of video memory.", "vram"),
    (r"exit code 78\b", "Unsupported GPU (these builds are NVIDIA RTX only).", "setup"),
]

def explain(text):
    for pat, why, kind in CRASH_EXPLAIN:
        if re.search(pat, text, re.I):
            return why, kind
    return None, None

def parse_crashes(path):
    text = read_tail(path, 400_000)
    if not text:
        return []
    out = []
    for block in re.split(r"\n\s*\n", text):
        m = re.search(r"unix time (\d+), process (\d+)", block)
        if not m:
            continue
        code = re.search(r"unhandled exception (0x[0-9a-fA-F]+)", block)
        inner = re.search(r"= (0x[0-9a-fA-F]+) thrown", block)
        said = re.findall(r"title said: (.*)", block)
        why, kind = explain(block)
        out.append(dict(time=int(m.group(1)), pid=int(m.group(2)), code=code.group(1) if code else None,
                        inner=inner.group(1) if inner else None,
                        said=said[:4], why=why, kind=kind, file=path))
    return out

def mfg_issues(vdir):
    res = []
    if not vdir:
        return res
    for log in sorted(glob.glob(os.path.join(vdir, "RTXMFG-*.log")), key=os.path.getmtime, reverse=True)[:2]:
        text = read_tail(log, 600_000) or ""
        ended = "Session end" in text
        faults = [l.strip()[:200] for l in text.splitlines()
                  if re.search(r"first-chance fault|unhandled exception|\bcrash(ed)?\b", l, re.I)
                  and "Session diagnostics" not in l and "build=" not in l][:5]
        res.append(dict(file=os.path.basename(log), mtime=os.path.getmtime(log), clean_exit=ended,
                        faults=faults[:5], dump=os.path.isfile(log.replace(".previous", "").replace(".log", ".crash.dmp"))))
    return res

# ---------------------------------------------------------------- runners (VODKA, LarpCity-style packages)
import hashlib
ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
CURRENT = {"r": None}

def prefs():
    return load_json(os.path.join(TUNER_DIR, "prefs.json"), dict(runner=None, extra_roots=[]))

def save_prefs(p):
    save_json(os.path.join(TUNER_DIR, "prefs.json"), p)

def rdir(runner=None):
    """Each runner keeps its own Auto memory, stable snapshots, history, backups and profiles."""
    r = runner or CURRENT["r"]
    d = os.path.join(TUNER_DIR, "runners", (r or {}).get("id", "none"))
    os.makedirs(os.path.join(d, "backups"), exist_ok=True)
    os.makedirs(os.path.join(d, "profiles"), exist_ok=True)
    return d

def rfile(name, runner=None):
    return os.path.join(rdir(runner), name)

def migrate_single_runner_data():
    """Files from before runner support belonged to VODKA: move them into runners/vodka."""
    vd = os.path.join(TUNER_DIR, "runners", "vodka")
    if os.path.isdir(vd):
        return
    moved = False
    for name in ("auto.json", "stable.json", "history.json", "backups", "profiles"):
        src = os.path.join(TUNER_DIR, name)
        if os.path.exists(src):
            os.makedirs(vd, exist_ok=True)
            try:
                shutil.move(src, os.path.join(vd, name))
                moved = True
            except OSError:
                pass
    return moved

def first_line(path):
    t = read_text(path, 600)
    return (t or "").strip().splitlines()[0].strip() if t and t.strip() else ""

# ---------------------------------------------------------------- DLSS 5 Neural Rendering files for Larp More Better
# LMB doesn't ship nvngx_dlssnr.dll. Before launch it checks the file's Authenticode signature and accepts only
# NVIDIA Corporation (launcher/apps/larp-launcher/src/nvidia.rs, verify + signer). The only NVIDIA-signed DLSS 5 file
# is the FP8 build, which LMB uses on RTX 50 from bin\dlssnr\fp8. RTX 20/30/40 need FP16, and the only FP16 file
# is the unsigned openNR conversion, which LMB refuses ("Condition failed: offset > 0 && size >= 8"). So the tuner
# installs only for RTX 50, and finds and removes unsigned files that would block LMB from starting.
# The signed file and its fingerprint are the ones VODKA's "Get Runtimes" pins (launcher/src-tauri/src/runtimes.rs).
NR_DLL = "nvngx_dlssnr.dll"
NR_DIRS = ("fp8", "fp16", "standard")
NR_FILES = {
    "signed": dict(folder="fp8", vodka_folder="dlss", in_archive="OptiScaler/streamline/nvngx_dlssnr.dll",
                   sha256="2bc19bc09a7b89dd44f73e2ac0108fcc586e2154bdd0830f242f4f040e28789f",
                   label="NVIDIA-signed build (RTX 50)"),
}
NR_ARCHIVE = dict(url="https://github.com/ShyVortex/dlss-unlocked/releases/download/NR-v0.10.11/"
                      "dlss-unlocked-standalone-NR-v0.10.11.zip",
                  sha256="ccdaeed76f8a1cf4247909b11635b79aa23a727012a7baf867c8b4796f7488e4", size=745_405_590)
NR_JOB = {"state": "idle"}

def _pe_has_signature(path):
    """The same structural check LMB runs: a 64-bit PE DLL with a non-empty certificate table. None if unreadable."""
    try:
        with open(path, "rb") as f:
            head = f.read(64)
            if len(head) < 64 or head[:2] != b"MZ":
                return False
            off = int.from_bytes(head[60:64], "little")
            f.seek(off)
            nt = f.read(176)
            if len(nt) < 176 or nt[:6] != b"PE\0\0\x64\x86":
                return False
            c_off = int.from_bytes(nt[168:172], "little")
            c_size = int.from_bytes(nt[172:176], "little")
            return c_off > 0 and c_size >= 8 and c_off + c_size <= os.path.getsize(path)
    except OSError:
        return None

def nr_rejected(r):
    """DLSS 5 files in LMB's folders that LMB will refuse at launch (no signature)."""
    out = []
    for d in NR_DIRS:
        fp = os.path.join(r["root"], "bin", "dlssnr", d, NR_DLL)
        if os.path.isfile(fp) and _pe_has_signature(fp) is False:
            out.append(fp)
    return out

def _sha256_file(path, job=None):
    h = hashlib.sha256()
    total = os.path.getsize(path)
    done = 0
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(4 << 20), b""):
            h.update(chunk)
            done += len(chunk)
            if job is not None:
                job["checked"] = done / total if total else 1
    return h.hexdigest()

def nr_supported(gpu):
    return ((gpu or {}).get("rtx_series") or 0) >= 50

def nr_status(r, gpu):
    """Can LMB use DLSS 5 on this card, is the file in place, and is anything there that would block launch?"""
    if not r or r.get("kind") != "lmb":
        return None
    f = NR_FILES["signed"]
    dest = os.path.join(r["root"], "bin", "dlssnr", f["folder"], NR_DLL)
    installed = os.path.isfile(dest) and bool(_pe_has_signature(dest))
    vroot = vodka_dir(read_launcher_config()[1])
    vsrc = os.path.join(vroot, f["vodka_folder"], NR_DLL) if vroot else None
    nvidia = (gpu or {}).get("vendor") in (None, "nvidia")
    rejected = [os.path.relpath(x, r["root"]) for x in nr_rejected(r)]
    return dict(kind="signed", supported=nr_supported(gpu), label=f["label"], folder=f"bin\\dlssnr\\{f['folder']}",
                installed=installed, rejected=rejected, from_vodka=bool(vsrc and os.path.isfile(vsrc)), nvidia=nvidia,
                download_mb=round(NR_ARCHIVE["size"] / 2**20), job=dict(NR_JOB))

def nr_remove(r):
    """Delete only files LMB would refuse (unsigned). A copy stays in VODKA's own folder if it came from there."""
    if not r or r.get("kind") != "lmb":
        return dict(ok=False, error="Pick Larp More Better first.")
    if running_processes().get("larp.exe"):
        return dict(ok=False, error="Quit the game first.")
    gone = []
    for fp in nr_rejected(r):
        os.remove(fp)
        gone.append(os.path.relpath(fp, r["root"]))
        try:
            os.rmdir(os.path.dirname(fp))
        except OSError:
            pass
    return dict(ok=True, removed=gone)

def _nr_place(src_path, dest, sha, job):
    """Check the fingerprint, then put the file in place without ever leaving a half-written DLL."""
    job.update(state="checking", checked=0)
    if _sha256_file(src_path, job) != sha:
        raise RuntimeError("the file doesn't match the fingerprint VODKA pins for it, so it wasn't installed")
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    tmp = dest + ".sammich-tmp"
    shutil.copyfile(src_path, tmp)
    if _sha256_file(tmp) != sha:
        os.remove(tmp)
        raise RuntimeError("the copy came out different; nothing was changed")
    os.replace(tmp, dest)

def nr_install(r, gpu, source):
    """Background job: copy from VODKA's folder (preferred) or download VODKA's pinned archive."""
    if NR_JOB.get("state") in ("downloading", "checking", "copying", "extracting"):
        return dict(ok=False, error="An install is already running.")
    if not r or r.get("kind") != "lmb":
        return dict(ok=False, error="Pick Larp More Better first.")
    if running_processes().get("larp.exe"):
        return dict(ok=False, error="Quit the game first: it keeps the DLSS files open while it runs.")
    if not nr_supported(gpu):
        return dict(ok=False, error="Larp More Better only accepts NVIDIA-signed DLSS 5 files, and those only exist for RTX 50 cards.")
    kind = "signed"
    f = NR_FILES[kind]
    dest = os.path.join(r["root"], "bin", "dlssnr", f["folder"], NR_DLL)
    NR_JOB.clear()
    NR_JOB.update(state="starting", kind=kind, error=None, done=0, total=0, checked=0, started=time.time())

    def work():
        try:
            if source == "vodka":
                vroot = vodka_dir(read_launcher_config()[1])
                src = os.path.join(vroot or "", f["vodka_folder"], NR_DLL)
                if not os.path.isfile(src):
                    raise RuntimeError("VODKA's copy wasn't found")
                _nr_place(src, dest, f["sha256"], NR_JOB)
            else:
                import urllib.request, zipfile, tempfile
                tmpdir = tempfile.mkdtemp(prefix="sammich-nr-")
                zpath = os.path.join(tmpdir, "nr.zip")
                try:
                    NR_JOB.update(state="downloading", total=NR_ARCHIVE["size"])
                    req = urllib.request.Request(NR_ARCHIVE["url"], headers={"User-Agent": "SammichTuner"})
                    h = hashlib.sha256()
                    with urllib.request.urlopen(req, timeout=60) as resp, open(zpath, "wb") as out:
                        while True:
                            chunk = resp.read(1 << 20)
                            if not chunk:
                                break
                            out.write(chunk)
                            h.update(chunk)
                            NR_JOB["done"] = NR_JOB.get("done", 0) + len(chunk)
                            if NR_JOB["done"] > NR_ARCHIVE["size"] + (1 << 20):
                                raise RuntimeError("the download is bigger than expected, so it was stopped")
                    if h.hexdigest() != NR_ARCHIVE["sha256"]:
                        raise RuntimeError("the download doesn't match the fingerprint VODKA pins for it")
                    NR_JOB.update(state="extracting")
                    with zipfile.ZipFile(zpath) as z:
                        member = next((n for n in z.namelist() if n.replace("\\", "/") == f["in_archive"]), None)
                        if not member:
                            raise RuntimeError("the archive doesn't contain the expected file")
                        part = os.path.join(tmpdir, NR_DLL)
                        with z.open(member) as zin, open(part, "wb") as out:
                            shutil.copyfileobj(zin, out, 4 << 20)
                    _nr_place(part, dest, f["sha256"], NR_JOB)
                finally:
                    shutil.rmtree(tmpdir, ignore_errors=True)
            NR_JOB.update(state="done", finished=time.time())
        except Exception as e:
            NR_JOB.update(state="error", error=str(e))
    threading.Thread(target=work, daemon=True).start()
    return dict(ok=True)

# ---------------------------------------------------------------- Larp More Better (lmb.toml)
SCHEMA_LMB = json.loads(r"""{"schema":[{"key":"upscaler","lmb_section":"graphics","lmb_key":"upscaler","lmb_type":"str","label":"Upscaler","values":["default","off","dlss","fsr","dittosr","xess"],"lmb_default":"dlss","effect":"at once (brief flash)","env":null,"tab":"Graphics","tier":"standard","launcher_only":false,"scope":"quality","auto":true,"desc":"What upscales the picture: NVIDIA DLSS, or AMD FSR (FSR 4 on the AMD cards that have it, else FSR 3.1), in place of the title's own, which renders at two thirds of the output size (off).","cat":"Upscaling & frame generation"},{"key":"upscaler_mode","lmb_section":"graphics","lmb_key":"upscaler_mode","lmb_type":"str","label":"Upscaling quality","values":["default","native","ultra quality","quality","balanced","performance","ultra performance"],"lmb_default":"quality","effect":"at once (brief flash)","env":null,"tab":"Graphics","tier":"standard","launcher_only":false,"scope":"quality","auto":true,"lmb_values":{"ultra quality":"ultra-quality","performance":"perf","ultra performance":"ultra-perf"},"desc":"Render size while DLSS or FSR upscales, each side as a part of the output's: native 1.0 (DLAA under DLSS, Native AA under FSR; Series X only, needs the most VRAM), ultra quality 0.77, quality 0.667, balanced 0.58, performance 0.5, ultra performance 0.333, to the nearest multiple of 16 pixels.","cat":"Upscaling & frame generation"},{"key":"dlss_preset","lmb_section":"graphics","lmb_key":"dlss_preset","lmb_type":"str","label":"DLSS model preset","values":["default","j","k","l","m"],"lmb_default":"default","effect":"at once (brief flash)","env":null,"tab":"Graphics","tier":"standard","launcher_only":false,"scope":"quality","auto":false,"desc":"DLSS model preset. Larp More Better setting (Graphics); game default: default."},{"key":"ray_reconstruction","lmb_section":"graphics","lmb_key":"ray_reconstruction","lmb_type":"bool","label":"Ray Reconstruction","values":["default","off","on"],"lmb_default":"off","effect":"at once (brief flash)","env":null,"tab":"Graphics","tier":"standard","launcher_only":false,"scope":"quality","auto":true,"desc":"Use DLSS to denoise ray-traced reflections and shadows. Requires nvngx_dlssd.dll. The title's spatial filters are configured at startup.","cat":"Upscaling & frame generation"},{"key":"rr_mode","lmb_section":"graphics","lmb_key":"rr_mode","lmb_type":"str","label":"Ray Reconstruction quality","values":["default","native","quality","balanced","perf","ultra-perf"],"lmb_default":"default","effect":"at once (brief flash)","env":null,"tab":"Graphics","tier":"standard","launcher_only":false,"scope":"quality","auto":false,"desc":"Ray Reconstruction quality. Larp More Better setting (Graphics); game default: default."},{"key":"fg_camera","lmb_section":"graphics","lmb_key":"fg_camera","lmb_type":"str","label":"FG camera mode","values":["default","projection","synced","real"],"lmb_default":"projection","effect":"next start","env":null,"tab":"Graphics","tier":"standard","launcher_only":false,"scope":"quality","auto":false,"desc":"FG camera mode. Larp More Better setting (Graphics); game default: projection."},{"key":"fg_backend","lmb_section":"graphics","lmb_key":"fg_backend","lmb_type":"str","label":"Frame generation backend","values":["default","auto","off","dlss_streamline","dlss_ngx","fsr","xess","mvfg"],"lmb_default":"auto","effect":"next start","env":null,"tab":"Graphics","tier":"standard","launcher_only":false,"scope":"quality","auto":false,"desc":"Frame generation backend. Larp More Better setting (Graphics); game default: auto."},{"key":"frame_generation","lmb_section":"graphics","lmb_key":"fg_multiplier","lmb_type":"str","label":"Frame generation multiplier","values":["default","off","2x","3x","4x","5x","6x"],"lmb_default":"off","effect":"at once (brief flash)","env":null,"tab":"Graphics","tier":"standard","launcher_only":false,"scope":"quality","auto":true,"desc":"Pictures generated between the title's frames: one, two or three to each (2x to 4x; FSR is 2x; XeSS is 2x on NVIDIA/AMD and up to 4x on Intel Arc). Needs DLSS, FSR or XeSS upscaling.","cat":"Upscaling & frame generation"},{"key":"latency_mode","lmb_section":"graphics","lmb_key":"latency_mode","lmb_type":"str","label":"Latency mode","values":["default","off","reflex","reflex_boost","frame_warp"],"lmb_default":"reflex","effect":"at once","env":null,"tab":"Graphics","tier":"standard","launcher_only":false,"scope":"quality","auto":false,"desc":"Latency mode. Larp More Better setting (Graphics); game default: reflex."},{"key":"upscaler_sharpening","lmb_section":"graphics","lmb_key":"sharpening","lmb_type":"float","label":"Sharpening","values":["default","0","0.1","0.2","0.3","0.4","0.5","0.6","0.7","0.8","0.9","1"],"lmb_default":"0","effect":"at once","env":null,"tab":"Graphics","tier":"standard","launcher_only":false,"scope":"quality","auto":false,"desc":"Sharpening strength for the upscaled picture (off to 1.0). RCAS or NIS work with DLSS and FSR; CAS with DLSS only.","cat":"Upscaling & frame generation"},{"key":"upscaler_sharpener","lmb_section":"graphics","lmb_key":"sharpen_mode","lmb_type":"str","label":"Sharpening mode","values":["default","nis","cas"],"lmb_default":"cas","effect":"at once","env":null,"tab":"Graphics","tier":"standard","launcher_only":false,"scope":"quality","auto":false,"desc":"Which sharpening filter runs on the upscaled picture: AMD RCAS (default; anti-ringing and denoise), NVIDIA NIS (VODKA 0.8.0+), both with DLSS or FSR, or AMD CAS (micro-contrast, DLSS only). Switches live.","cat":"Upscaling & frame generation"},{"key":"texture_detail","lmb_section":"graphics","lmb_key":"texture_detail","lmb_type":"str","label":"Texture detail","values":["default","full","1 level down","2 levels down"],"lmb_default":"full","effect":"at once","env":null,"tab":"Graphics","tier":"standard","launcher_only":false,"scope":"quality","auto":true,"desc":"Streamed textures one or two levels coarser than the title asks for, at every distance: each level down takes about three quarters off the nearest textures' memory on the card. For a card whose memory fills (the VRAM row of the panel, F9).","cat":"Textures & streaming"},{"key":"texture_bias","lmb_section":"graphics","lmb_key":"texture_bias","lmb_type":"str","label":"Texture LOD bias","values":["default","auto","0","0.25","0.5","0.75","1","1.25","1.5","2"],"lmb_default":"auto","effect":"at once","env":null,"tab":"Graphics","tier":"standard","launcher_only":false,"scope":"quality","auto":false,"desc":"Texture LOD bias. Larp More Better setting (Graphics); game default: auto."},{"key":"rt_ultra","lmb_section":"graphics","lmb_key":"rt_ultra","lmb_type":"str","label":"Ray tracing quality","values":["default","off","auto","crisp","max","raw","rr"],"lmb_default":"off","effect":"next start","env":null,"tab":"Graphics","tier":"standard","launcher_only":false,"scope":"quality","auto":false,"desc":"Ray tracing quality. Larp More Better setting (Graphics); game default: off."},{"key":"motion_blur","lmb_section":"graphics","lmb_key":"motion_blur","lmb_type":"bool","label":"Motion blur","values":["default","off","on"],"lmb_default":"on","effect":"at once (brief flash)","env":null,"tab":"Graphics","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"The title's motion blur.","cat":"Screen effects"},{"key":"depth_of_field","lmb_section":"graphics","lmb_key":"depth_of_field","lmb_type":"bool","label":"Depth of field","values":["default","off","on"],"lmb_default":"on","effect":"at once","env":null,"tab":"Graphics","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"Experimental. Off: no depth-of-field blur, everything stays in focus.","cat":"Screen effects"},{"key":"vignette","lmb_section":"graphics","lmb_key":"vignette","lmb_type":"bool","label":"Screen vignette","values":["default","off","on"],"lmb_default":"on","effect":"at once","env":null,"tab":"Graphics","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"Experimental. Off: the corners of the picture are not darkened (the final pass runs a little slower).","cat":"Screen effects"},{"key":"aim_vignette","lmb_section":"graphics","lmb_key":"aim_vignette","lmb_type":"bool","label":"Aim vignette","values":["default","off","on"],"lmb_default":"on","effect":"next start","env":null,"tab":"Graphics","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"Experimental, game build 1.0.2.1 only. Off: no dark vignette when aiming or moving fast; the exposure then stays as it is too.","cat":"Screen effects"},{"key":"heatwave","lmb_section":"graphics","lmb_key":"heatwave","lmb_type":"bool","label":"Heatwave","values":["default","off","on"],"lmb_default":"on","effect":"next start","env":null,"tab":"Graphics","tier":"standard","launcher_only":false,"scope":"quality","auto":false,"desc":"Heatwave. Larp More Better setting (Graphics); game default: on."},{"key":"view_distance","lmb_section":"graphics","lmb_key":"view_distance","lmb_type":"float","label":"View distance","values":["default","0.75","1","1.25","1.5"],"lmb_default":"1","effect":"next start","env":null,"tab":"Graphics","tier":"standard","launcher_only":false,"scope":"quality","auto":true,"desc":"View distance. Larp More Better setting (Graphics); game default: 1."},{"key":"shadow_soft_shadows","lmb_section":"graphics","lmb_key":"soft_shadows","lmb_type":"str","label":"Soft shadows","values":["default","low","medium","high","ultra"],"lmb_default":"default","effect":"next start","env":null,"tab":"Graphics","tier":"standard","launcher_only":false,"scope":"quality","auto":true,"desc":"Soft shadows.","cat":"Lighting & shadows"},{"key":"lod_scale","lmb_section":"graphics","lmb_key":"lod_scale","lmb_type":"str","label":"Object detail distance","values":["default","0.25","0.5","0.75","1","1.5","2","4"],"lmb_default":"default","effect":"next start","env":null,"tab":"Graphics","tier":"standard","launcher_only":false,"scope":"quality","auto":true,"desc":"Distance scale of object detail.","cat":"Detail & distance"},{"key":"aniso_16","lmb_section":"graphics","lmb_key":"aniso_16","lmb_type":"bool","label":"16x anisotropic filtering","values":["default","off","on"],"lmb_default":"on","effect":"next start","env":null,"tab":"Graphics","tier":"standard","launcher_only":false,"scope":"quality","auto":true,"desc":"16x anisotropic filtering. Larp More Better setting (Graphics); game default: on."},{"key":"hair_tile_shadows","lmb_section":"graphics","lmb_key":"hair_tile_shadows","lmb_type":"bool","label":"Hair tile shadows","values":["default","off","on"],"lmb_default":"on","effect":"next start","env":null,"tab":"Graphics","tier":"standard","launcher_only":false,"scope":"quality","auto":true,"desc":"Hair tile shadows. Larp More Better setting (Graphics); game default: on."},{"key":"tree_tessellation","lmb_section":"graphics","lmb_key":"tree_tessellation","lmb_type":"bool","label":"Tree tessellation","values":["default","off","on"],"lmb_default":"off","effect":"next start","env":null,"tab":"Graphics","tier":"standard","launcher_only":false,"scope":"quality","auto":true,"desc":"Tree tessellation. Larp More Better setting (Graphics); game default: off."},{"key":"rr_rt_blend","lmb_section":"graphics","lmb_key":"rr_rt_blend","lmb_type":"str","label":"RR ray tracing blend","values":["default","off"],"lmb_default":"off","effect":"next start","env":null,"tab":"Graphics","tier":"standard","launcher_only":false,"scope":"quality","auto":false,"desc":"RR ray tracing blend. Larp More Better setting (Graphics); game default: off."},{"key":"directional_shadow_quality","lmb_section":"graphics","lmb_key":"directional_shadow_quality","lmb_type":"str","label":"Sun shadow quality","values":["default","low","medium","high","ultra"],"lmb_default":"default","effect":"next start","env":null,"tab":"Graphics","tier":"standard","launcher_only":false,"scope":"quality","auto":true,"desc":"Quality of the sun's shadows.","cat":"Lighting & shadows"},{"key":"local_shadow_quality","lmb_section":"graphics","lmb_key":"local_shadow_quality","lmb_type":"str","label":"Local shadow quality","values":["default","low","medium","high","ultra"],"lmb_default":"default","effect":"next start","env":null,"tab":"Graphics","tier":"standard","launcher_only":false,"scope":"quality","auto":true,"desc":"Quality of the shadows of local lights.","cat":"Lighting & shadows"},{"key":"volumetrics_quality","lmb_section":"graphics","lmb_key":"volumetrics_quality","lmb_type":"str","label":"Volumetrics quality","values":["default","low","medium","high","ultra"],"lmb_default":"default","effect":"next start","env":null,"tab":"Graphics","tier":"standard","launcher_only":false,"scope":"quality","auto":true,"desc":"Quality of volumetric effects (fog, light shafts).","cat":"Water, fog & particles"},{"key":"reflection_quality","lmb_section":"graphics","lmb_key":"reflection_quality","lmb_type":"str","label":"Reflection quality","values":["default","low","medium","high","ultra"],"lmb_default":"default","effect":"next start","env":null,"tab":"Graphics","tier":"standard","launcher_only":false,"scope":"quality","auto":true,"desc":"Quality of reflections.","cat":"Ray tracing & reflections"},{"key":"water_quality","lmb_section":"graphics","lmb_key":"water_quality","lmb_type":"str","label":"Water quality","values":["default","low","medium","high","ultra"],"lmb_default":"default","effect":"next start","env":null,"tab":"Graphics","tier":"standard","launcher_only":false,"scope":"quality","auto":true,"desc":"Quality of water.","cat":"Water, fog & particles"},{"key":"scaling_mode","lmb_section":"graphics","lmb_key":"scaling_mode","lmb_type":"str","label":"Title render scale","values":["default","1/1","1/2","2/3","3/4","4/5","5/6","7/8","9/10","11/12","14/15","29/30"],"lmb_default":"default","effect":"at once (brief flash)","env":null,"tab":"Graphics","tier":"standard","launcher_only":false,"scope":"quality","auto":false,"desc":"The title's own render size as a part of the output size; while DLSS or FSR upscales its size is used instead.","cat":"Upscaling & frame generation"},{"key":"taa","lmb_section":"graphics","lmb_key":"taa","lmb_type":"str","label":"Temporal anti-aliasing","values":["default","0","1","2"],"lmb_default":"default","effect":"at once (brief flash)","env":null,"tab":"Graphics","tier":"standard","launcher_only":false,"scope":"quality","auto":false,"desc":"The title's temporal anti-aliasing: 0 turns it off, above 0 on (1 is the title's default).","cat":"Upscaling & frame generation"},{"key":"gamma","lmb_section":"display","lmb_key":"gamma","lmb_type":"int","label":"Gamma","values":["default","0","1","2","3","4","5","6","7","8","9","10","11","12","13","14","15","16","17","18","19","20","21","22","23","24","25","26","27","28","29","30"],"lmb_default":"15","effect":"at once","env":null,"tab":"Graphics","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"The picture's gamma, 2.4 at the title's default of 15 (gamma x 0.0533 + 1.6).","cat":"Display"},{"key":"motion_blur_scale","lmb_section":"graphics","lmb_key":"motion_blur_scale","lmb_type":"float","label":"Motion blur strength","values":["default","0.25","0.5","0.75","1","1.5","2"],"lmb_default":"1","effect":"at once","env":null,"tab":"Graphics","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"Strength of the motion blur, a factor on its length (the title's default is 1).","cat":"Screen effects"},{"key":"motion_blur_limit","lmb_section":"graphics","lmb_key":"motion_blur_limit","lmb_type":"float","label":"Motion blur limit","values":["default","4","8","12","16","24","32"],"lmb_default":"16","effect":"at once","env":null,"tab":"Graphics","tier":"standard","launcher_only":false,"scope":"quality","auto":false,"desc":"Longest blur, the limit of the motion blur's length (the title's default is 16).","cat":"Screen effects"},{"key":"window_mode","lmb_section":"display","lmb_key":"window_mode","lmb_type":"str","label":"Window mode","values":["default","borderless","fullscreen","windowed"],"lmb_default":"borderless","effect":"at once","env":null,"tab":"Display","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"Window mode. Larp More Better setting (Display); game default: borderless."},{"key":"frame_pacing","lmb_section":"display","lmb_key":"frame_pacing","lmb_type":"str","label":"Frame pacing","values":["default","manual","auto_vrr"],"lmb_default":"manual","effect":"next start","env":null,"tab":"Display","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"Frame pacing. Larp More Better setting (Display); game default: manual."},{"key":"frame_rate","lmb_section":"display","lmb_key":"frame_rate","lmb_type":"int","label":"Frame rate cap","values":["default","30","40","45","50","60","72","90","120","144","165","240"],"lmb_default":"0","effect":"at once","env":null,"tab":"Display","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":true,"desc":"Frames a second the title aims for: the frame interval it asks for and the least step of its game clock.","cat":"Display"},{"key":"vsync","lmb_section":"display","lmb_key":"vsync","lmb_type":"bool","label":"VSync","values":["default","off","on"],"lmb_default":"off","effect":"at once","env":null,"tab":"Display","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"VSync. Larp More Better setting (Display); game default: off."},{"key":"no_tearing","lmb_section":"display","lmb_key":"no_tearing","lmb_type":"bool","label":"Disable tearing","values":["default","off","on"],"lmb_default":"off","effect":"next start","env":null,"tab":"Display","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"Disable tearing. Larp More Better setting (Display); game default: off."},{"key":"sync_interval","lmb_section":"display","lmb_key":"sync_interval","lmb_type":"int","label":"Sync interval","values":["default","0","1","2","3","4"],"lmb_default":"0","effect":"at once (brief flash)","env":null,"tab":"Display","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"Display refreshes a frame; it sets the frame rate only while the frame-rate cap is 0.","cat":"Display"},{"key":"background_fps","lmb_section":"display","lmb_key":"background_fps","lmb_type":"int","label":"Background FPS","values":["default","0","10","15","30","60"],"lmb_default":"30","effect":"next start","env":null,"tab":"Display","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"Background FPS. Larp More Better setting (Display); game default: 30."},{"key":"hdr","lmb_section":"display","lmb_key":"hdr","lmb_type":"bool","label":"HDR output","values":["default","off","on"],"lmb_default":"off","effect":"next start","env":null,"tab":"Display","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"HDR10 output (BT.2020 PQ). Requires Windows HDR turned on for your display; falls back cleanly to SDR otherwise.","cat":"Display"},{"key":"hdr_auto","lmb_section":"display","lmb_key":"hdr_auto","lmb_type":"bool","label":"Automatic HDR detection","values":["default","off","on"],"lmb_default":"on","effect":"next start","env":null,"tab":"Display","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"Automatic HDR detection. Larp More Better setting (Display); game default: on."},{"key":"hdr_tonemap","lmb_section":"display","lmb_key":"hdr_tonemap","lmb_type":"str","label":"HDR tone mapping","values":["default","vanilla","off","renodrt","renodx","psychov","aces","dice","reinhard"],"lmb_default":"vanilla","effect":"at once","env":null,"tab":"Display","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"HDR tone mapping. Larp More Better setting (Display); game default: vanilla."},{"key":"hdr_peak_nits","lmb_section":"display","lmb_key":"hdr_peak_nits","lmb_type":"int","label":"HDR peak brightness","values":["default","400","600","800","1000","1400","2000","4000"],"lmb_default":"0","effect":"at once","env":null,"tab":"Display","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"HDR peak brightness. Larp More Better setting (Display); game default: 0."},{"key":"hdr_paper_white","lmb_section":"display","lmb_key":"hdr_paper_white","lmb_type":"int","label":"HDR paper white","values":["default","80","100","150","203","250","300","400","500"],"lmb_default":"203","effect":"at once","env":null,"tab":"Display","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"Brightness of the HUD, the game's menus and the F9 and F10 overlays in HDR, in nits. The default is 150. Only matters with HDR10 on.","cat":"Display"},{"key":"hdr_brightness","lmb_section":"display","lmb_key":"hdr_brightness","lmb_type":"float","label":"HDR brightness","values":["default","0.25","0.5","0.55","0.60","0.65","0.70","0.75","0.80","0.85","0.90","0.95","1","1.05","1.10","1.15","1.20","1.25","1.30","1.35","1.40","1.45","1.50","1.55","1.60","1.65","1.70","1.75","1.80","1.85","1.90","1.95","2","2.5","3","4"],"lmb_default":"1","effect":"at once","env":null,"tab":"Display","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"Overall brightness of the picture in HDR. Highlights stay under the peak brightness. The game's default is 50. Only matters with HDR10 on.","cat":"Display"},{"key":"kbm_enabled","lmb_section":"controls","lmb_key":"kbm_enabled","lmb_type":"bool","label":"Keyboard and mouse","values":["default","off","on"],"lmb_default":"on","effect":"at once","env":null,"tab":"Controls","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"Keyboard and mouse. Larp More Better setting (Controls); game default: on."},{"key":"keyboard_driving","lmb_section":"controls","lmb_key":"keyboard_driving","lmb_type":"bool","label":"Keyboard driving","values":["default","off","on"],"lmb_default":"off","effect":"at once","env":null,"tab":"Controls","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"Keyboard driving. Larp More Better setting (Controls); game default: off."},{"key":"mixed_input","lmb_section":"controls","lmb_key":"mixed_input","lmb_type":"bool","label":"Mixed input","values":["default","off","on"],"lmb_default":"on","effect":"next start","env":null,"tab":"Controls","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"Mixed input. Larp More Better setting (Controls); game default: on."},{"key":"prompts","lmb_section":"controls","lmb_key":"prompts","lmb_type":"str","label":"Button prompts","values":["default","auto","xbox","playstation","steam","keys"],"lmb_default":"auto","effect":"at once","env":null,"tab":"Controls","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"Button prompts. Larp More Better setting (Controls); game default: auto."},{"key":"preset","lmb_section":"controls","lmb_key":"preset","lmb_type":"str","label":"Keyboard and mouse preset","values":["default","classic","vodka","custom"],"lmb_default":"default","effect":"at once","env":null,"tab":"Controls","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"Keyboard and mouse preset. Larp More Better setting (Controls); game default: default."},{"key":"first_person","lmb_section":"controls","lmb_key":"first_person","lmb_type":"bool","label":"First person","values":["default","off","on"],"lmb_default":"off","effect":"at once","env":null,"tab":"Controls","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"Switches to the character's view on foot and while driving. F7 also toggles it. Game build 1.0.2.1 only.","cat":"World & CPU load"},{"key":"pad_first_person","lmb_section":"controls","lmb_key":"pad_first_person","lmb_type":"str","label":"First-person shortcut","values":["default","square_dpad_down","off","stick_clicks","steam_grip"],"lmb_default":"off","effect":"at once","env":null,"tab":"Controls","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"First-person shortcut. Larp More Better setting (Controls); game default: off."},{"key":"ds_haptics","lmb_section":"controls","lmb_key":"ds_haptics","lmb_type":"bool","label":"DualSense haptics","values":["default","off","on"],"lmb_default":"on","effect":"at once","env":null,"tab":"Controls","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"DualSense haptics. Larp More Better setting (Controls); game default: on."},{"key":"ds_ps5_feel","lmb_section":"controls","lmb_key":"ds_ps5_feel","lmb_type":"str","label":"DualSense PS5 feel","values":["default","auto","on","off"],"lmb_default":"auto","effect":"next start","env":null,"tab":"Controls","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"DualSense PS5 feel. Larp More Better setting (Controls); game default: auto."},{"key":"ds_haptics_gain","lmb_section":"controls","lmb_key":"ds_haptics_gain","lmb_type":"int","label":"DualSense haptics gain","values":["default","-12","-11","-10","-9","-8","-7","-6","-5","-4","-3","-2","-1","0","1","2","3","4","5","6","7","8","9","10","11","12"],"lmb_default":"0","effect":"next start","env":null,"tab":"Controls","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"DualSense haptics gain. Larp More Better setting (Controls); game default: 0."},{"key":"ds_triggers","lmb_section":"controls","lmb_key":"ds_triggers","lmb_type":"bool","label":"DualSense adaptive triggers","values":["default","off","on"],"lmb_default":"on","effect":"at once","env":null,"tab":"Controls","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"DualSense adaptive triggers. Larp More Better setting (Controls); game default: on."},{"key":"ds_trigger_strength","lmb_section":"controls","lmb_key":"ds_trigger_strength","lmb_type":"int","label":"DualSense trigger strength","values":["default","0","10","20","30","40","50","60","70","80","90","100"],"lmb_default":"100","effect":"next start","env":null,"tab":"Controls","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"DualSense trigger strength. Larp More Better setting (Controls); game default: 100."},{"key":"ds_trigger_rumble","lmb_section":"controls","lmb_key":"ds_trigger_rumble","lmb_type":"bool","label":"DualSense trigger rumble","values":["default","off","on"],"lmb_default":"on","effect":"next start","env":null,"tab":"Controls","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"DualSense trigger rumble. Larp More Better setting (Controls); game default: on."},{"key":"ds_speaker","lmb_section":"controls","lmb_key":"ds_speaker","lmb_type":"bool","label":"DualSense speaker","values":["default","off","on"],"lmb_default":"on","effect":"next start","env":null,"tab":"Controls","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"DualSense speaker. Larp More Better setting (Controls); game default: on."},{"key":"ds_speaker_gain","lmb_section":"controls","lmb_key":"ds_speaker_gain","lmb_type":"int","label":"DualSense speaker gain","values":["default","-12","-11","-10","-9","-8","-7","-6","-5","-4","-3","-2","-1","0","1","2","3","4","5","6","7","8","9","10","11","12"],"lmb_default":"0","effect":"next start","env":null,"tab":"Controls","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"DualSense speaker gain. Larp More Better setting (Controls); game default: 0."},{"key":"ds_police_radio","lmb_section":"controls","lmb_key":"ds_police_radio","lmb_type":"bool","label":"DualSense police radio","values":["default","off","on"],"lmb_default":"on","effect":"next start","env":null,"tab":"Controls","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"DualSense police radio. Larp More Better setting (Controls); game default: on."},{"key":"ds_lightbar","lmb_section":"controls","lmb_key":"ds_lightbar","lmb_type":"bool","label":"DualSense lightbar","values":["default","off","on"],"lmb_default":"on","effect":"next start","env":null,"tab":"Controls","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"DualSense lightbar. Larp More Better setting (Controls); game default: on."},{"key":"ds_touchpad_map","lmb_section":"controls","lmb_key":"ds_touchpad_map","lmb_type":"bool","label":"DualSense touchpad map","values":["default","off","on"],"lmb_default":"on","effect":"at once","env":null,"tab":"Controls","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"DualSense touchpad map. Larp More Better setting (Controls); game default: on."},{"key":"perf_overlay","lmb_section":"ui","lmb_key":"perf_overlay","lmb_type":"str","label":"Performance HUD","values":["default","off","mini","medium"],"lmb_default":"mini","effect":"at once","env":null,"tab":"Display","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"Performance HUD. Larp More Better setting (Display); game default: mini."},{"key":"perf_overlay_style","lmb_section":"ui","lmb_key":"perf_overlay_style","lmb_type":"str","label":"FPS monitor style","values":["default","modern","classic"],"lmb_default":"modern","effect":"at once","env":null,"tab":"Display","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"FPS monitor style. Larp More Better setting (Display); game default: modern."},{"key":"panel_corner","lmb_section":"ui","lmb_key":"panel_corner","lmb_type":"str","label":"HUD corner","values":["default","top-left","top-center","top-right","bottom-left","bottom-right"],"lmb_default":"top-right","effect":"at once","env":null,"tab":"Display","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"HUD corner. Larp More Better setting (Display); game default: top-right."},{"key":"hud_specs","lmb_section":"ui","lmb_key":"hud_specs","lmb_type":"bool","label":"HUD hardware specs","values":["default","off","on"],"lmb_default":"off","effect":"next start","env":null,"tab":"Display","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"HUD hardware specs. Larp More Better setting (Display); game default: off."},{"key":"shader_toast","lmb_section":"ui","lmb_key":"shader_toast","lmb_type":"bool","label":"Shader notification","values":["default","off","on"],"lmb_default":"on","effect":"at once","env":null,"tab":"Display","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"Shader notification. Larp More Better setting (Display); game default: on."},{"key":"reduce_motion","lmb_section":"ui","lmb_key":"reduce_motion","lmb_type":"bool","label":"Reduce motion","values":["default","off","on"],"lmb_default":"off","effect":"at once","env":null,"tab":"Display","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"Reduce motion. Larp More Better setting (Display); game default: off."},{"key":"boot_hint","lmb_section":"ui","lmb_key":"boot_hint","lmb_type":"bool","label":"Startup shortcut hint","values":["default","off","on"],"lmb_default":"on","effect":"at once","env":null,"tab":"Display","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"Startup shortcut hint. Larp More Better setting (Display); game default: on."},{"key":"pad_chord","lmb_section":"ui","lmb_key":"pad_chord","lmb_type":"bool","label":"Controller overlay shortcut","values":["default","off","on"],"lmb_default":"on","effect":"at once","env":null,"tab":"Display","tier":"standard","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"Controller overlay shortcut. Larp More Better setting (Display); game default: on."},{"key":"neural_rendering","lmb_section":"graphics","lmb_key":"dlss_nr","lmb_type":"bool","label":"DLSS 5 Neural Rendering","values":["default","off","on"],"lmb_default":"off","effect":"next start","env":null,"tab":"Experimental","tier":"experimental","launcher_only":false,"scope":"quality","auto":false,"desc":"Experimental, off by default. Redraws lighting and detail with NVIDIA's neural model. Costs fps and video memory. Needs native Windows, an upscaler, and the Neural Rendering download from VODKA's Get Runtimes (System). RTX 50 uses NVIDIA's signed runtime; RTX 20/30/40 use a hash-pinned openNR loader and NVIDIA driver 610.88+.","cat":"Upscaling & frame generation"},{"key":"dlss_nr_intensity","lmb_section":"graphics","lmb_key":"dlss_nr_intensity","lmb_type":"int","label":"DLSS 5 NR intensity","values":["default","0","10","20","30","40","50","60","70","80","90","100"],"lmb_default":"100","effect":"next start","env":null,"tab":"Experimental","tier":"experimental","launcher_only":false,"scope":"quality","auto":false,"desc":"DLSS 5 NR intensity. Larp More Better setting (Experimental, experimental); game default: 100."},{"key":"dlss_nr_structure","lmb_section":"graphics","lmb_key":"dlss_nr_structure","lmb_type":"int","label":"DLSS 5 NR structure","values":["default","0","10","20","30","40","50","60","70","80","90","100"],"lmb_default":"50","effect":"next start","env":null,"tab":"Experimental","tier":"experimental","launcher_only":false,"scope":"quality","auto":false,"desc":"DLSS 5 NR structure. Larp More Better setting (Experimental, experimental); game default: 50."},{"key":"dlss_nr_tone","lmb_section":"graphics","lmb_key":"dlss_nr_tone","lmb_type":"int","label":"DLSS 5 NR tone","values":["default","0","10","20","30","40","50","60","70","80","90","100"],"lmb_default":"50","effect":"next start","env":null,"tab":"Experimental","tier":"experimental","launcher_only":false,"scope":"quality","auto":false,"desc":"DLSS 5 NR tone. Larp More Better setting (Experimental, experimental); game default: 50."},{"key":"dlss_nr_skin","lmb_section":"graphics","lmb_key":"dlss_nr_skin","lmb_type":"int","label":"DLSS 5 NR skin","values":["default","0","10","20","30","40","50","60","70","80","90","100"],"lmb_default":"50","effect":"next start","env":null,"tab":"Experimental","tier":"experimental","launcher_only":false,"scope":"quality","auto":false,"desc":"DLSS 5 NR skin. Larp More Better setting (Experimental, experimental); game default: 50."},{"key":"dlss_nr_build","lmb_section":"graphics","lmb_key":"dlss_nr_build","lmb_type":"str","label":"DLSS 5 model build","values":["default","auto","fp8","fp16"],"lmb_default":"auto","effect":"next start","env":null,"tab":"Experimental","tier":"experimental","launcher_only":false,"scope":"quality","auto":false,"desc":"DLSS 5 model build. Larp More Better setting (Experimental, experimental); game default: auto."},{"key":"rt_gi_ultra","lmb_section":"graphics","lmb_key":"rt_gi_ultra","lmb_type":"bool","label":"Ultra ray-traced GI","values":["default","off","on"],"lmb_default":"off","effect":"next start","env":null,"tab":"Experimental","tier":"experimental","launcher_only":false,"scope":"quality","auto":false,"desc":"Ultra ray-traced GI. Larp More Better setting (Experimental, experimental); game default: off."},{"key":"rr_raw","lmb_section":"graphics","lmb_key":"rr_raw","lmb_type":"bool","label":"Beer RR (Raw Reflections)","values":["default","off","on"],"lmb_default":"off","effect":"next start","env":null,"tab":"Experimental","tier":"experimental","launcher_only":false,"scope":"quality","auto":false,"desc":"Beer RR (Raw Reflections). Larp More Better setting (Experimental, experimental); game default: off."},{"key":"frame_warp_with_fg","lmb_section":"graphics","lmb_key":"frame_warp_with_fg","lmb_type":"bool","label":"Allow Frame Warp with frame generation","values":["default","off","on"],"lmb_default":"off","effect":"next start","env":null,"tab":"Experimental","tier":"experimental","launcher_only":false,"scope":"quality","auto":false,"desc":"Allow Frame Warp with frame generation. Larp More Better setting (Experimental, experimental); game default: off."},{"key":"mfg_unlocker","lmb_section":"graphics","lmb_key":"mfg_unlocker","lmb_type":"str","label":"MFG Unlocker","values":["default","auto","off"],"lmb_default":"auto","effect":"next start","env":null,"tab":"Experimental","tier":"experimental","launcher_only":false,"scope":"quality","auto":false,"desc":"MFG Unlocker. Larp More Better setting (Experimental, experimental); game default: auto."},{"key":"first_person_fov","lmb_section":"controls","lmb_key":"first_person_fov","lmb_type":"int","label":"First-person FOV (Experimental)","values":["default","0","60","65","70","75","80","85","90","95","100","105","110","115","120"],"lmb_default":"0","effect":"at once","env":null,"tab":"Experimental","tier":"experimental","launcher_only":false,"scope":"userpersonal","auto":false,"desc":"Base horizontal field of view in first person, at 16:9. Zooming still works.","cat":"Display"},{"key":"weather_fix","lmb_section":"graphics","lmb_key":"weather_fix","lmb_type":"bool","label":"Weather fix","values":["default","off","on"],"lmb_default":"on","effect":"next start","env":null,"tab":"Experimental","tier":"experimental","launcher_only":false,"scope":"quality","auto":false,"desc":"Weather fix. Larp More Better setting (Experimental, experimental); game default: on."},{"key":"rain_fix","lmb_section":"graphics","lmb_key":"rain_fix","lmb_type":"bool","label":"Rain fix","values":["default","off","on"],"lmb_default":"on","effect":"at once","env":null,"tab":"Experimental","tier":"experimental","launcher_only":false,"scope":"quality","auto":false,"desc":"Opt-in fix that turns seasonal wet weather into proper falling rain and keeps rain matched to the weather. Default follows the launcher's toggle; On or Off overrides it at once. Missions and cutscenes keep their own weather.","cat":"Water, fog & particles"},{"key":"water_disturber_order","lmb_section":"graphics","lmb_key":"water_disturber_order","lmb_type":"bool","label":"Water disturber order","values":["default","off","on"],"lmb_default":"on","effect":"next start","env":null,"tab":"Experimental","tier":"experimental","launcher_only":false,"scope":"quality","auto":false,"desc":"Water disturber order. Larp More Better setting (Experimental, experimental); game default: on."},{"key":"console","lmb_section":"meta","lmb_key":"console","lmb_type":"str","label":"Console base profile","values":["default","series-x","series-s"],"lmb_default":"series-x","effect":"next start","env":null,"tab":"Launcher","tier":"standard","launcher_only":true,"scope":"quality","auto":false,"desc":"Console base profile. Larp More Better setting (Launcher); game default: series-x."},{"key":"low_memory","lmb_section":"graphics","lmb_key":"low_memory","lmb_type":"str","label":"Memory mode","values":["default","auto","on","off"],"lmb_default":"auto","effect":"next start","env":null,"tab":"Launcher","tier":"standard","launcher_only":true,"scope":"quality","auto":false,"desc":"Memory mode. Larp More Better setting (Launcher); game default: auto."},{"key":"prewarm_tier","lmb_section":"graphics","lmb_key":"prewarm_tier","lmb_type":"str","label":"Shader prewarm","values":["default","full","essential","fast","off"],"lmb_default":"full","effect":"next start","env":null,"tab":"Launcher","tier":"standard","launcher_only":true,"scope":"userpersonal","auto":false,"desc":"Shader prewarm. Larp More Better setting (Launcher); game default: full."},{"key":"vram_limit","lmb_section":"graphics","lmb_key":"vram_limit","lmb_type":"str","label":"VRAM cap","values":["default","off","50","55","60","65","70","75","80","85","90","95"],"lmb_default":"off","effect":"next start","env":null,"tab":"Launcher","tier":"standard","launcher_only":true,"scope":"quality","auto":false,"desc":"VRAM cap. Larp More Better setting (Launcher); game default: off."},{"key":"shader_replace","lmb_section":"graphics","lmb_key":"shader_replace","lmb_type":"str","label":"Shader replacements","values":["default","auto","on","off"],"lmb_default":"auto","effect":"next start","env":null,"tab":"Launcher","tier":"standard","launcher_only":true,"scope":"userpersonal","auto":false,"desc":"Shader replacements. Larp More Better setting (Launcher); game default: auto."},{"key":"ui_half","lmb_section":"graphics","lmb_key":"ui_half","lmb_type":"str","label":"HUD and UI resolution","values":["default","off"],"lmb_default":"default","effect":"next start","env":null,"tab":"Launcher","tier":"standard","launcher_only":true,"scope":"quality","auto":false,"desc":"HUD and UI resolution. Larp More Better setting (Launcher); game default: default."},{"key":"ambient_lighting_quality","lmb_section":"raw_block","lmb_key":"ambient_lighting_quality","lmb_type":"str","label":"Ambient lighting quality","values":["default","low","medium","high","ultra"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Ambient lighting quality. A raw engine setting (untested)."},{"key":"global_illumination_quality","lmb_section":"raw_block","lmb_key":"global_illumination_quality","lmb_type":"str","label":"Global illumination quality","values":["default","low","medium","high","ultra"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Quality of the global illumination.","cat":"Lighting & shadows"},{"key":"graphics_quality_preset","lmb_section":"raw_block","lmb_key":"graphics_quality_preset","lmb_type":"str","label":"Graphics quality preset","values":["default","0","1","2","3"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"The title's graphics preset number; no reader of it was found.","cat":"World & CPU load"},{"key":"lighting_quality","lmb_section":"raw_block","lmb_key":"lighting_quality","lmb_type":"str","label":"Lighting quality","values":["default","low","medium","high","ultra"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Quality of the lighting.","cat":"Lighting & shadows"},{"key":"mirror_quality","lmb_section":"raw_block","lmb_key":"mirror_quality","lmb_type":"str","label":"Mirror quality","values":["default","low","medium","high","ultra"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Quality of mirror reflections.","cat":"Ray tracing & reflections"},{"key":"particle_quality","lmb_section":"raw_block","lmb_key":"particle_quality","lmb_type":"str","label":"Particle quality","values":["default","low","medium","high","ultra"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Quality of particles.","cat":"Water, fog & particles"},{"key":"subsurface_scatter_quality","lmb_section":"raw_block","lmb_key":"subsurface_scatter_quality","lmb_type":"str","label":"Subsurface scattering","values":["default","low","medium","high","ultra"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Quality of subsurface scattering (skin and the like).","cat":"Lighting & shadows"},{"key":"tessellation","lmb_section":"raw_block","lmb_key":"tessellation","lmb_type":"str","label":"Tessellation","values":["default","low","medium","high","ultra"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Tessellation level.","cat":"Detail & distance"},{"key":"texture_quality","lmb_section":"raw_block","lmb_key":"texture_quality","lmb_type":"str","label":"Texture quality","values":["default","low","medium","high","ultra"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Texture quality; no reader of it was found.","cat":"Textures & streaming"},{"key":"async_compute_enabled","lmb_section":"raw_block","lmb_key":"async_compute_enabled","lmb_type":"bool","label":"Asynchronous compute","values":["default","off","on"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Lets the title run work on its asynchronous compute queue.","cat":"Engine internals"},{"key":"alpha_transmission","lmb_section":"raw_block","lmb_key":"alpha_transmission","lmb_type":"str","label":"Light through thin surfaces","values":["default","low","medium","high","ultra"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Quality of light through thin surfaces (leaves, cloth).","cat":"Lighting & shadows"},{"key":"bvh_quality","lmb_section":"raw_block","lmb_key":"bvh_quality","lmb_type":"str","label":"Ray-tracing structure quality","values":["default","low","medium","high","ultra","ultra+"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Quality of the ray-tracing structures.","cat":"Ray tracing & reflections"},{"key":"damage_models_enabled","lmb_section":"raw_block","lmb_key":"damage_models_enabled","lmb_type":"bool","label":"Damage models","values":["default","off","on"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Damage models of vehicles and objects.","cat":"World & CPU load"},{"key":"decal_quality","lmb_section":"raw_block","lmb_key":"decal_quality","lmb_type":"str","label":"Decal quality","values":["default","low","medium","high","ultra"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Quality of decals.","cat":"Detail & distance"},{"key":"decoration_resolution_shift","lmb_section":"raw_block","lmb_key":"decoration_resolution_shift","lmb_type":"str","label":"Decoration texture shift","values":["default","0","1","2","3"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Resolution of decoration textures, as a power-of-two shift down.","cat":"Textures & streaming"},{"key":"deepsurface_quality","lmb_section":"raw_block","lmb_key":"deepsurface_quality","lmb_type":"str","label":"Deep surface quality","values":["default","low","medium","high","ultra"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Quality of deep surfaces (snow, mud, sand that deforms).","cat":"Detail & distance"},{"key":"directional_screen_space_shadow_quality","lmb_section":"raw_block","lmb_key":"directional_screen_space_shadow_quality","lmb_type":"str","label":"Sun screen-space shadows","values":["default","0","1","2","3"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Quality of the sun's screen-space shadows.","cat":"Lighting & shadows"},{"key":"fur_display_quality","lmb_section":"raw_block","lmb_key":"fur_display_quality","lmb_type":"str","label":"Fur display quality","values":["default","low","medium","high","ultra"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Quality of fur.","cat":"Detail & distance"},{"key":"grass_lod","lmb_section":"raw_block","lmb_key":"grass_lod","lmb_type":"str","label":"Grass detail distance","values":["default","0.25","0.5","0.75","1","1.5","2","4"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Distance scale of grass detail.","cat":"Detail & distance"},{"key":"hair_gpu_memory_budget","lmb_section":"raw_block","lmb_key":"hair_gpu_memory_budget","lmb_type":"str","label":"Hair memory budget","values":["default","low","medium","high","ultra"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Memory budget of hair on the card.","cat":"Detail & distance"},{"key":"hair_simulation_quality","lmb_section":"raw_block","lmb_key":"hair_simulation_quality","lmb_type":"str","label":"Hair simulation quality","values":["default","low","medium","high","ultra"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Quality of the hair simulation.","cat":"Detail & distance"},{"key":"tex_lod_scale_global","lmb_section":"raw_block","lmb_key":"tex_lod_scale_global","lmb_type":"str","label":"Texture distance, all","values":["default","0.25","0.5","0.75","1","1.5","2","4"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Texture detail distance scale, all textures.","cat":"Textures & streaming"},{"key":"tex_lod_scale_mat_high","lmb_section":"raw_block","lmb_key":"tex_lod_scale_mat_high","lmb_type":"str","label":"Texture distance, high mat","values":["default","0.0625","0.125","0.1875","0.25","0.375","0.5","1"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Texture detail distance scale, high-detail materials.","cat":"Textures & streaming"},{"key":"tex_lod_scale_mat_med","lmb_section":"raw_block","lmb_key":"tex_lod_scale_mat_med","lmb_type":"str","label":"Texture distance, medium mat","values":["default","0.125","0.25","0.375","0.5","0.75","1","2"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Texture detail distance scale, medium-detail materials.","cat":"Textures & streaming"},{"key":"tex_lod_scale_mat_low","lmb_section":"raw_block","lmb_key":"tex_lod_scale_mat_low","lmb_type":"str","label":"Texture distance, low mat","values":["default","0.25","0.5","0.75","1","1.5","2","4"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Texture detail distance scale, low-detail materials.","cat":"Textures & streaming"},{"key":"tex_lod_scale_buildings","lmb_section":"raw_block","lmb_key":"tex_lod_scale_buildings","lmb_type":"str","label":"Texture distance, buildings","values":["default","0.25","0.5","0.75","1","1.5","2","4"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Texture detail distance scale, buildings.","cat":"Textures & streaming"},{"key":"tex_lod_scale_objects","lmb_section":"raw_block","lmb_key":"tex_lod_scale_objects","lmb_type":"str","label":"Texture distance, objects","values":["default","0.25","0.5","0.75","1","1.5","2","4"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Texture detail distance scale, objects.","cat":"Textures & streaming"},{"key":"tex_lod_scale_hd","lmb_section":"raw_block","lmb_key":"tex_lod_scale_hd","lmb_type":"str","label":"Texture distance, HD models","values":["default","0.25","0.5","0.75","1","1.5","2","4"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Texture detail distance scale, high-detail models.","cat":"Textures & streaming"},{"key":"tex_lod_scale_orphan_hd","lmb_section":"raw_block","lmb_key":"tex_lod_scale_orphan_hd","lmb_type":"str","label":"Texture distance, lone HD","values":["default","0.25","0.5","0.75","1","1.5","2","4"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Texture detail distance scale, high-detail models without a parent.","cat":"Textures & streaming"},{"key":"tex_lod_scale_lod","lmb_section":"raw_block","lmb_key":"tex_lod_scale_lod","lmb_type":"str","label":"Texture distance, distant","values":["default","0.5","1","1.5","2","3","4","8"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Texture detail distance scale, distant models.","cat":"Textures & streaming"},{"key":"tex_lod_scale_slod1","lmb_section":"raw_block","lmb_key":"tex_lod_scale_slod1","lmb_type":"str","label":"Texture distance, far 1","values":["default","1","2","3","4","6","8","16"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Texture detail distance scale, far models, level 1.","cat":"Textures & streaming"},{"key":"tex_lod_scale_slod2","lmb_section":"raw_block","lmb_key":"tex_lod_scale_slod2","lmb_type":"str","label":"Texture distance, far 2","values":["default","2","4","6","8","12","16","32"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Texture detail distance scale, far models, level 2.","cat":"Textures & streaming"},{"key":"tex_lod_scale_slod3","lmb_section":"raw_block","lmb_key":"tex_lod_scale_slod3","lmb_type":"str","label":"Texture distance, far 3","values":["default","4","8","12","16","24","32","64"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Texture detail distance scale, far models, level 3.","cat":"Textures & streaming"},{"key":"tex_lod_scale_slod4","lmb_section":"raw_block","lmb_key":"tex_lod_scale_slod4","lmb_type":"str","label":"Texture distance, far 4","values":["default","8","16","24","32","48","64","128"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Texture detail distance scale, far models, level 4.","cat":"Textures & streaming"},{"key":"small_cull_threshold","lmb_section":"raw_block","lmb_key":"small_cull_threshold","lmb_type":"str","label":"Small object cull size","values":["default","0","0.5","1","2","4"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Size under which small objects are not drawn.","cat":"Detail & distance"},{"key":"max_tex_upgrades_per_frame","lmb_section":"raw_block","lmb_key":"max_tex_upgrades_per_frame","lmb_type":"str","label":"Texture upgrades a frame","values":["default","1","2","5","10","20","40"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Texture detail upgrades the streamer makes a frame at most.","cat":"Textures & streaming"},{"key":"texture_streaming_quality","lmb_section":"raw_block","lmb_key":"texture_streaming_quality","lmb_type":"str","label":"Texture streaming quality","values":["default","low","medium","high","ultra"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Quality of texture streaming.","cat":"Textures & streaming"},{"key":"lens_flares_screen_res_div_exponent","lmb_section":"raw_block","lmb_key":"lens_flares_screen_res_div_exponent","lmb_type":"str","label":"Lens flare resolution shift","values":["default","0","1","2","3","4"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Resolution of lens flares, as a power-of-two division of the screen.","cat":"Screen effects"},{"key":"particle_lighting_quality","lmb_section":"raw_block","lmb_key":"particle_lighting_quality","lmb_type":"str","label":"Particle lighting quality","values":["default","low","medium","high","ultra"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Particle lighting quality. A raw engine setting (untested)."},{"key":"ped_max_texture_quality","lmb_section":"raw_block","lmb_key":"ped_max_texture_quality","lmb_type":"str","label":"People texture limit","values":["default","low","medium","high","ultra"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Highest texture quality of people.","cat":"Textures & streaming"},{"key":"ped_prop_max_texture_quality","lmb_section":"raw_block","lmb_key":"ped_prop_max_texture_quality","lmb_type":"str","label":"People props texture limit","values":["default","low","medium","high","ultra"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Highest texture quality of people's props.","cat":"Textures & streaming"},{"key":"pom_quality","lmb_section":"raw_block","lmb_key":"pom_quality","lmb_type":"str","label":"Parallax occlusion quality","values":["default","low","medium","high","ultra"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Quality of parallax occlusion mapping.","cat":"Detail & distance"},{"key":"rt_directional_shadows","lmb_section":"raw_block","lmb_key":"rt_directional_shadows","lmb_type":"str","label":"Ray-traced sun shadows","values":["default","low","medium","high","ultra"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Ray-traced shadows of the sun.","cat":"Ray tracing & reflections"},{"key":"rt_local_shadows","lmb_section":"raw_block","lmb_key":"rt_local_shadows","lmb_type":"str","label":"Ray-traced local shadows","values":["default","low","medium","high","ultra"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Ray-traced shadows of local lights.","cat":"Ray tracing & reflections"},{"key":"rt_lod_light_shadows","lmb_section":"raw_block","lmb_key":"rt_lod_light_shadows","lmb_type":"bool","label":"Ray-traced distant lights","values":["default","off","on"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Ray-traced shadows of distant lights.","cat":"Ray tracing & reflections"},{"key":"rt_dynamic_shadows","lmb_section":"raw_block","lmb_key":"rt_dynamic_shadows","lmb_type":"bool","label":"Ray-traced moving shadows","values":["default","off","on"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Ray-traced shadows of moving objects.","cat":"Ray tracing & reflections"},{"key":"shadow_alpha_shadow_quality","lmb_section":"raw_block","lmb_key":"shadow_alpha_shadow_quality","lmb_type":"str","label":"See-through shadow quality","values":["default","low","medium","high","ultra"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Quality of shadows of see-through surfaces.","cat":"Lighting & shadows"},{"key":"shadow_alpha_tinted_shadows","lmb_section":"raw_block","lmb_key":"shadow_alpha_tinted_shadows","lmb_type":"bool","label":"Tinted see-through shadows","values":["default","off","on"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Tinted shadows of see-through surfaces.","cat":"Lighting & shadows"},{"key":"shadow_grass_shadows","lmb_section":"raw_block","lmb_key":"shadow_grass_shadows","lmb_type":"str","label":"Grass shadows","values":["default","low","medium","high","ultra"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Quality of grass shadows.","cat":"Lighting & shadows"},{"key":"shadow_long_shadows","lmb_section":"raw_block","lmb_key":"shadow_long_shadows","lmb_type":"bool","label":"Long shadows","values":["default","off","on"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Long shadows.","cat":"Lighting & shadows"},{"key":"shadow_particle_shadows","lmb_section":"raw_block","lmb_key":"shadow_particle_shadows","lmb_type":"bool","label":"Particle shadows","values":["default","off","on"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Shadows of particles.","cat":"Lighting & shadows"},{"key":"sharpen_intensity","lmb_section":"raw_block","lmb_key":"sharpen_intensity","lmb_type":"str","label":"Sharpening strength (adv.)","values":["default","0","0.25","0.5","0.75","1","1.25","1.5","2"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"A second sharpening strength, of the advanced part; no reader of it was found.","cat":"Screen effects"},{"key":"ssro_sample_count","lmb_section":"raw_block","lmb_key":"ssro_sample_count","lmb_type":"str","label":"Screen-space samples","values":["default","1","2","4","8"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Samples of the screen-space reflection and occlusion.","cat":"Lighting & shadows"},{"key":"transfer_queues_enabled","lmb_section":"raw_block","lmb_key":"transfer_queues_enabled","lmb_type":"bool","label":"Transfer queues","values":["default","off","on"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Lets the title use its transfer queues.","cat":"Engine internals"},{"key":"tree_quality","lmb_section":"raw_block","lmb_key":"tree_quality","lmb_type":"str","label":"Tree quality","values":["default","low","medium","high","ultra"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Quality of trees.","cat":"Detail & distance"},{"key":"imposter_quality","lmb_section":"raw_block","lmb_key":"imposter_quality","lmb_type":"str","label":"Imposter quality","values":["default","low","medium","high","ultra"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Quality of imposters (flat stand-ins for distant objects).","cat":"Detail & distance"},{"key":"vehicle_lod_bias","lmb_section":"raw_block","lmb_key":"vehicle_lod_bias","lmb_type":"str","label":"Vehicle detail bias","values":["default","-1","-0.5","0","0.5","1"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Detail bias of vehicles.","cat":"Detail & distance"},{"key":"vehicle_max_texture_quality","lmb_section":"raw_block","lmb_key":"vehicle_max_texture_quality","lmb_type":"str","label":"Vehicle texture limit","values":["default","low","medium","high","ultra"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Highest texture quality of vehicles.","cat":"Textures & streaming"},{"key":"vehicle_hd_count","lmb_section":"raw_block","lmb_key":"vehicle_hd_count","lmb_type":"str","label":"High-detail vehicles","values":["default","0","1","2","3","4","6","8"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Vehicles in high detail at once.","cat":"Detail & distance"},{"key":"volumetrics_lighting_quality","lmb_section":"raw_block","lmb_key":"volumetrics_lighting_quality","lmb_type":"str","label":"Volumetric lighting quality","values":["default","low","medium","high","ultra"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Quality of the lighting of volumetric effects.","cat":"Water, fog & particles"},{"key":"volumetrics_raymarch_quality","lmb_section":"raw_block","lmb_key":"volumetrics_raymarch_quality","lmb_type":"str","label":"Volumetric ray-march quality","values":["default","low","medium","high","ultra"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Volumetric ray-march quality. A raw engine setting (untested)."},{"key":"volumetrics_raymarch_resolution_unclamped","lmb_section":"raw_block","lmb_key":"volumetrics_raymarch_resolution_unclamped","lmb_type":"bool","label":"Volumetric full resolution","values":["default","off","on"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Ray marching of volumetric effects at an unclamped resolution.","cat":"Water, fog & particles"},{"key":"water_lighting_quality","lmb_section":"raw_block","lmb_key":"water_lighting_quality","lmb_type":"str","label":"Water lighting quality","values":["default","low","medium","high","ultra"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Quality of the lighting of water.","cat":"Water, fog & particles"},{"key":"water_reflection_res_x","lmb_section":"raw_block","lmb_key":"water_reflection_res_x","lmb_type":"str","label":"Water reflection width","values":["default","256","512","1024","2048"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Width of the water reflection.","cat":"Water, fog & particles"},{"key":"water_reflection_res_y","lmb_section":"raw_block","lmb_key":"water_reflection_res_y","lmb_type":"str","label":"Water reflection height","values":["default","128","256","512","1024"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Height of the water reflection.","cat":"Water, fog & particles"},{"key":"water_reflection_ssr","lmb_section":"raw_block","lmb_key":"water_reflection_ssr","lmb_type":"bool","label":"Water screen-space reflection","values":["default","off","on"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Screen-space reflections on water.","cat":"Water, fog & particles"},{"key":"water_simulation_quality","lmb_section":"raw_block","lmb_key":"water_simulation_quality","lmb_type":"str","label":"Water simulation quality","values":["default","low","medium","high","ultra"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Quality of the water simulation.","cat":"Water, fog & particles"},{"key":"water_surface_wave_sim_quality","lmb_section":"raw_block","lmb_key":"water_surface_wave_sim_quality","lmb_type":"str","label":"Water wave simulation","values":["default","low","medium","high","ultra"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Quality of the water surface wave simulation.","cat":"Water, fog & particles"},{"key":"water_tessellation_quality","lmb_section":"raw_block","lmb_key":"water_tessellation_quality","lmb_type":"str","label":"Water tessellation","values":["default","low","medium","high","ultra"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Tessellation of water.","cat":"Water, fog & particles"},{"key":"weapon_max_texture_quality","lmb_section":"raw_block","lmb_key":"weapon_max_texture_quality","lmb_type":"str","label":"Weapon texture limit","values":["default","low","medium","high","ultra"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Highest texture quality of weapons.","cat":"Textures & streaming"},{"key":"world_height_shadow_quality","lmb_section":"raw_block","lmb_key":"world_height_shadow_quality","lmb_type":"str","label":"Height-map shadow quality","values":["default","0","1","2","3"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Quality of the world height-map shadows.","cat":"Lighting & shadows"},{"key":"map_msaa","lmb_section":"raw_block","lmb_key":"map_msaa","lmb_type":"bool","label":"Map multisampling","values":["default","off","on"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Multisampling of the map.","cat":"Detail & distance"},{"key":"vrs_enabled","lmb_section":"raw_block","lmb_key":"vrs_enabled","lmb_type":"bool","label":"Variable-rate shading","values":["default","off","on"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Variable-rate shading.","cat":"Lighting & shadows"},{"key":"timecycle_quality","lmb_section":"raw_block","lmb_key":"timecycle_quality","lmb_type":"str","label":"Time-of-day quality","values":["default","low","medium","high","ultra"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Quality of the time-of-day effects.","cat":"Lighting & shadows"},{"key":"manual_mip_bias","lmb_section":"raw_block","lmb_key":"manual_mip_bias","lmb_type":"str","label":"Texture level bias","values":["default","-2","-1","-0.5","0","0.5","1"],"effect":"next start","env":null,"tab":"Raw","tier":"raw","scope":"quality","auto":true,"desc":"Texture level bias added by hand (below 0 sharper, above 0 blurrier).","cat":"Textures & streaming"}]}""")
LMB_GAME_EXES = ("larp.exe", "larp-znver5.exe")

def is_lmb_package(d):
    return os.path.isfile(os.path.join(d, "larp-launcher.exe")) and (
        os.path.isfile(os.path.join(d, "lmb.toml")) or "larp-more-better" in (read_text(os.path.join(d, "bin", "version.json"), 4000) or ""))

def lmb_version(root):
    v = load_json(os.path.join(root, "bin", "version.json"), {})
    return v.get("version") if isinstance(v, dict) else None

def find_lmb_packages(extra):
    found, seen = [], set()
    for base in scan_roots(extra):
        try:
            subs = [base] + [os.path.join(base, n) for n in os.listdir(base)]
        except OSError:
            continue
        for d in subs:
            k = os.path.normcase(os.path.abspath(d))
            if k not in seen and os.path.isdir(d):
                seen.add(k)
                if is_lmb_package(d):
                    found.append(d)
    return found

_TOML_LINE = re.compile(r'^\s*([A-Za-z0-9_\-]+)\s*=\s*(.*?)\s*$')
_TOML_SECT = re.compile(r'^\s*\[\s*([A-Za-z0-9_.\-]+)\s*\]\s*(#.*)?$')

def _toml_scalar(raw):
    """One TOML value as text: strings unquoted, booleans as on/off, numbers as written. LMB keeps lmb.toml flat."""
    s = raw.strip()
    if s.startswith('"'):
        m = re.match(r'"((?:[^"\\]|\\.)*)"', s)
        return re.sub(r'\\(.)', r'\1', m.group(1)) if m else s.strip('"')
    if s.startswith("'"):
        return s[1:s.find("'", 1)] if "'" in s[1:] else s.strip("'")
    s = s.split("#", 1)[0].strip()
    if s in ("true", "false"):
        return "on" if s == "true" else "off"
    return s

def toml_sections(text):
    """{section: {key: value text}} for lmb.toml's flat [section] / key = value layout."""
    out, sec = {}, ""
    for line in (text or "").splitlines():
        if not line.strip() or line.strip().startswith("#"):
            continue
        m = _TOML_SECT.match(line)
        if m:
            sec = m.group(1)
            out.setdefault(sec, {})
            continue
        m = _TOML_LINE.match(line)
        if m:
            out.setdefault(sec, {})[m.group(1)] = _toml_scalar(m.group(2))
    return out

def _num_text(v):
    try:
        f = float(v)
        return str(int(f)) if f == int(f) else repr(f).rstrip("0").rstrip(".")
    except ValueError:
        return v

def lmb_values(text, schema=None):
    """lmb.toml in the tuner's names: settings missing from the file are 'default' (left out)."""
    secs = toml_sections(text)
    out = {}
    for e in (schema or SCHEMA_LMB["schema"]):
        raw = secs.get(e["lmb_section"], {}).get(e["lmb_key"])
        if raw is None:
            continue
        inv = {v: k for k, v in (e.get("lmb_values") or {}).items()}
        if e["lmb_type"] in ("int", "float"):
            v = _num_text(raw)
        elif e["lmb_type"] == "bool":
            v = {"1": "on", "0": "off", "yes": "on", "no": "off"}.get(raw.lower(), raw.lower())
        else:
            v = inv.get(raw, raw)
        out[e["key"]] = v
    return out

def _toml_literal(e, v):
    lv = (e.get("lmb_values") or {}).get(v, v)
    t = e["lmb_type"]
    if t == "bool":
        return "true" if lv == "on" else "false"
    if t == "int":
        return str(int(float(lv)))
    if t == "float":
        f = float(lv)
        return repr(f) if "." in repr(f) else repr(f) + ".0"
    return '"' + str(lv).replace("\\", "\\\\").replace('"', '\\"') + '"'

LMB_SECTION_ORDER = ["meta", "display", "graphics", "controls", "addons", "ui", "achievements", "updates",
                     "raw_block", "overrides"]

def lmb_apply(text, changes, schema_by_key):
    """Change lmb.toml in place, line by line, so comments, order and everything the tuner doesn't know stay as
    they are. 'default' removes the line (LMB then uses its own default)."""
    lines = (text or "").splitlines()
    for k, v in changes.items():
        e = schema_by_key.get(k)
        if not e or "lmb_section" not in e:
            continue
        sec, key = e["lmb_section"], e["lmb_key"]
        start = end = None
        cur = ""
        for i, line in enumerate(lines):
            m = _TOML_SECT.match(line)
            if m:
                if cur == sec and start is not None and end is None:
                    end = i
                cur = m.group(1)
                if cur == sec:
                    start = i
        if start is not None and end is None:
            end = len(lines)
        hit = None
        if start is not None:
            for i in range(start + 1, end):
                m = _TOML_LINE.match(lines[i])
                if m and m.group(1) == key:
                    hit = i
                    break
        if v == "default":
            if hit is not None:
                del lines[hit]
            continue
        new = f"{key} = {_toml_literal(e, v)}"
        if hit is not None:
            lines[hit] = new
        elif start is not None:
            j = end
            while j > start + 1 and not lines[j - 1].strip():
                j -= 1
            lines.insert(j, new)
        else:
            # new section, in LMB's own order
            order = LMB_SECTION_ORDER.index(sec) if sec in LMB_SECTION_ORDER else len(LMB_SECTION_ORDER)
            pos = len(lines)
            cur_i = None
            for i, line in enumerate(lines):
                m = _TOML_SECT.match(line)
                if m:
                    s2 = m.group(1)
                    o2 = LMB_SECTION_ORDER.index(s2) if s2 in LMB_SECTION_ORDER else len(LMB_SECTION_ORDER)
                    if o2 > order and cur_i is None:
                        cur_i = i
            if cur_i is not None:
                pos = cur_i
            block = [f"[{sec}]", new, ""]
            if pos == len(lines) and lines and lines[-1].strip():
                block = [""] + block[:-1]
            lines[pos:pos] = block
    return "\n".join(lines).rstrip("\n") + "\n"

def is_larp_package(d):
    return os.path.isfile(os.path.join(d, "bin", "larp.exe")) and \
        any(os.path.isfile(os.path.join(d, f)) for f in ("options.ini", "series-x.cmd", "configure.cmd"))

def larp_label(root):
    b = first_line(os.path.join(root, "BUILD.txt"))
    m = re.match(r"(.+?v\d[\w.\-]*)", b)
    name = m.group(1) if m else (b.split(" - ")[0] if b else os.path.basename(root))
    ver = re.search(r"v(\d[\w.\-]*)", b)
    return name.strip(), (ver.group(1) if ver else None)

def scan_roots(extra):
    roots = [LOCAL, os.path.join(HOME, "Desktop"), os.path.join(HOME, "Downloads"),
             os.path.join(HOME, "Documents"), os.path.join(HOME, "Games")]
    if IS_WIN:
        for drv in "CDEFG":
            roots += [f"{drv}:\\Games", f"{drv}:\\GTA6", f"{drv}:\\GTA 6"]
    return [r for r in roots + list(extra or []) if r and os.path.isdir(r)]

def find_larp_packages(extra):
    found, seen = [], set()
    def check(d):
        k = os.path.normcase(os.path.abspath(d))
        if k in seen:
            return
        seen.add(k)
        if is_larp_package(d):
            found.append(d)
    for base in scan_roots(extra):
        check(base)
        try:
            lvl1 = [os.path.join(base, n) for n in os.listdir(base)]
        except OSError:
            continue
        for d1 in lvl1:
            if not os.path.isdir(d1):
                continue
            check(d1)
            if base == LOCAL and not re.search(r"larp|cnf|gta|vodka", os.path.basename(d1), re.I):
                continue   # AppData\Local is huge: only look one level into likely folders
            try:
                for n in os.listdir(d1):
                    d2 = os.path.join(d1, n)
                    if os.path.isdir(d2):
                        check(d2)
            except OSError:
                pass
    return found

def _save_info(title_dir):
    """Where a runner's saves live (the title folder holding saves\\ and storage\\), and when they last changed."""
    saves, storage = os.path.join(title_dir, "saves"), os.path.join(title_dir, "storage")
    newest, files = 0, 0
    for base in (saves,):
        for dp, _dn, fn in os.walk(base):
            for f in fn:
                files += 1
                try:
                    newest = max(newest, os.path.getmtime(os.path.join(dp, f)))
                except OSError:
                    pass
    backups = len(glob.glob(os.path.join(title_dir, "saves-backup-*")))
    return dict(folder=title_dir, saves=os.path.isdir(saves), storage=os.path.isdir(storage), files=files,
                newest=newest or None, backups=backups)

def save_locations():
    """Each runner's save folder. VODKA: the launcher's data folder (the one Play uses); LMB and LarpCity:
    data\\<title> next to the runner (what their launchers set LARP_DATA_DIR to)."""
    out = []
    for r in discover_runners():
        dirs = []
        if r["kind"] == "vodka":
            cfg = read_launcher_config()[1]
            dd = (cfg.get("paths") or {}).get("dataDir")
            dirs += [os.path.join(dd, TITLE_ID)] if dd else [os.path.join(launcher_dir(), "data", TITLE_ID), os.path.join(LOCAL, "larp", "data", TITLE_ID)]
        else:
            dirs.append(os.path.join(r["root"], "data", TITLE_ID))
            if r["kind"] == "larp":
                dirs.append(os.path.join(LOCAL, "larp", "data", TITLE_ID))
        pick = next((d for d in dirs if any(os.path.isdir(os.path.join(d, n)) for n in ("saves", ".sammich-old-saves"))),
                    dirs[0] if dirs else None)
        if not pick:
            continue
        if not _SAVE_LOCK.locked():
            try:
                _recover_saves(pick)
            except OSError:
                pass
        info = _save_info(pick)
        info.update(id=r["id"], kind=r["kind"], name=r["name"], version=r.get("version"),
                    exists=os.path.isdir(pick))
        out.append(info)
    return out

# ---------------------------------------------------------------- moving saves between runners
# A save is saves\<user>\<game>\<slot>\v<N>\ (manifest + numbered files); every runner here uses that layout. The game
# also keeps its options and photos in storage\. The giving side is only ever read. Both sides are backed up and the
# backups checked before anything changes; the new files are built and checked next to the old ones, then swapped in
# with renames, and put back if any step fails.
SAVE_DIRS = ("saves", "storage")
_SAVE_LOCK = threading.Lock()

class SaveError(Exception):
    pass

def save_backup_root():
    return os.path.join(TUNER_DIR, "save-backups")

def _is_link(p):
    try:
        q = os.lstat(p)
    except OSError:
        return False
    return os.path.islink(p) or bool(getattr(q, "st_file_attributes", 0) & 0x400)      # junctions too

def _tree(base):
    """{relative path: (size, sha256)} of every file; refuses links, which could point anywhere."""
    out = {}
    if not os.path.isdir(base):
        return out
    if _is_link(base):
        raise SaveError(f"{base} is a link to another folder, so it was left alone.")
    def fail(e):
        raise SaveError(f"Couldn't read {e.filename}: {e.strerror}")
    for dp, dn, fn in os.walk(base, onerror=fail):
        for n in dn + fn:
            if _is_link(os.path.join(dp, n)):
                raise SaveError(f"{os.path.join(dp, n)} is a link, so nothing was copied.")
        for n in fn:
            p = os.path.join(dp, n)
            out[os.path.relpath(p, base)] = (os.path.getsize(p), _sha256_file(p))
    return out

def _copy_checked(src, dst):
    """Copy a folder and prove every file arrived identical, and that the original didn't change meanwhile."""
    before = _tree(src)
    os.makedirs(dst, exist_ok=True)
    for dp, dn, _fn in os.walk(src):
        for n in dn:
            os.makedirs(os.path.join(dst, os.path.relpath(os.path.join(dp, n), src)), exist_ok=True)
    for rel in before:
        os.makedirs(os.path.dirname(os.path.join(dst, rel)), exist_ok=True)
        shutil.copy2(os.path.join(src, rel), os.path.join(dst, rel))
        os.chmod(os.path.join(dst, rel), 0o666)
    if _tree(src) != before:
        raise SaveError("The saves changed while they were being copied. Close the game and try again.")
    got = _tree(dst)
    if any(got.get(k) != v for k, v in before.items()):
        raise SaveError("A copied file didn't match the original.")
    return before

def _slots(saves):
    """{(user, game, container): newest version folder or None} for a saves folder."""
    out = {}
    for d in glob.glob(os.path.join(glob.escape(saves), "*", "*", "*")):
        if not os.path.isdir(d):
            continue
        vs = [v for v in os.listdir(d) if re.fullmatch(r"v\d+", v)]
        best = max(vs, key=lambda v: int(v[1:])) if vs else None
        out[tuple(os.path.relpath(d, saves).split(os.sep))] = os.path.join(d, best) if best else None
    return out

def _is_story(slot):
    return slot[2].upper().startswith("SARC")

def check_saves(saves):
    """The story slots in a saves folder, after checking that each one's newest version is whole."""
    good = {}
    for slot, ver in _slots(saves).items():
        name = slot[2].split("~")[0]
        if ver is None:
            if _is_story(slot) and "~" in slot[2]:
                raise SaveError(f"Save slot {name} has no saved version in it, so it may be damaged. Nothing was copied.")
            continue
        man = os.path.join(ver, "manifest")
        data = os.path.join(ver, "0")
        if not (os.path.isfile(man) and os.path.getsize(man) > 0 and os.path.isfile(data) and os.path.getsize(data) > 0):
            raise SaveError(f"Save slot {name} is incomplete, so it may be damaged. Nothing was copied.")
        if _is_story(slot):
            good[slot] = os.path.getmtime(data)
    return good

def games_closed():
    if not IS_WIN:
        return
    out = run_quiet(["tasklist", "/FO", "CSV", "/NH"]).lower()
    if '"' not in out:
        raise SaveError("Couldn't check whether the game is running, so nothing was changed.")
    for exe in ("vodka.exe", "larp.exe", "larp-znver5.exe"):
        if f'"{exe}"' in out:
            raise SaveError(f"The game is running ({exe}). Save, close it, then try again.")

def _recover_saves(title_dir):
    """If the PC died between the two renames of a swap, the old folder is still there: put it back."""
    for d in SAVE_DIRS:
        old = os.path.join(title_dir, f".sammich-old-{d}")
        if os.path.isdir(old) and not os.path.exists(os.path.join(title_dir, d)):
            os.rename(old, os.path.join(title_dir, d))

def _loc(rid):
    x = next((x for x in save_locations() if x["id"] == rid), None)
    if not x:
        raise SaveError("That runner isn't there any more. Reopen the Saves menu.")
    return x

def _apart(a, b):
    a, b = (os.path.normcase(os.path.realpath(x)) for x in (a, b))
    if a == b or a.startswith(b + os.sep) or b.startswith(a + os.sep):
        raise SaveError("Both runners use the same save folder, so there's nothing to move.")

def _backup_sides(sides, why):
    """Checked copies of each side in the tuner's own folder: they survive runner updates and deleted runner folders."""
    stamp = time.strftime("%Y%m%d-%H%M%S")
    root, n = os.path.join(save_backup_root(), stamp), 1
    while os.path.exists(root):
        n += 1
        root = os.path.join(save_backup_root(), f"{stamp}-{n}")
    need = sum(v[0] for x in sides.values() for d in SAVE_DIRS for v in _tree(os.path.join(x["folder"], d)).values())
    os.makedirs(root)
    if shutil.disk_usage(root).free < need * 2 + 200_000_000:
        os.rmdir(root)
        raise SaveError("There isn't enough free disk space for the backups, so nothing was changed.")
    info = dict(time=time.time(), why=why, sides={})
    for side, x in sides.items():
        had = [d for d in SAVE_DIRS if os.path.isdir(os.path.join(x["folder"], d))]
        try:
            for d in had:
                _copy_checked(os.path.join(x["folder"], d), os.path.join(root, side, d))
        except Exception:
            shutil.rmtree(root, ignore_errors=True)      # nothing has been touched yet: leave no half backup
            raise
        info["sides"][side] = dict(id=x["id"], name=x["name"], folder=x["folder"], had=had)
    save_json(os.path.join(root, "info.json"), info)
    return root

def _swap_in(title_dir, staged):
    """Rename checked folders into place; on any trouble the old ones go straight back."""
    done = []
    try:
        for d, new in staged.items():
            live, old = os.path.join(title_dir, d), os.path.join(title_dir, f".sammich-old-{d}")
            if os.path.isdir(old):
                shutil.rmtree(old)
            want = _tree(new) if new else {}
            had = os.path.isdir(live)
            if had:
                os.rename(live, old)
            done.append((live, old, had))
            if new:
                os.rename(new, live)
                if _tree(live) != want:
                    raise SaveError("The swapped-in files didn't match.")
    except Exception as e:
        stuck = []
        for live, old, had in reversed(done):
            try:
                if had and os.path.isdir(old):
                    if os.path.isdir(live):
                        shutil.rmtree(live)
                    os.rename(old, live)
                elif not had and os.path.isdir(live):
                    shutil.rmtree(live)
            except OSError:
                stuck.append(live)
        if stuck:
            raise SaveError(f"Copying failed ({e}) and {', '.join(stuck)} couldn't be put back. Your old saves are safe in "
                            "the backup: use Restore in the Saves menu.")
        raise SaveError(f"Copying failed, and your old saves were put back. ({e})")
    for _live, old, _had in done:
        shutil.rmtree(old, ignore_errors=True)          # the checked backup has these

def _staging(title_dir):
    os.makedirs(title_dir, exist_ok=True)
    st_ = os.path.join(title_dir, ".sammich-new")
    if os.path.isdir(st_):
        shutil.rmtree(st_)
    os.makedirs(st_)
    return st_

def saves_preview(src_id, dst_id):
    a, b = _loc(src_id), _loc(dst_id)
    _apart(a["folder"], b["folder"])
    mine = check_saves(os.path.join(a["folder"], "saves"))
    if not mine:
        raise SaveError(f"{a['name']} has no story saves to copy.")
    theirs = {k: os.path.getmtime(os.path.join(v, "0")) for k, v in _slots(os.path.join(b["folder"], "saves")).items()
              if v and _is_story(k) and os.path.isfile(os.path.join(v, "0"))}
    na, nb = max(mine.values()), max(theirs.values(), default=None)
    return dict(ok=True, src=a["name"], dst=b["name"], slots=len(mine), newest=na, dst_newest=nb,
                replaced=len(set(mine) & set(theirs)), kept=len(set(theirs) - set(mine)),
                older=bool(nb and nb > na + 1))

def saves_migrate(src_id, dst_id):
    with _SAVE_LOCK:
        games_closed()
        saves_preview(src_id, dst_id)
        a, b = _loc(src_id), _loc(dst_id)
        backup = _backup_sides({"from": a, "to": b}, f"{a['name']} → {b['name']}")
        st_ = _staging(b["folder"])
        try:
            staged = {}
            src = os.path.join(a["folder"], "saves")
            new = os.path.join(st_, "saves")
            _copy_checked(src, new)
            # slots only the receiving side has stay (never mixing versions inside one slot)
            have = _slots(new)
            for slot in _slots(os.path.join(b["folder"], "saves")):
                if _is_story(slot) and slot not in have:
                    _copy_checked(os.path.join(b["folder"], "saves", *slot), os.path.join(new, *slot))
            check_saves(new)
            staged["saves"] = new
            if os.path.isdir(os.path.join(a["folder"], "storage")):
                new = os.path.join(st_, "storage")
                if os.path.isdir(os.path.join(b["folder"], "storage")):
                    _copy_checked(os.path.join(b["folder"], "storage"), new)        # keeps its own photos
                _copy_checked(os.path.join(a["folder"], "storage"), new)
                staged["storage"] = new
            games_closed()
            _swap_in(b["folder"], staged)
        finally:
            shutil.rmtree(st_, ignore_errors=True)
        n = len(check_saves(os.path.join(b["folder"], "saves")))
        return dict(ok=True, src=a["name"], dst=b["name"], slots=n, backup=os.path.basename(backup))

def save_backups():
    out = []
    for p in sorted(glob.glob(os.path.join(glob.escape(save_backup_root()), "*", "info.json")), reverse=True):
        i = load_json(p, {})
        if i.get("sides"):
            out.append(dict(id=os.path.basename(os.path.dirname(p)), time=i.get("time"), why=i.get("why"),
                            sides={k: dict(name=v.get("name"), empty="saves" not in (v.get("had") or []))
                                   for k, v in i["sides"].items()}))
    return out

def saves_restore(bid, side):
    """Put one side back exactly as it was in a backup. What's there now is backed up first."""
    if side not in ("from", "to") or not re.fullmatch(r"[\d-]+", str(bid or "")):
        raise SaveError("That backup wasn't found.")
    with _SAVE_LOCK:
        games_closed()
        root = os.path.join(save_backup_root(), bid)
        i = (load_json(os.path.join(root, "info.json"), {}).get("sides") or {}).get(side)
        if not i:
            raise SaveError("That backup wasn't found.")
        x = _loc(i["id"])
        if os.path.normcase(x["folder"]) != os.path.normcase(i["folder"]):
            raise SaveError(f"{i['name']}'s save folder has moved since this backup, so nothing was changed. "
                            "The backup folder still has the files.")
        if "saves" in i["had"]:
            check_saves(os.path.join(root, side, "saves"))
        _backup_sides({"to": x}, f"Before restoring {x['name']}")
        st_ = _staging(x["folder"])
        try:
            staged = {}
            for d in SAVE_DIRS:
                staged[d] = None
                if d in i["had"]:
                    staged[d] = os.path.join(st_, d)
                    _copy_checked(os.path.join(root, side, d), staged[d])
            games_closed()
            _swap_in(x["folder"], staged)
        finally:
            shutil.rmtree(st_, ignore_errors=True)
        return dict(ok=True, name=x["name"])

def runner_id(kind, root):
    if kind == "vodka":
        return "vodka"
    return f"{kind}-" + hashlib.sha1(os.path.normcase(os.path.abspath(root)).encode()).hexdigest()[:8]

def discover_runners():
    p = prefs()
    out = []
    cfg_path, cfg = read_launcher_config()
    vdir = vodka_dir(cfg)
    if cfg or vdir:
        out.append(dict(id="vodka", kind="vodka", name="VODKA", version=vodka_version(vdir), root=vdir,
                        exe="vodka.exe", bin=vdir,
                        log=os.path.join(launcher_dir(), "logs", "launcher.log")))
    for root in find_lmb_packages(p.get("extra_roots")):
        out.append(dict(id=runner_id("lmb", root), kind="lmb", name="Larp More Better", version=lmb_version(root),
                        root=root, exe="larp.exe", bin=os.path.join(root, "bin"),
                        settings=os.path.join(root, "lmb.toml"), log=os.path.join(root, "logs", "play.log")))
    for root in find_larp_packages(p.get("extra_roots")):
        name, ver = larp_label(root)
        out.append(dict(id=runner_id("larp", root), kind="larp", name=name, version=ver, root=root, exe="larp.exe",
                        bin=os.path.join(root, "bin"),
                        settings=os.path.join(root, "data", TITLE_ID, "settings.ini"),
                        log=os.path.join(root, "logs", "play.log")))
    for r in out:   # most recently played first helps the default pick
        lg = r.get("log")
        r["last_played"] = os.path.getmtime(lg) if lg and os.path.isfile(lg) else 0
    return out

def select_runner(rid=None, runners=None):
    runners = runners if runners is not None else discover_runners()
    p = prefs()
    rid = rid or p.get("runner")
    r = next((x for x in runners if x["id"] == rid), None)
    if not r and runners:
        r = max(runners, key=lambda x: x["last_played"])
    CURRENT["r"] = r
    if r and p.get("runner") != r["id"]:
        p["runner"] = r["id"]
        save_prefs(p)
    return r

def read_kv_ini(path):
    out = {}
    for line in (read_text(path) or "").splitlines():
        s = line.strip()
        if s and not s.startswith((";", "#")):
            m = re.match(r"^([\w.]+)\s*=\s*(.*?)\s*$", s)
            if m:
                out[m.group(1)] = m.group(2)
    return out

def larp_user_env(root):
    env = {}
    for line in (read_text(os.path.join(root, "user.env")) or "").splitlines():
        s = line.strip()
        if s and not s.startswith("#") and "=" in s:
            k, v = s.split("=", 1)
            if k.strip().upper().startswith("LARP_") and v.strip():
                env[k.strip().upper()] = v.strip()
    # user.ps1 can set them too: pick up plain `$env:LARP_X = 'value'` lines
    for m in re.finditer(r"^\s*\$env:(LARP_\w+)\s*=\s*['\"]?([^'\"\r\n#]+)", read_text(os.path.join(root, "user.ps1")) or "", re.M):
        env[m.group(1).upper()] = m.group(2).strip()
    return env

def write_larp_option(root, key, value):
    path = os.path.join(root, "options.ini")
    text = read_text(path) or ""
    if re.search(rf"^\s*{key}\s*=", text, re.M):
        text = re.sub(rf"^(\s*{key}\s*=\s*).*$", lambda m: m.group(1) + value, text, count=1, flags=re.M)
    else:
        text = text.rstrip("\r\n") + f"\n{key} = {value}\n"
    shutil.copy2(path, rfile(f"backups/options-{now_stamp()}.ini")) if os.path.isfile(path) else None
    atomic_write(path, text)

CAT_GUESS = [
    (r"_stick_|^stick_|controller|gamepad", "Controller"),
    (r"^texture_|_texture_limit$|texture_distance|texture_level_bias|texture_upgrades", "Textures & streaming"),
    (r"^(resolution|language|hud_|exposure|display_mode|hdr|gamma)", "Display"),
    (r"detail_distance|lod|cull|imposter|tessellation|tree|grass|fur|hair|pom|decal|deepsurface", "Detail & distance"),
    (r"shadow|light|illumination|ssro|scatter|transmission|timecycle|vrs", "Lighting & shadows"),
    (r"^rt_|bvh|reflection|mirror", "Ray tracing & reflections"),
    (r"water|volumetric|particle", "Water, fog & particles"),
    (r"upscal|frame_gen|reflex|taa|scaling|sharpen", "Upscaling & frame generation"),
    (r"blur|vignette|depth_of_field|haze|flare|edges", "Screen effects"),
    (r"density|first_person|damage|preset|desired_fps|draw_scale", "World & CPU load"),
    (r"pipeline|async|transfer|nvapi|queue", "Engine internals"),
]

def categorize(key):
    known = {x["key"]: x.get("cat") for x in SCHEMA["schema"]}
    if known.get(key):
        return known[key]
    for pat, cat in CAT_GUESS:
        if re.search(pat, key):
            return cat
    return "Other"

_LARP_NOISE = (b"rrraw", b"larp_hle::modules::bink", b"water_order")
_LARP_CACHE = {}

def larp_log_text(path, max_bytes=200_000_000):
    """A LarpCity / Larp More Better log without its per-frame debug lines (90% of an hour's log), read from the
    start so a long session keeps its beginning."""
    out, seen = [], 0
    try:
        with open(path, "rb") as f:
            for line in f:
                seen += len(line)
                if seen > max_bytes:
                    break
                if not any(n in line for n in _LARP_NOISE):
                    out.append(line)
    except OSError:
        return ""
    return b"".join(out).decode("utf-8", "replace")

def larp_parse_session(out_text, err_text, finished):
    """LarpCity writes stdout to logs\\play.log and stderr to play.log.err (folded into play.log when the game
    closes). Shape it like a launcher.log session so the same analysis runs on it."""
    body = ANSI_RE.sub("", (out_text or "") + "\n" + (err_text or ""))
    text = "[launcher] Play • larp.exe\n" + body + ("\n[launcher] Play finished\n" if finished else "")
    runs = parse_launcher_log(text)
    run = runs[0] if runs else None
    if run and run.get("settings"):
        vals = run["settings"]["values"]
        for k, e in (run["settings"].get("env") or {}).items():
            vals[k] = e["value"]   # e.g. frame_rate from options.ini via LARP_FRAME_RATE
        if (run["settings"].get("path") or "").lower().endswith(".toml"):      # Larp More Better's own names
            if vals.get("upscaler") == "dlss-rr":
                vals.update(upscaler="dlss", ray_reconstruction="on")
            elif "upscaler" in vals:
                vals.setdefault("ray_reconstruction", "off")
            if "tree_tessellation_enabled" in vals:
                vals["tree_tessellation"] = vals.pop("tree_tessellation_enabled")
            m = re.search(r"DLSS 5 NR: \S+ -> (\S+)", body)
            if m:                      # what really ran: LMB turns it off itself when the file is missing
                vals["neural_rendering"] = "off" if m.group(1) == "off" else "on"
    return run

def _larp_parse_files(out_p, err_p, finished):
    """Parsed once per version of the files: the page asks often and these logs run to tens of MB."""
    sig = []
    for p in (out_p, err_p):
        try:
            q = os.stat(p)
            sig.append((q.st_size, q.st_mtime_ns))
        except OSError:
            sig.append(None)
    key = (out_p, finished)
    hit = _LARP_CACHE.get(key)
    if hit and hit[0] == sig:
        return json.loads(hit[1])
    run = larp_parse_session(larp_log_text(out_p), larp_log_text(err_p), finished)
    _LARP_CACHE[key] = (sig, json.dumps(run))
    return run

def larp_sessions(r, game_running):
    """Every launch overwrites play.log, so finished sessions are archived here as they appear."""
    logs = os.path.join(r["root"], "logs")
    out_p, err_p = os.path.join(logs, "play.log"), os.path.join(logs, "play.log.err")
    arch_p = rfile("sessions.json", r)
    arch = load_json(arch_p, [])
    current, changed = None, False
    def keep(run, abrupt):
        nonlocal arch, changed
        if not run or not run.get("start"):
            return
        # the same session, maybe archived by an older tuner that couldn't read its settings or its beginning
        same = [a for a in arch if int(a.get("start") or 0) == int(run["start"])
                or (a.get("end") and run.get("end") and abs(a["end"] - run["end"]) < 5)]
        if same and all(a.get("settings") or not run.get("settings") for a in same):
            return
        if abrupt:
            run["abrupt"] = True   # the launch window was closed before it tidied up; not a crash by itself
        arch = [a for a in arch if a not in same] + [run]
        changed = True
    if os.path.isfile(out_p + ".prev"):                  # Larp More Better also keeps the session before
        keep(_larp_parse_files(out_p + ".prev", err_p + ".prev", True), os.path.isfile(err_p + ".prev"))
    if os.path.isfile(out_p):
        has_err = os.path.isfile(err_p)
        stale = has_err and time.time() - os.path.getmtime(err_p) > 90
        if has_err and game_running and not stale:
            current = _larp_parse_files(out_p, err_p, False)          # being played right now
        else:
            keep(_larp_parse_files(out_p, err_p, True), has_err)
    if changed:
        arch.sort(key=lambda x: x.get("start") or 0)
        save_json(arch_p, arch[-100:])
    runs = list(arch[-40:])
    if current:
        runs.append(current)
    return runs

# ---------------------------------------------------------------- state
class Tuner:
    def __init__(self, forced_settings=None):
        self.forced = forced_settings
        self.lock = threading.Lock()

    @property
    def runner(self):
        return CURRENT["r"] or select_runner()

    def schema(self, cands):
        r = self.runner
        if r and r["kind"] == "lmb":
            out = []
            cats = set(SCHEMA.get("categories") or [])
            for x in SCHEMA_LMB["schema"]:
                x = dict(x)
                x["section"] = x["lmb_section"]
                c = x.get("cat") or {"Controls": "Controller", "Display": "Display"}.get(x.get("tab")) or categorize(x["key"])
                x["cat"] = c if (c in cats or not cats) else categorize(x["key"])
                out.append(x)
            return out
        if r and r["kind"] == "larp":
            # a LarpCity-style package documents its own settings in its settings.ini: use that list
            text = read_text(r["settings"]) or ""
            own = extract_schema(text) if "Values:" in text else []
            if own:
                for x in own:
                    x["cat"] = categorize(x["key"])
                return own
        schema = compat_schema([dict(x) for x in SCHEMA["schema"]])
        known = {x["key"] for x in schema}
        for c in cands:  # a newer build may document more keys in its own settings.ini comments
            text = read_text(c["path"]) if c["exists"] else None
            if text and "Values:" in text:
                for x in extract_schema(text):
                    if x["key"] not in known:
                        x["cat"] = "New in your version"
                        x["new"] = True
                        NEW_KEYS.add(x["key"])
                        schema.append(x)
                        known.add(x["key"])
        return schema

    def candidates(self):
        r = self.runner
        if r and r["kind"] in ("larp", "lmb"):
            p = self.forced or r["settings"]
            return [dict(path=p, why=f"{r['name']} data folder", exists=os.path.isfile(p),
                         mtime=os.path.getmtime(p) if os.path.isfile(p) else 0)]
        return candidate_settings(read_launcher_config()[1], self.forced)

    def pick_settings(self, cands):
        if self.forced:
            return self.forced
        for c in cands:
            if "launcher's data folder" in c["why"] or c["why"] == "LARP_DATA_DIR" or "data folder" in c["why"]:
                return c["path"]
        existing = [c for c in cands if c["exists"]]
        return max(existing, key=lambda c: c["mtime"])["path"] if existing else (cands[0]["path"] if cands else None)

    def state(self):
        r = self.runner
        kind = (r or {}).get("kind", "vodka")
        cands = self.candidates()
        path = self.pick_settings(cands)
        text = read_text(path) if path else None
        schema = self.schema(cands)
        values = (lmb_values(text, schema) if kind == "lmb" else parse_ini(text)) if text else {}
        procs = running_processes()
        game_running = procs.get((r or {}).get("exe", "vodka.exe"), False)
        redirect = {}
        if kind == "lmb":
            root = r["root"]
            secs = toml_sections(text or "")
            g_, d_, m_ = secs.get("graphics", {}), secs.get("display", {}), secs.get("meta", {})
            launcher = dict(console=m_.get("console", "series-x"), resolution=d_.get("resolution", "default"),
                            dlssPreset=(g_.get("dlss_preset") or "default").upper() if g_.get("dlss_preset") not in
                            (None, "default") else "default", vsync=d_.get("vsync") == "on", profile=m_.get("profile"))
            env = {}
            cfg_path, launcher_paths = path, dict(gameDir=m_.get("game_dir", ""))
            vdir, version = r["bin"], r.get("version")
            runs = larp_sessions(r, game_running)
            crash_files = [os.path.join(root, "data", TITLE_ID, "crashes.log")]
            hint = read_text(os.path.join(root, "logs", "play.log"), 40000) or ""
        elif kind == "larp":
            root = r["root"]
            opts = read_kv_ini(os.path.join(root, "options.ini"))
            launcher = dict(opts)
            launcher["console"] = "series-x/series-s (whichever .cmd you start)"
            if values.get("resolution") and values["resolution"] != "default":
                launcher["resolution"] = values["resolution"]
            env = larp_user_env(root)
            if opts.get("frame_rate"):
                values["frame_rate"] = opts["frame_rate"]     # the launcher passes it as LARP_FRAME_RATE
                redirect["frame_rate"] = "options.ini"
            cfg_path, launcher_paths = os.path.join(root, "options.ini"), dict(gameDir=first_line(os.path.join(root, "game-dir.txt")))
            vdir, version = r["bin"], r.get("version")
            runs = larp_sessions(r, game_running)
            crash_files = [os.path.join(root, "data", TITLE_ID, "crashes.log")]
            hint = read_text(os.path.join(root, "logs", "play.log"), 40000) or ""
        else:
            cfg_path, cfg = read_launcher_config()
            launcher, launcher_paths = cfg.get("launch") or {}, cfg.get("paths") or {}
            env = larp_env()
            vdir = vodka_dir(cfg)
            version = vodka_version(vdir)
            log_text = read_log_tail(os.path.join(launcher_dir(), "logs", "launcher.log"))
            runs = parse_launcher_log(log_text) if log_text else []
            crash_files = [os.path.join(os.path.dirname(c["path"]), "crashes.log") for c in cands]
            hint = ""
        game_dir = launcher_paths.get("gameDir") or ""
        bm = re.search(r"v?(\d+\.\d+\.\d+\.\d+)", game_dir)
        crashes = []
        for cp in crash_files:
            if os.path.isfile(cp):
                crashes += parse_crashes(cp)
        for run in runs:  # launcher-level failures go in the same list
            for e in run["errors"]:
                why, ck = explain(e)
                if why:
                    crashes.append(dict(time=int(run["start"] or 0), pid=None, code=None, inner=None, said=[e],
                                        why=why, kind=ck, file="log (" + run["kind"] + ")"))
        crashes.sort(key=lambda c: c["time"], reverse=True)
        merged = []  # fold repeats of the same crash into one row
        for c in crashes:
            m = merged[-1] if merged else None
            if m and (m["code"], m["inner"], m["why"], m["file"]) == (c["code"], c["inner"], c["why"], c["file"]):
                m["count"] += 1
                m["first"] = c["time"]
            else:
                merged.append(dict(c, count=1, first=c["time"]))
        crashes = merged
        try:
            stable = update_stable(runs, crashes, game_running, [x["key"] for x in schema])
        except Exception:
            stable = load_json(stable_path(), {}).get("snapshots", [])
        try:   # ladders for "raise/lower" in Troubleshooter
            build_ladders(schema, load_json(rfile("auto.json"), {}).get("title_defaults") or {})
        except Exception:
            pass
        cats = list(SCHEMA["categories"])
        for x in schema:
            if x.get("cat") and x["cat"] not in cats:
                cats.append(x["cat"])
        procs["game"] = game_running
        compat = None
        if kind == "vodka" and version:
            compat = load_json(rfile(COMPAT_FILE), {})
            stale = compat.get("version") != version or (compat.get("status") in ("unchecked", "program") and
                                                         time.time() - (compat.get("time") or 0) > 3600)
            if stale and not _compat_busy.get(version):
                _compat_busy[version] = True
                threading.Thread(target=lambda v=version: (vodka_compat_check(v), _compat_busy.pop(v, None)),
                                 daemon=True).start()
            elif compat.get("version") == version and not compat.get("logs") and compat.get("time"):
                try:
                    vodka_compat_logs([x for x in runs if (x.get("start") or 0) > compat["time"]], crashes, version)
                    compat = load_json(rfile(COMPAT_FILE), {})
                except Exception:
                    pass
        _VODKA_VER["v"] = version if kind == "vodka" else None
        _VODKA_VER["lmb"] = kind == "lmb"
        vfit, vmodel_ver = None, None
        if kind == "vodka":
            try:
                hardware_scan(vdir)                     # fills in the screen size when the cache is cold
                g_ = gpu_info(vdir, hint)
                model = vram_model(version)
                vmodel_ver = load_json(rfile(VRAM_MODEL_FILE), {}).get("version") if model else None
                self._fit_inputs = (model, g_, dict(launcher or {}), dict(values), _DISPLAY.get("size"),
                                    vram_observed(path))
                vfit = vram_fit(*self._fit_inputs)
                self._fit_measured = measured_vram(runs, {x["key"] for x in schema})
                if vfit and self._fit_measured:
                    vfit["measured"] = dict(self._fit_measured, same=same_settings(self._fit_measured, values))
            except Exception:
                vfit = None
        tgt_info = None
        if kind == "vodka":
            try:
                tgt_info = dict(target=target_fps() if load_json(rfile("auto.json"), {}).get("target_fps") else None)
            except Exception:
                tgt_info = None
        lmb_nr = None
        if kind == "lmb":
            try:
                lmb_nr = nr_status(r, gpu_info(vdir, hint))
            except Exception:
                lmb_nr = None
        return dict(compat=compat, cap_counts_fg=vodka_08(), mfg_lock=mfg_lock(vdir) if kind == "vodka" else None, vram_fit=vfit, vram_model_version=vmodel_ver, fps_target=tgt_info, lmb_nr=lmb_nr,
            app=APP, app_version=APP_VERSION,
            runner=r, runners=DISCOVERED.get("list") or [], runner_kind=kind,
            settings_path=path, settings_exists=bool(text is not None),
            settings_mtime=os.path.getmtime(path) if text is not None else 0,
            values=values, raw=text or "", redirect=redirect,
            candidates=cands, schema=schema, categories=cats,
            launcher_config_path=cfg_path, launcher=launcher, launcher_paths=launcher_paths,
            vodka_dir=vdir, vodka_version=version if kind == "vodka" else None, runner_version=version,
            runtimes=runtimes(vdir), game_build=bm.group(1) if bm else None, gpu=gpu_info(vdir, hint), env=env,
            processes=procs, stable=stable, runs=runs[-40:], crashes=crashes[:40],
            hw={k: v for k, v in hardware_scan(vdir).items() if k in ("cpu", "cores", "threads", "ram_gb")},
            shortcuts=shortcut_state(),
            ui=dict(tutorial_seen=bool(prefs().get("tutorial_seen")), last_seen_version=prefs().get("last_seen_version"),
                    tabs_seen=prefs().get("tabs_seen") or [], whatsnew_test=prefs().get("whatsnew_test"),
                    launch_prompt=prefs().get("launch_prompt", True), close_prompt=prefs().get("close_prompt", True)),
            nvidia=nv_state(r), drv=drv_state(r),
            bugs=bugs_view(runs),
            fixes_undone=fixes_undone(values) if kind == "vodka" or values else [],
            app_update=update_view(), publisher=publisher_state(),
            leave_alone=load_json(rfile("auto.json"), {}).get("locked", []),
            updates=self._updates(kind, version, vdir, schema, values, launcher, runs),
            mfg=mfg_issues(vdir) if kind == "vodka" else [],
            notes=load_json(os.path.join(TUNER_DIR, "notes.json"), {}),
            history=load_json(rfile("history.json"), [])[-60:],
            backups=self.backups(), profiles=self.profiles(), tuner_dir=rdir(),
        )

    def _updates(self, kind, version, vdir, schema, values, launcher, runs):
        if kind != "vodka":
            return None
        try:
            return updates_view(version, vdir, schema, values, launcher, runs)
        except Exception as e:
            return dict(version=version, error=f"{type(e).__name__}: {e}", groups=[], tips=[], raw=[], versions=[], missing=[])

    def backups(self):
        files = glob.glob(os.path.join(rdir(), "backups", "settings-*.ini")) + \
            glob.glob(os.path.join(rdir(), "backups", "settings-*.toml"))
        files.sort(key=lambda f: os.path.basename(f), reverse=True)     # names start with the date and time
        def vals(f):
            text = read_text(f) or ""
            is_toml = f.endswith(".toml") or re.search(r"(?m)^\s*\[(graphics|raw_block|meta)\]", text)
            return lmb_values(text) if is_toml else parse_ini(text)
        return [dict(name=os.path.basename(f), size=os.path.getsize(f), values=vals(f)) for f in files[:50]]

    def profiles(self):
        out = []
        for f in sorted(glob.glob(os.path.join(rdir(), "profiles", "*.json"))):
            out.append(dict(name=os.path.splitext(os.path.basename(f))[0], values=load_json(f, {})))
        return out

    def save(self, path, changes, expected_mtime):
        with self.lock:
            r = self.runner
            changes = dict(changes)
            text = read_text(path)
            if text is None:
                text = ""
                os.makedirs(os.path.dirname(path), exist_ok=True)
            elif expected_mtime and abs(os.path.getmtime(path) - expected_mtime) > 0.5:
                return dict(ok=False, error="settings.ini changed on disk since you loaded it (the launcher or the "
                                            "F10 menu wrote to it). Reload first so nothing gets lost.")
            schema_by_key = {x["key"]: x for x in self.schema(self.candidates())}
            is_lmb = bool(r and r["kind"] == "lmb")
            for k, v in changes.items():
                sk = schema_by_key.get(k)
                if not re.match(r"^\w+$", k) or (sk and v not in sk["values"]) or not re.match(r"^[\w .%/+\-]+$", v) \
                        or (is_lmb and not sk):
                    return dict(ok=False, error=f"Refused odd value {k} = {v!r}")
            if is_lmb and changes and os.path.isfile(path + ".running") and running_processes().get("larp.exe"):
                pass   # the game reads lmb.toml at start; F10 can still change it while you play
            diff = {}
            if r and r["kind"] == "larp" and "frame_rate" in changes:
                # LarpCity's launcher sets the cap from options.ini (LARP_FRAME_RATE beats settings.ini)
                v = changes["frame_rate"]          # also kept in settings.ini so the F10 menu shows the same cap
                old = read_kv_ini(os.path.join(r["root"], "options.ini")).get("frame_rate", "30")
                write_larp_option(r["root"], "frame_rate", "30" if v == "default" else v)
                diff["frame_rate"] = [old, v]
            parse_ = (lambda s: lmb_values(s, list(schema_by_key.values()))) if is_lmb else parse_ini
            before = parse_(text)
            backup = None
            if changes:
                if text:
                    backup = rfile(f"backups/settings-{now_stamp()}.{'toml' if is_lmb else 'ini'}")
                    shutil.copy2(path, backup)
                new_text = lmb_apply(text, changes, schema_by_key) if is_lmb else apply_changes(text, changes, schema_by_key)
                atomic_write(path, new_text)
                after = parse_(new_text)
                diff.update({k: [before.get(k, "default"), after.get(k)] for k in changes
                             if before.get(k, "default") != after.get(k)})
            hist_path = rfile("history.json")
            hist = load_json(hist_path, [])
            hist.append(dict(time=time.time(), path=path, diff=diff, backup=os.path.basename(backup) if backup else None))
            save_json(hist_path, hist[-500:])
            return dict(ok=True, backup=backup, diff=diff, mtime=os.path.getmtime(path) if os.path.isfile(path) else 0)

    def restore(self, path, name):
        src = rfile("backups/" + os.path.basename(name))
        if not os.path.isfile(src):
            return dict(ok=False, error="backup not found")
        with self.lock:
            if os.path.isfile(path):
                shutil.copy2(path, rfile(f"backups/settings-{now_stamp()}-before-restore{os.path.splitext(path)[1] or '.ini'}"))
            shutil.copy2(src, path)
            os.utime(path, None)
        return dict(ok=True)

DISCOVERED = {"list": None}

def rescan_runners(select=None):
    DISCOVERED["list"] = discover_runners()
    r = select_runner(select, DISCOVERED["list"])
    if LIVE:
        LIVE.set_runner(r)
    return r

# ---------------------------------------------------------------- hardware scan
_hw_cache = {}
_hw_lock = threading.Lock()

def _win_cpu_name():
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k:
            return str(winreg.QueryValueEx(k, "ProcessorNameString")[0]).strip()
    except Exception:
        return None

def _win_ram_gb():
    try:
        import ctypes
        class MS(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
        m = MS()
        m.dwLength = ctypes.sizeof(MS)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
            return round(m.ullTotalPhys / 2**30, 1)
    except Exception:
        pass
    return None

_DISPLAY = {}

def _win_refresh_hz():
    """Refresh rate of the displays on the real graphics card (skips virtual adapters)."""
    try:
        import ctypes
        from ctypes import wintypes
        class DD(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("DeviceName", wintypes.WCHAR * 32),
                        ("DeviceString", wintypes.WCHAR * 128), ("StateFlags", wintypes.DWORD),
                        ("DeviceID", wintypes.WCHAR * 128), ("DeviceKey", wintypes.WCHAR * 128)]
        class DM(ctypes.Structure):
            _fields_ = [("dmDeviceName", wintypes.WCHAR * 32), ("dmSpecVersion", wintypes.WORD),
                        ("dmDriverVersion", wintypes.WORD), ("dmSize", wintypes.WORD),
                        ("dmDriverExtra", wintypes.WORD), ("dmFields", wintypes.DWORD),
                        ("dmUnion", ctypes.c_byte * 16), ("dmColor", ctypes.c_short), ("dmDuplex", ctypes.c_short),
                        ("dmYResolution", ctypes.c_short), ("dmTTOption", ctypes.c_short),
                        ("dmCollate", ctypes.c_short), ("dmFormName", wintypes.WCHAR * 32),
                        ("dmLogPixels", wintypes.WORD), ("dmBitsPerPel", wintypes.DWORD),
                        ("dmPelsWidth", wintypes.DWORD), ("dmPelsHeight", wintypes.DWORD),
                        ("dmDisplayFlags", wintypes.DWORD), ("dmDisplayFrequency", wintypes.DWORD),
                        ("dmRest", wintypes.DWORD * 8)]
        u = ctypes.windll.user32
        found = []
        for i in range(16):
            dd = DD()
            dd.cb = ctypes.sizeof(DD)
            if not u.EnumDisplayDevicesW(None, i, ctypes.byref(dd), 0):
                break
            if not dd.StateFlags & 1:  # not attached to the desktop
                continue
            dm = DM()
            dm.dmSize = ctypes.sizeof(DM)
            if u.EnumDisplaySettingsW(dd.DeviceName, -1, ctypes.byref(dm)):  # ENUM_CURRENT_SETTINGS
                real = any(b in dd.DeviceString.upper() for b in ("NVIDIA", "AMD", "RADEON", "INTEL"))
                found.append((real, bool(dd.StateFlags & 4), int(dm.dmDisplayFrequency),
                              int(dm.dmPelsWidth), int(dm.dmPelsHeight)))
        real = [f for f in found if f[0]] or found
        prim = [f for f in real if f[1]]
        hz = (prim or real)[0][2] if real else None
        if real and (prim or real)[0][3] > 0:
            _DISPLAY["size"] = (prim or real)[0][3:5]   # VODKA's Auto resolution starts from the main screen
        return hz if hz and hz > 1 else None
    except Exception:
        return None

def hardware_scan(vdir, force=False):
    with _hw_lock:
        if _hw_cache and not force:
            return dict(_hw_cache)
        hw = dict(gpu=dict(gpu_info(vdir)), cpu=None, cores=None, threads=os.cpu_count(), ram_gb=None,
                  refresh_hz=None, sources=[])
        logs_ = glob.glob(os.path.join(vdir or "", "RTXMFG-*.log")) + glob.glob(os.path.join(LOCAL, "VODKA", "RTXMFG-*.log"))
        if logs_:  # MFG-Unlocker's log has a ready-made system line
            for log in logs_:
                m = re.search(r"CPU (.+?) with (\d+) logical processors, RAM ([\d.]+) GB", read_text(log, 20000) or "")
                if m:
                    hw.update(cpu=m.group(1).strip(), threads=int(m.group(2)), ram_gb=float(m.group(3)))
                    hw["sources"].append("MFG-Unlocker log")
                    break
        if IS_WIN:
            hw["cpu"] = hw["cpu"] or _win_cpu_name()
            hw["ram_gb"] = hw["ram_gb"] or _win_ram_gb()
            hw["refresh_hz"] = _win_refresh_hz()
            hw["sources"].append("Windows")
        if hw["cpu"]:
            m = re.search(r"(\d+)-Core", hw["cpu"])
            hw["cores"] = int(m.group(1)) if m else (hw["threads"] // 2 if hw["threads"] else None)
        _hw_cache.update(hw)
        return dict(hw)

# relative GPU performance (RTX 4090 = 100), rough public-benchmark ordering
GPU_SCORE = [("5090", 125), ("4090", 100), ("5080", 88), ("4080 SUPER", 84), ("4080", 82), ("5070 Ti", 74),
             ("4070 Ti SUPER", 70), ("3090 Ti", 64), ("4070 Ti", 64), ("3090", 58), ("5070", 60), ("4070 SUPER", 58),
             ("3080 Ti", 56), ("4070", 50), ("3080", 50), ("5060 Ti", 46), ("4060 Ti", 40), ("3070 Ti", 42),
             ("2080 Ti", 38), ("3070", 38), ("5060", 38), ("4060", 33), ("3060 Ti", 32), ("2080", 30), ("3060", 26),
             ("2070", 24), ("2060", 19), ("7900 XTX", 80), ("7900 XT", 70), ("9070 XT", 72), ("9070", 64),
             ("7900 GRE", 60), ("7800 XT", 55), ("6950", 55), ("6900", 52), ("9060 XT", 46), ("7700 XT", 45), ("6800", 45),
             ("6750", 36), ("6700", 34), ("7600", 28), ("6650", 26), ("6600", 24)]

def gpu_score(name):
    for k, v in GPU_SCORE:
        if k in (name or ""):
            return v
    return 30

# quality ladders, lowest -> highest. `DEFAULT_IS` says where "default" sits on the ladder.
LADDERS = {
    "frame_rate": ["default", "40", "60"],
    "upscaler_mode": ["ultra performance", "performance", "balanced", "quality", "ultra quality", "native"],
    "texture_detail": ["2 levels down", "1 level down", "full"],
    "ray_reconstruction": ["off", "on"],
    "draw_scale": ["50%", "60%", "70%", "80%", "90%", "100%", "125%"],
    "crowd_density": ["50%", "65%", "75%", "85%", "100%"],
    "traffic_density": ["50%", "65%", "75%", "85%", "100%"],
}
DEFAULT_IS = {"upscaler_mode": "quality", "texture_detail": "full", "ray_reconstruction": "off",
              "draw_scale": "100%", "crowd_density": "100%", "traffic_density": "100%"}
UNTESTED_LADDER = ["default", "high", "ultra"]
UNTESTED_AUTO = ["directional_shadow_quality", "local_shadow_quality", "shadow_soft_shadows",
                 "global_illumination_quality", "lighting_quality", "reflection_quality", "volumetrics_quality",
                 "water_quality", "particle_quality", "tree_quality", "subsurface_scatter_quality",
                 "texture_streaming_quality"]
# what to raise first when a session ran well, and what to lower first when it ran slow
UP_ORDER = ["frame_rate", "upscaler_mode", "texture_detail", "ray_reconstruction", "draw_scale",
            "crowd_density", "traffic_density"] + UNTESTED_AUTO
DOWN_ORDER = UNTESTED_AUTO[::-1] + ["ray_reconstruction", "upscaler_mode", "draw_scale", "crowd_density",
                                    "traffic_density", "frame_rate"]
VRAM_KEYS = {"texture_detail", "upscaler_mode", "ray_reconstruction", "texture_streaming_quality",
             "reflection_quality", "volumetrics_quality", "water_quality"}
CPU_KEYS = {"draw_scale", "crowd_density", "traffic_density", "tree_quality", "frame_rate"}
GPU_CRASH_KEYS = {"ray_reconstruction", "reflection_quality", "global_illumination_quality",
                  "directional_shadow_quality", "local_shadow_quality", "shadow_soft_shadows", "volumetrics_quality"}

# settings Auto never touches: taste, display, gameplay, engine internals, or found to do nothing
# settings that only do something on NVIDIA cards
NVIDIA_ONLY = {"ray_reconstruction", "reflex", "neural_rendering", "neural_rendering_scale", "dlss_preset",
               "dlss_frame_generation_preset"}

AUTO_EXCLUDE = {
    "raw_reflections", "perf_overlay",
    "frame_pacing", "color_filter", "texture_sharpness", "neural_rendering_style", "neural_rendering_strength",
    "neural_rendering_detail", "neural_rendering_local_tone", "neural_rendering_skin_detail", "neural_rendering_auto_mask",
    "neural_rendering_preset", "neural_rendering_passes",
    "display_mode", "hdr", "gamma", "sync_interval", "resolution", "language", "hud_placement", "hud_scale", "exposure",
    "first_person", "desired_fps", "graphics_quality_preset", "texture_quality", "sharpen_intensity", "motion_blur",
    "motion_blur_limit", "motion_blur_scale", "depth_of_field", "vignette", "aim_vignette", "dark_edges", "heat_haze",
    "taa", "scaling_mode", "upscaler", "upscaler_sharpening", "upscaler_sharpener", "frame_generator", "frame_generation",
    "reflex", "async_compute_enabled", "transfer_queues_enabled", "pipeline_cache_dir", "keep_graphics_pipelines",
    "nvapi_cvv", "damage_models_enabled", "manual_mip_bias", "texture_level_bias", "vehicle_lod_bias",
    # VODKA 0.7.2+: opt-in experiments that cost fps and video memory; only the player turns these on
    "neural_rendering", "neural_rendering_scale", "frame_warp", "frame_warp_reach", "first_person_fov", "panel_scale",
    "rain_fix", "hdr_peak_brightness", "hdr_black_level", "hdr_brightness", "hdr_paper_white", "perf_alerts",
    # VODKA 0.7.7+: controller feel is personal taste, never Auto's call
    "left_stick_sensitivity", "left_stick_curve", "right_stick_sensitivity", "right_stick_curve",
    # VODKA 0.8.0+: overlay look
    "panel_position", "menu_scale", "overlay_opacity"}
# "Extra graphics": more detail than the safe picks, with a higher chance of stutter, streaming hitches or glitches
EXTRA_KEYS = {"map_msaa", "max_tex_upgrades_per_frame", "texture_upgrades_a_frame"}
# bigger number = lower quality for these
INVERSE = {"small_cull_threshold", "decoration_resolution_shift", "decoration_texture_shift",
           "lens_flares_screen_res_div_exponent", "vrs_enabled"}
QUALITY = ["low", "medium", "high", "ultra"]
DYN = {"ladders": {}, "defaults": {}, "classes": {}, "known": set()}

def _num(v):
    try:
        return float(v.rstrip("%").split("/")[0]) / (float(v.split("/")[1]) if "/" in v else 1)
    except (ValueError, ZeroDivisionError, IndexError):
        return None

def build_ladders(schema, title_defaults):
    """A low-to-high quality ladder for every setting Auto may manage, from the values each runner documents."""
    lad, dfl, cls, known = {}, {}, {}, set()
    for x in schema:
        k = x["key"]
        if k in AUTO_EXCLUDE or "no reader of it was found" in x.get("desc", "") or k in LADDERS:
            continue
        vals = [v for v in x["values"] if v != "default"]
        if len(vals) < 2:
            continue
        if set(vals) <= set(QUALITY):
            order = [q for q in QUALITY if q in vals]
        elif set(vals) == {"off", "on"}:
            order = ["on", "off"] if k in INVERSE else ["off", "on"]
        elif all(_num(v) is not None for v in vals):
            order = sorted(vals, key=_num, reverse=k in INVERSE)
        else:
            continue
        lad[k] = order
        td = title_defaults.get(k)
        if td in order:
            dfl[k] = td
            known.add(k)
        elif order[0] in QUALITY:
            dfl[k] = "medium" if "medium" in order else order[len(order) // 2]
        elif "1" in order:
            dfl[k] = "1"
        elif order == ["off", "on"] or order == ["on", "off"]:
            dfl[k] = order[-1]   # console default for a feature switch is usually on
        else:
            dfl[k] = order[len(order) // 2]
        c = x.get("cat", "")
        cls[k] = ("cpu" if k in ("max_tex_upgrades_per_frame", "texture_upgrades_a_frame") else
                  "vram" if re.search(r"texture|streaming|reflection_res|res_x|res_y|hair_gpu", k) else
                  "cpu" if re.search(r"lod|distance|density|tree|grass|vehicle_hd|cull|imposter", k) else "gpu")
    DYN.update(ladders=lad, defaults=dfl, classes=cls, known=known)
    return lad

def ladder(key):
    return LADDERS.get(key) or DYN["ladders"].get(key) or (UNTESTED_LADDER if key in UNTESTED_AUTO else None)

def level(key, value):
    lad = ladder(key)
    if not lad:
        return None
    if value in (None, "default"):
        value = DEFAULT_IS.get(key) or DYN["defaults"].get(key) or value
    if value in lad:
        return lad.index(value)
    return 0 if value == "default" else None

STABLE_FPS = 30   # these runners treat 30 real fps (60 shown with 2x frame gen) as stable

def cap_fps(values):
    v = values.get("frame_rate", "default")
    return int(v) if v.isdigit() else 30   # the console build's own cap; your logs show it holding 30

def fg_mult(values):
    """Frames on screen per real frame: 2 for 2x frame generation, 1 when it's off."""
    m = re.fullmatch(r"(\d)x", str((values or {}).get("frame_generation", "default")))
    return int(m.group(1)) if m and int(m.group(1)) > 1 else 1

def held_by_cap(fps, cap, values):
    """VODKA 0.8+: with frame generation running, the frame rate cap limits frames on SCREEN, so a 60 cap with 2x
    gives at most 30 real. True when real fps sits right at cap / multiplier (well under the cap itself)."""
    mult = fg_mult(values)
    if mult < 2 or not fps or not cap:
        return False
    lim = cap / mult
    return abs(fps - lim) <= 0.06 * lim and fps < 0.8 * cap

_VODKA_VER = {}
TARGET_CHOICES = [40, 50, 60, 72, 90, 120]

def target_fps():
    """The real fps you asked Auto to aim for (Tune tab → Frame rate target), or the 30 fps stable line."""
    v = load_json(rfile("auto.json"), {}).get("target_fps")
    return int(v) if isinstance(v, int) and 20 <= v <= 240 else STABLE_FPS

def cap_for_target(target, values, choices):
    """The smallest frame rate cap that lets you reach <target> real fps. On VODKA 0.8+ with frame generation the cap
    counts generated frames too, so 60 real with 2x needs a 120 cap."""
    need = target * (fg_mult(values) if vodka_08() else 1)
    nums = sorted(int(c) for c in choices if str(c).isdigit())
    if not nums:
        return None
    fit = [c for c in nums if c >= need]
    return str(fit[0] if fit else nums[-1])


def vodka_08():
    """The frame rate cap counts frame-generated frames: VODKA 0.8.0+, and Larp More Better (seen in its own
    overlay: 29 -> 57 fps with 2x under a 60 cap)."""
    return bool(_VODKA_VER.get("lmb")) or _vnum(_VODKA_VER.get("v")) >= (0, 8, 0)

KIND_NAME = {"stream": "crowded textures", "vram": "out of video memory"}
STREAM_DROP_LIMIT = 1000     # cached textures thrown out per session before texture memory counts as crowded
STREAM_KEYS_RX = re.compile(r"^(lod_scale|draw_scale|grass_lod|vehicle_hd_count|texture_streaming_quality|"
                            r"max_tex_upgrades_per_frame|texture_upgrades_a_frame|imposter_quality|tex_lod_scale_\w+)$")

HITCH_WORDS = dict(cpu="CPU preparing the frame", gpu="waiting on the GPU", memory="memory uploads",
                   other="game thread / Windows", compile="shader compiling")

def reflex_bound(run, vals):
    """What limited the frame rate, read from Reflex: it delays each frame only while the graphics card is behind."""
    slp, fps = run.get("reflex_sleep_ms"), run.get("steady_fps") or run.get("fps_median")
    if slp is None or not fps or held_by_cap(fps, cap_fps(vals), vals) or fps >= 0.95 * cap_fps(vals):
        return None
    share = slp / (1000 / fps)
    return "gpu" if share >= 0.12 else "cpu" if share <= 0.03 else None

def evaluate_run(run, crashes, game_running):
    """Classify one play session: crash / vram / stutter / slow / good / short."""
    st, en = run.get("start") or 0, run.get("end") or 0
    dur = run.get("duration_s") or 0
    vals = (run.get("settings") or {}).get("values") or {}
    cap = cap_fps(vals)
    reasons, kind = [], "good"
    crash = [c for c in crashes if c.get("time") and st - 5 <= c["time"] <= en + 90]
    bad_exit = run.get("exit") and not re.match(r"^0(\b|x0+)", run["exit"])
    if crash or bad_exit or (not run.get("finished") and not game_running):
        kind = "crash"
        ck = crash[0].get("kind") if crash else None
        why = crash[0]["why"] if crash and crash[0].get("why") else ("exit " + run["exit"] if bad_exit else
                                                                      "the session ended without a clean close")
        reasons.append("Crashed: " + why)
    vp, vb = run.get("vram_peak_mb"), run.get("vram_budget_mb")
    vram_pct = round(100 * vp / vb) if vp and vb else None
    # Out of video memory means the card actually hit its budget (VODKA logs that), not just a high peak:
    # VODKA keeps a margin under the budget on purpose, so 90-something % with no budget hits is tight but fine.
    press = run.get("mem_pressure", 0)
    adv = run.get("advisor") or []
    adv_vram = [a for a in adv if a[1] == "Vram"]
    if kind == "good" and (press >= 3 or (vram_pct and vram_pct >= 99) or adv_vram):
        kind = "vram"
        if adv_vram and press < 3 and not (vram_pct and vram_pct >= 99):
            reasons.append(f"Video memory ran out: VODKA's own advisor flagged it ({adv_vram[-1][2]}). "
                           f"The tuner's 30-second readings peaked at {vram_pct}%, so it filled up between them")
        else:
            reasons.append(f"Video memory ran out: peak {vp} of {vb} MB ({vram_pct}%), "
                           f"{press} time{'' if press == 1 else 's'} at or over the card's budget")
    elif vram_pct and vram_pct >= 90:
        reasons.append(f"Video memory ran high: peak {vp} of {vb} MB ({vram_pct}%)"
                       + (f", at the budget {press} time{'' if press == 1 else 's'}" if press else
                          ", but it never reached the card's budget, so nothing had to give")
                       + ". Fine for now; Auto won't raise memory-heavy settings from here")
    if adv:
        seen = []
        for a in adv:
            if a[2] not in seen:
                seen.append(a[2])
        if not (adv_vram and len(seen) == 1 and kind == "vram"):
            reasons.append("VODKA's own advisor warned: " + "; ".join(seen[:3]))
    rf, cf = run.get("pc_ram_free_min_mb"), run.get("pc_commit_free_min_mb")
    if cf is not None and cf < 2048:
        reasons.append(f"Your PC nearly ran out of memory: only {cf / 1024:.1f} GB of commit (RAM + page file) was left "
                       "at the lowest. That can crash the game. Close other apps, or let Windows manage the page file size")
    elif rf is not None and rf < 1536:
        reasons.append(f"Your PC's RAM ran low: {rf / 1024:.1f} GB free at the lowest"
                       + (f" (the game used {run['game_ram_max_mb'] / 1024:.1f} GB)" if run.get("game_ram_max_mb") else "")
                       + ". Windows starts swapping to disk, which shows up as stutter. Closing browsers and other apps helps")
    if kind == "good" and run.get("stream_drops", 0) >= STREAM_DROP_LIMIT:
        kind = "stream"
        moved = f"and moved {run['tex_moved']:,} more " if run.get("tex_moved") else ""
        used = f", {vram_pct}% used" if vram_pct else ""
        reasons.append(f"Texture memory got crowded: VODKA threw out {run['stream_drops']:,} cached textures {moved}"
                       f"to make room (the card wasn't full{used}). Thrown-out textures have to load again, which shows "
                       "as pop-in; world and texture detail settings are asking for more than fits")
    hpm = run.get("hitches_per_min_warm") if run.get("hitch_logging", True) else None
    if kind == "good" and run.get("hitch_logging", True) and ((hpm is not None and hpm > 2.0) or run.get("big_hitches_warm", 0) >= 6):
        kind = "stutter"
        reasons.append(f"Stuttered: {hpm} hitches/min after warm-up (shader compiling not counted), "
                       f"{run.get('big_hitches_warm', 0)} over 250 ms")
    fm = run.get("fps_median")
    capped = held_by_cap(fm, cap, vals)
    if capped:
        reasons.append(f"Held by the frame rate cap: with {fg_mult(vals)}x frame generation, VODKA 0.8+ applies the "
                       f"{cap} fps cap to frames on screen, so real fps can't go above {cap // fg_mult(vals)}. "
                       "That's the cap, not your PC.")
    tgt = target_fps()
    line = f"your {tgt} fps target" if tgt != STABLE_FPS else f"{STABLE_FPS} fps, the stable line"
    if kind == "good" and fm is not None and fm < tgt - 1 and not capped:
        kind = "slow"
        reasons.append(f"Below {line}: median {fm:.0f} real fps")
    if kind == "good" and dur < 300:
        kind = "short"
        reasons.append(f"Only {round(dur / 60, 1)} min: play at least 5 minutes so the result means something")
    if kind == "good":
        reasons.append((f"Ran well: {fm:.0f} real fps median, cap {cap}" +
                        (f" ({'target' if tgt != STABLE_FPS else 'stable'} is {tgt}+)" if fm < 0.97 * cap else "")) if fm else "Ran well")
    if not run.get("hitch_logging", True):
        reasons.append("This runner doesn't log hitches, so stutter isn't judged" +
                       (f"; GPU about {run['gpu_busy_median']}% busy" if run.get("gpu_busy_median") is not None else ""))
    if run.get("compile_hitches_warm"):
        reasons.append(f"{run['compile_hitches_warm']} hitches were the runner compiling shaders/pipelines; that fades as "
                       "the cache fills and isn't blamed on settings")
    mix = run.get("hitch_mix") or {}
    n_mix = sum(mix.values())
    bound = None
    busy = run.get("gpu_busy_median")
    if n_mix >= 8:
        cpu_share = (mix.get("cpu", 0) + mix.get("other", 0) * 0.5) / n_mix
        gpu_share = (mix.get("gpu", 0) + mix.get("memory", 0)) / n_mix
        bound = "cpu" if cpu_share >= 0.6 else "gpu" if gpu_share >= 0.6 else "mixed"
        reasons.append("Hitches after warm-up: " + ", ".join(f"{v} {HITCH_WORDS.get(k, k)}" for k, v in
                                                            sorted(mix.items(), key=lambda kv: -kv[1])) +
                       (f" (mostly {'CPU' if bound == 'cpu' else 'GPU'}-side)" if bound in ("cpu", "gpu") else " (a mix, no single cause)"))
    if busy is not None and fm is not None and fm < 0.95 * cap:
        bound = "cpu" if busy < 75 else "gpu" if busy >= 90 else bound   # under the cap with an idle GPU = CPU-bound
        reasons.append(f"GPU about {busy}% busy below the frame cap, so this was {'CPU' if busy < 75 else 'GPU'}-limited"
                       if busy < 75 or busy >= 90 else f"GPU about {busy}% busy")
    rb = reflex_bound(run, vals)
    if rb:                                  # direct evidence beats guessing from a few stutters
        bound = rb
        reasons.append(f"Reflex held frames back {run['reflex_sleep_ms']:.0f} ms on average, waiting on the graphics card: "
                       "GPU-limited" if rb == "gpu" else "Reflex had nothing to wait for below the frame cap: CPU-limited")
    if kind == "crash" and locals().get("ck") in ("setup", "game", "memory"):
        reasons.append("This crash type points at setup/game files/pagefile, not graphics settings")
    return dict(kind=kind, crash_kind=locals().get("ck"), reasons=reasons, start=st, held_by_cap=capped,
                gpu_busy=run.get("gpu_busy_median"), duration_s=dur, fps_median=fm, fps_low=run.get("fps_low"),
                cap=cap, vram_pct=vram_pct, vram_peak_mb=vp, hitches_per_min_warm=hpm, values=vals,
                hitch_mix=mix, bound=bound)

def ram_caps(hw):
    """Highest value Auto may pick for memory-hungry settings, from installed system RAM."""
    ram = hw.get("ram_gb") or 32
    if ram < 12:
        return {"texture_streaming_quality": "medium", "draw_scale": "100%", "tree_quality": "high"}, ram
    if ram < 16:
        return {"texture_streaming_quality": "high", "draw_scale": "100%"}, ram
    if ram < 24:
        return {"texture_streaming_quality": "high"}, ram
    return {}, ram

def cpu_bound_note(hw):
    c, t = hw.get("cores"), hw.get("threads")
    return f"{c}-core CPU" + (f" / {t} threads" if t else "") if c else "CPU"

def initial_preset(hw, launcher, current, include_untested):
    g = hw["gpu"]
    name, vram = g.get("name") or "", (g.get("vram_mb") or 8192) / 1024
    res = re.match(r"(\d+)x(\d+)", (launcher.get("resolution") or "2560x1440"))
    px = (int(res.group(1)) * int(res.group(2))) / (2560 * 1440) if res else 1
    eff = gpu_score(name) / (px ** 0.8)
    cores = hw.get("cores") or 6
    refresh = hw.get("refresh_hz") or 60
    nvidia, series = g.get("vendor") == "nvidia", g.get("rtx_series")
    p, why = {}, {}
    def put(k, v, r):
        p[k], why[k] = v, r
    put("upscaler", "dlss" if nvidia and series else ("xess" if g.get("vendor") == "intel" else "fsr"),
        "DLSS on RTX cards" if nvidia else "FSR/XeSS on non-NVIDIA cards")
    um = ("native" if eff >= 90 else "ultra quality" if eff >= 70 else "quality" if eff >= 52 else
          "balanced" if eff >= 40 else "performance" if eff >= 30 else "ultra performance")
    put("upscaler_mode", um, f"GPU score {eff:.0f} at your output resolution")
    fg_ok = nvidia and series and (series >= 40 or launcher.get("useMfgUnlocker"))
    if fg_ok and refresh >= 100:
        put("frame_generation", "2x", f"{refresh} Hz display and an RTX {series}")
        put("frame_generator", "dlss", "NVIDIA frame generation")
    elif g.get("vendor") in ("amd", "intel") and refresh >= 100 and eff >= 30:
        fgn = "fsr" if g.get("vendor") == "amd" else "xess"
        put("frame_generation", "2x", f"{refresh} Hz display: {fgn.upper()} frame generation (2x)")
        put("frame_generator", fgn, "DLSS frame generation needs an RTX card")
    put("frame_rate", "60" if eff >= 55 else ("40" if eff >= 38 and refresh >= 120 else "default"),
        "base frame cap the GPU should hold")
    if vodka_08() and p.get("frame_generation") in ("2x", "3x", "4x") and refresh >= 120 and p["frame_rate"] == "60":
        put("frame_rate", "120", f"VODKA 0.8+ counts generated frames against the cap: 120 lets {p['frame_generation']} "
                                 f"frame generation reach 60 real fps on your {refresh} Hz display")
    if nvidia:
        put("reflex", current.get("reflex") if current.get("reflex") in ("on", "boost") else "on",
            "lower latency, needed with frame generation")
    if p.get("upscaler") == "dlss":
        put("ray_reconstruction", "on" if vram >= 10 and eff >= 55 else "off",
            "cleaner RT on cards with VRAM to spare" if vram >= 10 and eff >= 55 else "saves VRAM and GPU time")
    put("texture_detail", "full" if vram >= 10 else ("1 level down" if vram >= 8 else "2 levels down"),
        f"{vram:.0f} GB of video memory")
    put("draw_scale", "100%" if cores >= 8 else ("90%" if cores >= 6 else "70%"), f"{cores}-core CPU")
    dens = "100%" if cores >= 8 else ("85%" if cores >= 6 else "65%")
    put("crowd_density", dens, f"{cores}-core CPU")
    put("traffic_density", dens, f"{cores}-core CPU")
    if include_untested and eff >= 60:
        for k in UNTESTED_AUTO[:6]:
            put(k, "high", "strong GPU: start untested quality at high, step to ultra if it holds")
    return p, why

# who to scale back first, per kind of trouble, when starting from max (most likely culprit first)
MAX_BLAME = {
    "vram": ["texture_detail", "upscaler_mode", "ray_reconstruction", "texture_streaming_quality",
             "reflection_quality", "volumetrics_quality", "water_quality", "global_illumination_quality"],
    "stutter": ["draw_scale", "crowd_density", "traffic_density", "tree_quality", "texture_streaming_quality",
                "texture_detail", "particle_quality"],
    "crash": UNTESTED_AUTO + ["ray_reconstruction", "draw_scale", "upscaler_mode", "texture_detail"],
    "slow": ["upscaler_mode", "ray_reconstruction", "global_illumination_quality", "reflection_quality",
             "volumetrics_quality", "directional_shadow_quality", "local_shadow_quality", "shadow_soft_shadows",
             "lighting_quality", "draw_scale", "water_quality", "crowd_density", "traffic_density", "frame_rate"],
}

def max_preset(hw, launcher, include_untested, keys):
    """The most the hardware might run. Never above a ceiling Auto already learned."""
    g = hw["gpu"]
    vram = (g.get("vram_mb") or 8192) / 1024
    res = re.match(r"(\d+)x(\d+)", (launcher.get("resolution") or "2560x1440"))
    px = (int(res.group(1)) * int(res.group(2))) / (2560 * 1440) if res else 1
    eff = gpu_score(g.get("name")) / (px ** 0.8)
    cores = hw.get("cores") or 6
    nvidia, series = g.get("vendor") == "nvidia", g.get("rtx_series")
    refresh = hw.get("refresh_hz") or 60
    p, why = {}, {}
    def put(k, v, r):
        ceil = (keys.get(k) or {}).get("ceiling")
        if ceil is not None and level(k, v) is not None and level(k, ceil) is not None and level(k, v) > level(k, ceil):
            v, r = ceil, r + f" (held at {ceil}: higher caused trouble before)"
        p[k], why[k] = v, r
    um = ("native" if eff >= 70 else "ultra quality" if eff >= 52 else "quality" if eff >= 40 else
          "balanced" if eff >= 30 else "performance")
    put("upscaler", "dlss" if nvidia and series else ("xess" if g.get("vendor") == "intel" else "fsr"),
        "DLSS on RTX cards (frame generation and upscaler mode need it)" if nvidia else "FSR/XeSS (needed for frame generation)")
    put("upscaler_mode", um, f"one notch above the safe pick for GPU score {eff:.0f}")
    put("frame_rate", "60" if eff >= 35 else "40", "highest cap worth trying")
    if nvidia and series and (series >= 40 or launcher.get("useMfgUnlocker")) and refresh >= 90:
        put("frame_generation", "2x", "frame generation on")
    if vodka_08() and p.get("frame_generation") in ("2x", "3x", "4x") and refresh >= 120 and p.get("frame_rate") == "60":
        put("frame_rate", "120", "VODKA 0.8+ counts generated frames against the cap: 120 lets frame generation "
                                 "reach 60 real fps")
    elif g.get("vendor") in ("amd", "intel") and refresh >= 90:
        put("frame_generation", "2x", "frame generation on (FSR/XeSS are 2x on this card)")
        put("frame_generator", "fsr" if g.get("vendor") == "amd" else "xess", "DLSS frame generation needs an RTX card")
    if nvidia and series:
        put("ray_reconstruction", "on" if vram >= 8 else "off", f"{vram:.0f} GB video memory")
    put("texture_detail", "full" if vram >= 8 else "1 level down", f"{vram:.0f} GB video memory")
    put("draw_scale", "125%" if cores >= 8 else "100%", f"{cores}-core CPU")
    put("crowd_density", "100%", "full density")
    put("traffic_density", "100%", "full density")
    if include_untested:
        for k in UNTESTED_AUTO:
            put(k, "ultra" if eff >= 60 else "high", "untested quality at the top" if eff >= 60 else "untested quality high")
    return p, why

class Auto:
    """Remembers, per setting, the last value that ran well ("safe") and the value that caused trouble
    ("ceiling" = highest value allowed). Each click looks at the sessions played since the last click."""
    def __init__(self, tuner):
        self.t = tuner
        pass

    @property
    def path(self):
        return rfile("auto.json")

    def load(self):
        m = load_json(self.path, {})
        if not isinstance(m, dict):
            m = {}
        for k, v in dict(version=1, include_untested=False, steps=[], keys={}).items():
            m.setdefault(k, v)            # e.g. only a frame rate target saved so far
        return m

    def revisit(self, mem, st, cur):
        """Second look at earlier 'slow' decisions with today's rule (30 real fps = stable).
        Returns the changes that were made because of a session that no longer counts as slow."""
        out, done = [], set(tuple(x) for x in mem.get("revisited", []))
        plays = [r for r in st["runs"] if r["kind"] == "Play" and r.get("settings") and r.get("start")]
        prev_t = 0
        for i, step in enumerate(mem.get("steps", [])):
            t = step["time"]
            perf = {k: c for k, c in (step.get("changes") or {}).items() if len(c) > 2 and c[2] == "perf"}
            if step.get("verdict") == "slow" and perf:
                sess = [r for r in plays if prev_t < r["start"] <= t]
                evs = [evaluate_run(r, st["crashes"], False) for r in sess]
                if evs:
                    latest = evs[-1]["values"]
                    grp = [e for e in evs if e["values"] == latest]
                    if not any(e["kind"] in ("slow", "crash", "vram", "stream", "stutter") for e in grp):
                        fps = max((e["fps_median"] or 0) for e in grp)
                        for k, (frm, to, _kind) in perf.items():
                            if (t, k) in done or cur.get(k, "default") != to:
                                continue   # already handled, or you changed it since
                            out.append(dict(id=f"{int(t)}:{k}", step_time=t, key=k, frm=frm, to=to, fps=fps,
                                            when=t))
            prev_t = t
        return out

    def plan(self, include_untested=None, mode=None, remax=False, extra_locked=None, reapply=None, include_extra=None):
        mem = self.load()
        was_untested, was_extra = bool(mem.get("include_untested")), bool(mem.get("include_extra"))
        if include_extra is not None:
            mem["include_extra"] = bool(include_extra)
        extra = bool(mem.get("include_extra"))
        locked = set(mem.get("locked", [])) | set(extra_locked or [])
        mem["locked"] = sorted(locked)
        testing = bugs_testing_keys()        # fixes being tested from the Troubleshooter stay put
        locked = locked | testing
        mem.setdefault("mode", "climb")
        if include_untested is not None:
            mem["include_untested"] = bool(include_untested)
        if mode in ("climb", "max"):
            mem["mode"] = mode
        maxmode = mem["mode"] == "max"
        st = self.t.state()
        hw = hardware_scan(st["vodka_dir"])
        cur = dict(st["values"])
        schema = {x["key"]: x for x in st["schema"]}
        last_step = mem["steps"][-1] if mem["steps"] else None
        since = last_step["time"] if last_step else 0
        plays = [r for r in st["runs"] if r["kind"] == "Play" and r.get("settings") and (r.get("start") or 0) > since]
        game_running = st["processes"].get("game")
        evals = [evaluate_run(r, st["crashes"], game_running) for r in plays]
        changes, notes, learned_updates = {}, [], {}
        keys = mem["keys"]
        # learn the game's own values from the logs, then build a ladder for every quality setting
        tdef = dict(mem.get("title_defaults") or {})
        for run in st["runs"]:
            tdef.update(run.get("title_defaults") or {})
        mem["title_defaults"] = tdef
        build_ladders(st["schema"], tdef)
        def allowed(k):
            if k in EXTRA_KEYS:
                return k in schema and ladder(k) and extra
            return k in schema and ladder(k) and (schema[k].get("section") != "untested" or mem["include_untested"])
        CAT_ORDER = ["Upscaling & frame generation", "Lighting & shadows", "Ray tracing & reflections",
                     "Textures & streaming", "Water, fog & particles", "Detail & distance", "World & CPU load"]
        dyn_keys = sorted((k for k in DYN["ladders"] if k not in UP_ORDER),
                          key=lambda k: (CAT_ORDER.index(schema[k].get("cat")) if schema.get(k, {}).get("cat") in CAT_ORDER
                                         else 99, k))
        managed_all = [k for k in UP_ORDER + dyn_keys if allowed(k)]
        VR = VRAM_KEYS | {k for k, c in DYN["classes"].items() if c == "vram"}
        CP = CPU_KEYS | {k for k, c in DYN["classes"].items() if c == "cpu"}
        GP = GPU_CRASH_KEYS | {k for k, c in DYN["classes"].items() if c == "gpu"}
        dyn_down = [k for k in dyn_keys if k in GP] + [k for k in dyn_keys if k in VR] + [k for k in dyn_keys if k in CP]
        down_order = DOWN_ORDER + [k for k in dyn_down if k not in DOWN_ORDER]
        slow_order = MAX_BLAME["slow"] + [k for k in dyn_down if k not in MAX_BLAME["slow"]]
        managed = [k for k in managed_all if k not in locked]   # "Ignore"d settings are never changed

        def k_state(k):
            return keys.setdefault(k, dict(safe="default", ceiling=None, verified=[], bad=[]))

        RAM_CAP, ram_gb = ram_caps(hw)

        def set_change(k, v, why, kind):
            if k in locked or k in NEW_KEYS:
                return
            if (hw.get("gpu") or {}).get("vendor") in ("amd", "intel"):
                if k in NVIDIA_ONLY:
                    return                      # does nothing (or can't run) on this card
                if k == "frame_generator" and v == "dlss":
                    v = "fsr" if hw["gpu"]["vendor"] == "amd" else "xess"
            c = cur.get(k, "default")
            cap_ = RAM_CAP.get(k)
            if cap_ and kind in ("initial", "max", "up") and level(k, v) is not None and level(k, cap_) is not None \
                    and level(k, v) > level(k, cap_):
                if level(k, c) is not None and level(k, c) >= level(k, cap_):
                    return
                v, why = cap_, why + f" (held at {cap_}: {ram_gb:.0f} GB of system RAM)"
            if kind in ("initial", "max") and level(k, v) is not None and level(k, v) == level(k, c):
                guessed = c == "default" and k in DYN["ladders"] and k not in DYN["known"] and k not in DEFAULT_IS
                if not (kind == "max" and guessed):
                    return  # same level already (e.g. default == 100%), don't write it out
            if v != c and v in schema[k]["values"]:
                changes[k] = dict(frm=cur.get(k, "default"), to=v, why=why, kind=kind)

        # second look at earlier decisions made under the old "below the cap = slow" rule
        revisit = self.revisit(mem, st, cur)
        chosen = {r["id"] for r in revisit} if reapply is None else set(reapply)
        restores = [r for r in revisit if r["id"] in chosen and r["key"] not in locked]
        judged = evals
        if evals:
            latest = evals[-1]["values"]
            judged = [e for e in evals if e["values"] == latest]
            if len(judged) < len(evals):
                notes.append(f"{len(evals) - len(judged)} earlier session(s) used different settings; judging the "
                             f"{len(judged)} played with your current ones.")
        bad = [e for e in judged if e["kind"] in ("vram", "stream", "stutter") or
               (e["kind"] == "crash" and e.get("crash_kind") not in ("setup", "game", "memory"))]
        for e in evals:
            if e["kind"] == "crash" and e.get("crash_kind") in ("setup", "game", "memory"):
                notes_pre = f"A crash on {datetime.datetime.fromtimestamp(e['start']).strftime('%b %d %H:%M')} wasn't " \
                            f"caused by graphics settings ({e['reasons'][0][9:]}), so it isn't held against them."
                learned_updates.setdefault("_notes", []).append(notes_pre)
        slow = [e for e in judged if e["kind"] == "slow"]
        good = [e for e in evals if e["kind"] == "good"]
        good_now = [e for e in judged if e["kind"] == "good"]
        verdict = "bad" if bad else "slow" if slow else "good" if good_now else ("short" if evals else "none")
        tgt = target_fps()
        tgt_set = tgt != STABLE_FPS
        tgt_line = f"your {tgt} fps target" if tgt_set else f"the {STABLE_FPS} fps stable line"

        # 0. fixes you confirmed in the Troubleshooter are limits: Auto never goes back above them
        synced = set(mem.get("bug_synced") or [])
        for b in bugs_load():
            if b.get("status") not in ("fixed", "helped") or b["id"] in synced:
                continue
            synced.add(b["id"])
            for k, (frm, to) in fix_pairs(b).items():
              lad, lv = ladder(k), level(k, frm)
              if not lad or lv is None:
                continue
              lt = level(k, to)
              if lt is not None and lt >= lv:
                continue                      # the fix raised it or turned something on: nothing to cap
              cap_ = to if lt is not None else lad[max(0, lv - 1)]
              ks = k_state(k)
              if ks["ceiling"] is None or (level(k, ks["ceiling"]) or 0) > level(k, cap_):
                  ks["ceiling"] = cap_
              ks["bad"].append(dict(value=frm, reason=b["symptom"], time=b.get("answered_at") or time.time(), from_report=True))
              if level(k, ks["safe"]) is not None and level(k, ks["safe"]) > level(k, cap_):
                  ks["safe"] = cap_
              notes.append(f"{k} stays at {cap_} or lower: you confirmed lowering it {'fixed' if b['status'] == 'fixed' else 'helped with'} {SYM_BY_ID.get(b['symptom'], {}).get('label', b['symptom']).lower()}.")
        mem["bug_synced"] = sorted(synced)

        # 1. good sessions: every managed value they used is now proven safe
        for e in good:
            for k in managed:
                v = e["values"].get(k, "default")
                ks = k_state(k)
                if level(k, v) is not None and (level(k, ks["safe"]) is None or level(k, v) >= level(k, ks["safe"])):
                    ks["safe"] = v
                if v not in ks["verified"]:
                    ks["verified"].append(v)
        okd = []
        if good:
            gv = good[-1]["values"]
            okd = [f"{k}={gv.get(k, 'default')}" for k in managed_all]

        if verdict == "bad":
            e = bad[-1]
            used = e["values"]
            suspects = [k for k in managed_all if level(k, used.get(k, "default")) is not None
                        and level(k, used.get(k, "default")) > (level(k, k_state(k)["safe"]) or 0)
                        and used.get(k, "default") not in k_state(k)["verified"]]
            untested_set = {k for k in schema if schema[k].get("section") == "untested"}
            SK_ = {k for k in schema if STREAM_KEYS_RX.match(k)}
            focus = VR if e["kind"] == "vram" else SK_ if e["kind"] == "stream" else \
                ((GP | VR) if e.get("bound") == "gpu" else CP | {"texture_detail", "texture_streaming_quality"}) \
                if e["kind"] == "stutter" else GP | VR | untested_set
            locked_sus = [k for k in suspects if k in locked]
            suspects = [k for k in suspects if k not in locked]
            pref = [k for k in suspects if k in focus] or suspects
            if locked_sus:
                notes.append("Left alone because you chose to keep them: " + ", ".join(locked_sus) +
                             (". Trying other settings instead." if not pref else "."))
            if not pref and (e["kind"] in ("vram", "stream", "stutter") or locked_sus):
                # nothing (unlocked) new to blame: ease the load one step on something else instead
                pool = VR if e["kind"] == "vram" else SK_ if e["kind"] == "stream" else ((GP | VR) if e.get("bound") == "gpu" else (CP | VR)) \
                    if e["kind"] == "stutter" else GP | VR | CP
                order = [k for k in down_order if k in managed and k in pool]
                for k in order:
                    v = used.get(k, "default")
                    lv = level(k, v)
                    if lv and lv > 0:
                        lad, ks = ladder(k), k_state(k)
                        ks["ceiling"] = lad[lv - 1]
                        ks["bad"].append(dict(value=v, reason=e["kind"], time=time.time()))
                        set_change(k, lad[lv - 1], dict(vram="Video memory ran out", stream="Texture memory got crowded", stutter="Stutter").get(e["kind"], e["kind"]) + (f", keeping {', '.join(locked_sus)} as you asked"
                                   if locked_sus else " even with proven values") + f": one step down from {v}", "perf")
                        break
                pref = []
            elif not pref:
                notes.append(f"Last session: {'; '.join(e['reasons'])}. None of the auto-managed settings were "
                             "above their last safe value, so this probably isn't a graphics-setting problem "
                             "(see Sessions & crashes). Nothing changed.")
                manual = [k for k in schema if schema[k]["section"] == "untested" and
                          used.get(k, "default") != "default" and k not in managed]
                if manual:
                    notes.append("You set these untested options by hand; try them at default: " + ", ".join(manual))
            if maxmode and pref:
                order = MAX_BLAME.get(e["kind"], MAX_BLAME["crash"])
                def rank(k):
                    base = order.index(k) if k in order else 50
                    if e["kind"] == "crash" and schema.get(k, {}).get("section") == "untested":
                        base -= 100       # untested settings are the likeliest crash causes
                    return base
                ranked = sorted(pref, key=rank)
                n = 3 if e["kind"] == "crash" else 2
                for k in ranked[:n]:
                    ks, badv = k_state(k), used.get(k, "default")
                    lad, lv = ladder(k), level(k, badv)
                    lower = lad[lv - 1] if lv and lv > 0 else lad[0]
                    ks["bad"].append(dict(value=badv, reason=e["kind"], time=time.time(), suspected=True))
                    ks["ceiling"] = lower
                    set_change(k, lower, f"{e['kind']} — most likely culprit with {badv}: scaled back one step", "revert")
                rest = ranked[n:]
                if rest:
                    notes.append("Not proven safe yet, left alone this round: " + ", ".join(rest) +
                                 ". If the problem comes back, they're next in line.")
                pref = []
            for k in pref:
                ks = k_state(k)
                badv = used.get(k, "default")
                ks["bad"].append(dict(value=badv, reason=e["kind"], time=time.time()))
                lad = ladder(k)
                lv = level(k, badv)
                ks["ceiling"] = lad[lv - 1] if lv and lv > 0 else lad[0]
                target = ks["safe"]
                if level(k, target) is not None and level(k, target) > level(k, ks["ceiling"]):
                    target = ks["ceiling"]
                set_change(k, target, f"{e['kind']} with {badv}: back to last safe value {target}, "
                                          f"won't go above {ks['ceiling']} again", "revert")
        elif verdict == "slow":
            e = slow[-1]
            lowered = 0
            order_ = slow_order if maxmode else down_order
            if tgt_set:
                order_ = [k for k in order_ if k != "frame_rate"]   # the cap is set by your target, never lowered
            if e.get("bound") == "cpu":
                order_ = [k for k in order_ if k in CP] + [k for k in DOWN_ORDER + slow_order if k in CP and k not in order_] \
                    + [k for k in order_ if k not in CP]
                notes.append(f"That session was CPU-limited ({cpu_bound_note(hw)}), so CPU-heavy settings go down first "
                             "instead of graphics quality.")
            for k in order_:
                if lowered >= (2 if maxmode else 1):
                    break
                if k not in managed:
                    continue
                v = e["values"].get(k, "default")
                lv = level(k, v)
                if lv and lv > 0:
                    lad = ladder(k)
                    ks = k_state(k)
                    ks["ceiling"] = lad[lv - 1]
                    set_change(k, lad[lv - 1], f"ran at {e['fps_median']:.0f} real fps, under {tgt_line}: "
                                               f"one step down from {v}", "perf")
                    lowered += 1
        elif verdict == "good" and mem["steps"] and good_now[-1].get("held_by_cap") and "frame_rate" not in locked \
                and cur.get("frame_rate", "default") != "120" and "120" in schema.get("frame_rate", {}).get("values", []) \
                and (hw.get("refresh_hz") or 0) >= 120:
            e = good_now[-1]
            changes["frame_rate"] = dict(frm=cur.get("frame_rate", "default"), to="120", kind="up",
                                         why=f"ran at {e['fps_median']:.0f} real fps, held there by the {e['cap']} fps cap: "
                                             f"with frame generation VODKA counts generated frames against it. 120 lets "
                                             f"it reach {120 // fg_mult(e['values'])} real fps on your {hw['refresh_hz']} Hz display")
            notes.append("Only the frame rate cap was raised this time, so the next session shows what your PC really does.")
        elif verdict == "good" and mem["steps"]:   # first click uses the hardware preset instead
            e = good_now[-1]
            fm, fl = e["fps_median"] or 0, e["fps_low"] or 0
            # room to raise something: holding the cap, or comfortably above the 30 fps stable line
            headroom = (fm >= 0.97 * e["cap"] or (fm >= tgt * 1.2 and fl >= tgt)) \
                and (e["hitches_per_min_warm"] or 0) <= 1.5
            vram_room = (e["vram_pct"] or 0) < 80
            if not headroom and mem["steps"]:
                notes.append(f"Ran well ({e['fps_median']:.0f} real fps, {e['hitches_per_min_warm']} GPU hitches/min) but "
                             f"close to {tgt_line}, so nothing was raised. These settings are "
                             "your sweet spot.")
            else:
                raised = 0
                for k in managed:
                    if raised >= 1:   # one change per session, so a problem points at one setting
                        break
                    if k in VRAM_KEYS and not vram_room:
                        continue
                    if k == "ray_reconstruction" and cur.get("upscaler") != "dlss":
                        continue
                    v = cur.get(k, "default")
                    lv, lad, ks = level(k, v), ladder(k), k_state(k)
                    if lv is None or lv >= len(lad) - 1:
                        continue
                    nxt = lad[lv + 1]
                    if ks["ceiling"] is not None and level(k, nxt) > level(k, ks["ceiling"]):
                        continue
                    if k == "draw_scale" and nxt == "125%" and (hw.get("cores") or 0) < 8:
                        continue
                    if k in CP and e.get("bound") == "cpu":
                        continue   # the CPU was already the limit: spend headroom on graphics instead
                    set_change(k, nxt, f"ran well at {v} ({e['fps_median']:.0f} fps, VRAM {e['vram_pct']}%): try {nxt}",
                               "up")
                    raised += 1
                if not raised:
                    notes.append("Everything auto-managed is at its highest allowed value. You've found your ceiling.")
        for r in restores:   # undo the misjudged step-down and lift the limit it set
            k = r["key"]
            ks = k_state(k)
            ks["bad"] = [b for b in ks["bad"] if b.get("reason") != "slow"]
            lv = [level(k, b["value"]) for b in ks["bad"] if level(k, b["value"]) is not None]
            ks["ceiling"] = ladder(k)[max(0, min(lv) - 1)] if lv and ladder(k) else None
            if k in changes and changes[k]["kind"] in ("perf", "up"):
                del changes[k]
            if k not in changes:
                set_change(k, r["frm"], f"was lowered after a session at {r['fps']:.0f} real fps that the old rule "
                                        f"called slow; that's above {STABLE_FPS}, so putting {r['frm']} back", "restore")
        mem.setdefault("revisited", [])
        for r in restores:
            mem["revisited"].append([r["step_time"], r["key"]])
        def top_for(k):
            lad = ladder(k)
            top = lad[-1]
            if not extra and DYN["classes"].get(k) == "cpu" and _num(top) is not None:
                # 4x draw/texture distance is a CPU and streaming hog: stop at 2x the scale's own normal value
                # (the middle of a 7-step scale: 1 on VODKA's 0.25-4 scales, 4 or 8 on LMB's far-texture scales)
                nums = [_num(v) for v in lad]
                base = nums[3] if len(lad) == 7 and None not in nums and nums[3] else 1.0
                if _num(top) > 2 * base:
                    fits = [v for v in lad if _num(v) is not None and _num(v) <= 2 * base]
                    top = fits[-1] if fits else top
            ceil = (keys.get(k) or {}).get("ceiling")
            if ceil is not None and level(k, ceil) is not None and level(k, top) > level(k, ceil):
                top = ceil
            now_l, top_l = level(k, cur.get(k, "default")), level(k, top)
            if ceil is None and now_l is not None and top_l is not None and now_l > top_l:
                top = cur[k]        # a max preset never lowers what you already run higher
            return top
        # a box ticked just now: its settings get values right away, not one per session
        newly = []
        if mem["include_untested"] and not was_untested:
            newly += [k for k in managed if schema.get(k, {}).get("section") == "untested"]
        if extra and not was_extra:
            newly += [k for k in managed if k in EXTRA_KEYS or (DYN["classes"].get(k) == "cpu" and k in DYN["ladders"])]
        if newly and mem["steps"] and not (maxmode and remax):
            for k in dict.fromkeys(newly):
                if k in changes:
                    continue
                if maxmode:
                    set_change(k, top_for(k), "box just ticked: top of its scale (max mode)", "max")
                else:
                    lad, lc = ladder(k), level(k, cur.get(k, "default"))
                    if lc is not None and lc < len(lad) - 1:
                        nxt = lad[lc + 1]
                        if level(k, nxt) <= level(k, top_for(k)):
                            set_change(k, nxt, "box just ticked: one step above the game's own value", "up")
            notes.append(f"You just ticked a box, so its {len(set(newly))} settings get their starting values now"
                         + (" (top of each scale)." if maxmode else " (one step above the game's own values)."))
        if maxmode and (remax or not mem["steps"]):
            changes.clear()
            preset, why = max_preset(hw, st["launcher"], mem["include_untested"], keys)
            for k in managed_all:
                if k in preset or k not in DYN["ladders"]:
                    continue
                top = top_for(k)
                ceil = (keys.get(k) or {}).get("ceiling")
                preset[k], why[k] = top, "top of its scale" + (" (capped: higher caused trouble before)" if top == ceil else "")
            for k, v in preset.items():
                if k in schema:
                    set_change(k, v, "max preset: " + why[k], "max")
            notes.append("Starting from the most your PC might handle. After each session, whatever caused trouble "
                         "gets scaled back, and whatever ran well is OK'd.")
        elif not mem["steps"]:
            # first click: hardware preset, but never below what your sessions already proved fine
            preset, why = initial_preset(hw, st["launcher"], cur, mem["include_untested"])
            for k, v in preset.items():
                if k not in schema or k in changes:
                    continue
                lv, lc = level(k, v), level(k, cur.get(k, "default"))
                if lv is not None and lc is not None and lc > lv and cur.get(k, "default") in k_state(k)["verified"]:
                    continue  # current value is higher and proven
                set_change(k, v, "hardware preset: " + why[k], "initial")
        if tgt_set and "frame_rate" in schema and "frame_rate" not in locked:
            proj_ = dict(cur)
            proj_.update({k: c["to"] for k, c in changes.items()})
            want = cap_for_target(tgt, proj_, schema["frame_rate"]["values"])
            now_ = proj_.get("frame_rate", "default")
            now_n = int(now_) if str(now_).isdigit() else 30
            if want and int(want) > now_n:
                mult_ = fg_mult(proj_) if vodka_08() else 1
                changes["frame_rate"] = dict(frm=cur.get("frame_rate", "default"), to=want, kind="up",
                                             why=f"your {tgt} fps target" + (f": with {mult_}x frame generation VODKA counts "
                                                 f"generated frames against the cap, so it needs {want}" if mult_ > 1 else ""))
        fg_on = (changes.get("frame_generation", {}).get("to") or cur.get("frame_generation", "default")) in \
            ("2x", "3x", "4x", "5x", "6x")
        up_now = changes.get("upscaler", {}).get("to") or cur.get("upscaler", "default")
        if fg_on and up_now in ("default", "off") and "upscaler" in schema and "upscaler" not in locked:
            g = hw["gpu"]
            want = "dlss" if g.get("vendor") == "nvidia" and g.get("rtx_series") else "fsr"
            if want in schema["upscaler"]["values"]:
                changes["upscaler"] = dict(frm=up_now, to=want, kind="initial",
                                           why="frame generation is on but no DLSS/FSR upscaler is, so it was doing "
                                               "nothing; turning the upscaler on")
        # VODKA 0.8.0+: check a fresh hardware preset against VODKA's own video memory estimate before it's written.
        # Later steps go by what your sessions actually measured, which beats any estimate.
        if not mem["steps"] or (maxmode and remax):
            try:
                model = vram_model(st.get("vodka_version"), fetch=False)
                proj = dict(cur)
                proj.update({k: c["to"] for k, c in changes.items()})
                fit = vram_fit(model, st.get("gpu") or {}, st.get("launcher") or {}, proj, _DISPLAY.get("size"),
                               vram_observed(st.get("settings_path")),
                               locked=set(locked) | {"neural_rendering", "frame_warp"})
                if fit and fit["verdict"] != "fits":
                    gb = lambda mb: f"{mb / 1024:.1f}"
                    kind_ = "max" if maxmode else "initial"
                    done = []
                    for tr in fit["trims"]:
                        if tr["launcher"] or tr["key"] not in schema:
                            continue
                        before = dict(changes)
                        set_change(tr["key"], tr["value"], f"VODKA's video memory estimate: saves about "
                                   f"{gb(tr['saves_mb'])} GB so the picks fit your card", kind_)
                        name = schema[tr["key"]].get("label") or tr["key"]
                        if changes != before and name not in done:
                            done.append(name)
                    lt = [tr for tr in fit["trims"] if tr["launcher"]]
                    msg = (f"VODKA's own estimate put these picks at about {gb(fit['estimated_mb'])} GB of the "
                           f"{gb(fit['budget_mb'])} GB it can use")
                    if done:
                        proj.update({k: c["to"] for k, c in changes.items()})
                        after = vram_fit(model, st.get("gpu") or {}, st.get("launcher") or {}, proj, _DISPLAY.get("size"))
                        notes.append(msg + f", so Auto also lowered {', '.join(done)}"
                                     + (f" (now about {gb(after['estimated_mb'])} GB)." if after else "."))
                    elif fit["verdict"] == "over":
                        notes.append(msg + ". Watch the first session for texture pop-in or stutter.")
                    else:
                        notes.append(msg + ": it fits, but busy areas may soften distant textures.")
                    if lt:
                        names = {"console": "Console quality → Series S", "dlssPreset": "DLSS preset → default",
                                 "dlssInt8": "DLSS INT8 → off"}
                        notes.append("VODKA would also suggest, in its launcher: " +
                                     ", ".join(names.get(x["key"], x["key"]) for x in lt) + ".")
            except Exception:
                pass
        notes[:0] = learned_updates.get("_notes", [])
        if okd and verdict == "good":
            notes.insert(0, "OK'd: these ran well and are now marked safe: " + ", ".join(okd))
        if verdict == "none" and mem["steps"]:
            notes.append("No play session since the last auto step. Play at least 5 minutes, then press Auto again.")
        if verdict == "short":
            notes.append("The sessions since the last step were under 5 minutes, so there's nothing to judge yet.")
        if game_running:
            notes.append("The game is running: finish the session first, so it can be judged.")
        hands_off = [k for k in changes if schema.get(k, {}).get("auto") is False]
        for k in hands_off:          # e.g. Larp More Better's personal, launcher-only and experimental settings
            changes.pop(k, None)
        return dict(hardware=hw, verdict=verdict, sessions=evals, changes=changes, notes=notes, target_fps=tgt if tgt_set else None,
                    learned={k: v for k, v in keys.items() if k in managed or v.get("bad")},
                    include_untested=mem["include_untested"], mode=mem["mode"], locked=mem["locked"],
                    managed_count=len(managed_all),
                    include_extra=extra,
                    extra_count=len([k for k in EXTRA_KEYS if k in schema]),
                    untested_count=len([k for k in UP_ORDER + dyn_keys if k in schema and ladder(k)
                                        and schema[k].get("section") == "untested"]),
                    untested_extra=0 if mem["include_untested"] else
                    len([k for k in UP_ORDER + dyn_keys if k in schema and ladder(k) and schema[k].get("section") == "untested"]),
                    revisit=revisit, reapply=sorted(chosen), steps=len(mem["steps"]), memory=mem,
                    settings_path=st["settings_path"], settings_mtime=st["settings_mtime"])

    def apply(self, include_untested, mode=None, remax=False, extra_locked=None, reapply=None, include_extra=None):
        pl = self.plan(include_untested, mode, remax, extra_locked, reapply, include_extra)
        mem_r = pl["memory"]
        # declined second-look items are also marked, so they aren't offered again
        for r in pl["revisit"]:
            if [r["step_time"], r["key"]] not in mem_r["revisited"]:
                mem_r["revisited"].append([r["step_time"], r["key"]])
        mem = pl.pop("memory")
        ch = {k: c["to"] for k, c in pl["changes"].items()}
        res = dict(ok=True, diff={})
        if ch:
            res = self.t.save(pl["settings_path"], ch, pl["settings_mtime"])
            if not res.get("ok"):
                return res
        # a step is recorded even with no changes, so the sessions just judged aren't judged twice
        mem["steps"].append(dict(time=time.time(), verdict=pl["verdict"], mode=pl["mode"], remax=bool(remax),
                                 changes={k: [c["frm"], c["to"], c["kind"]] for k, c in pl["changes"].items()}))
        mem["steps"] = mem["steps"][-200:]
        save_json(self.path, mem)
        res["changes"] = pl["changes"]
        return res

    def forget(self):
        if os.path.isfile(self.path):
            shutil.copy2(self.path, self.path + f".{now_stamp()}.bak")
            os.remove(self.path)
        return dict(ok=True)

# ---------------------------------------------------------------- stable snapshots
STABLE_KEEP = 10

def stable_path():
    return rfile("stable.json")

def update_stable(runs, crashes, game_running, schema_keys):
    """Every session judged 'good' saves the settings it really used (from the log), newest first.
    Identical settings are merged so the list holds distinct configurations."""
    data = load_json(stable_path(), dict(snapshots=[], seen=[]))
    seen = set(data.get("seen", []))
    changed = False
    for r in runs:
        if r["kind"] != "Play" or not r.get("settings") or not r.get("start"):
            continue
        sid = int(r["start"])
        if sid in seen:
            continue
        if game_running and r is runs[-1] and not r.get("finished"):
            continue  # still being played
        e = evaluate_run(r, crashes, game_running)
        seen.add(sid)
        changed = True
        if e["kind"] != "good":
            continue
        vals = {k: e["values"].get(k, "default") for k in schema_keys}
        key = json.dumps(vals, sort_keys=True)
        snap = next((s for s in data["snapshots"] if json.dumps(s["values"], sort_keys=True) == key), None)
        metrics = dict(fps_median=e["fps_median"], fps_low=e["fps_low"], cap=e["cap"], vram_pct=e["vram_pct"],
                       hitches_per_min=e["hitches_per_min_warm"], minutes=round(e["duration_s"] / 60, 1))
        if snap:
            snap.update(time=e["start"], good_sessions=snap.get("good_sessions", 1) + 1, metrics=metrics)
        else:
            data["snapshots"].append(dict(id=sid, time=e["start"], values=vals, good_sessions=1, metrics=metrics))
    if changed:
        data["snapshots"].sort(key=lambda s: s["time"], reverse=True)
        pinned = [s for s in data["snapshots"] if s.get("pinned")]
        rest = [s for s in data["snapshots"] if not s.get("pinned")]
        data["snapshots"] = (pinned + rest[:max(0, STABLE_KEEP - len(pinned))])
        data["snapshots"].sort(key=lambda s: s["time"], reverse=True)
        data["seen"] = sorted(seen)[-500:]
        save_json(stable_path(), data)
    return data["snapshots"]

# ---------------------------------------------------------------- live session watcher
class LiveWatcher:
    """Tails the runner's log while you play and keeps running numbers for the Live tab.
    VODKA: one launcher.log with every session. LarpCity: play.log (+ play.log.err while running), new each launch."""
    def __init__(self):
        self.lock = threading.Lock()
        self.runner = None
        self.reset_files()
        self.last_proc_check = 0
        self.running = False
        self.ended_events = []   # finished sessions not yet shown to the page
        self.vodka_open = None   # launcher or game open; AMD driver settings swap in and out with it
        threading.Thread(target=self.loop, daemon=True).start()

    def reset_files(self):
        r = self.runner or {}
        self.kind = r.get("kind", "vodka")
        self.exe = r.get("exe", "vodka.exe")
        if self.kind in ("larp", "lmb"):
            self.path = os.path.join(r["root"], "logs", "play.log")
            self.err_path = self.path + ".err"
        else:
            self.path = os.path.join(launcher_dir(), "logs", "launcher.log")
            self.err_path = None
        self.offset, self.partial, self.err_offset, self.err_partial = 0, "", 0, ""
        self.s, self.larp_sig, self.larp_done = None, None, False
        self.err_seen_after_done = False
        self.booted = False

    def set_runner(self, r):
        with self.lock:
            self.runner = r
            self.reset_files()
            self.last_proc_check = 0

    def new_session(self, ts=None):
        return dict(start=ts, last=ts, settings=None, fps=[], vram=[], hitches=[], fg_paused=0, events=[],
                    ended=False, exit=None, lines=0, advisor=[])

    def bootstrap(self):
        """Pick up the latest session (even one in progress) from the end of the log."""
        try:
            size = os.path.getsize(self.path)
        except OSError:
            return
        start = max(0, size - 6_000_000)
        with open(self.path, "rb") as f:
            f.seek(start)
            text = f.read().decode("utf-8", errors="replace")
        idx = text.rfind("[launcher] Play •")
        self.s = None
        if idx >= 0:
            for line in text[idx:].splitlines():
                self.feed(line)
        self.offset = size

    def feed(self, line):
        line = ANSI_RE.sub("", line)
        if line.startswith("[launcher] Play •"):
            self.s = self.new_session()
            return
        s = self.s
        if s is None:
            return
        s["lines"] += 1
        m = re.match(r"^\[launcher\] Play (finished|ended with exit code (.*))$", line)
        if m:
            s["ended"], s["exit"] = True, m.group(2)
            self.ended_events.append(dict(start=s["start"], exit=s["exit"]))
            return
        t = TS_RE.search(line[:60])
        ts = parse_ts(t.group(1)) if t else None
        if ts:
            s["start"] = s["start"] or ts
            s["last"] = max(s["last"] or 0, ts)
        if "options set:" in line:
            s["settings"] = parse_settings_line(line)
        am = ADVISOR_RE.search(line) if "performance advisor" in line else None
        if am:
            s.setdefault("advisor", []).append((ts, am.group(1), am.group(3), am.group(2)))
        fm = re.search(r"last (\d+) s: frames=(\d+)", line)
        if fm and ts and int(fm.group(1)) > 0:
            s["fps"].append((ts, int(fm.group(2)) / int(fm.group(1))))
        lf = re.search(r"larp_gpu::host: ([\d.]+) fps, [\d.]+ ms/frame", line)
        if lf and ts:
            s["fps"].append((ts, float(lf.group(1))))
            bz = re.search(r"the card about (\d+)% busy", line)
            if bz:
                s.setdefault("busy", []).append((ts, int(bz.group(1))))
        vm = re.search(r"card_mb=(\d+) budget_mb=(\d+)", line) or \
            re.search(r"the card's own in use (\d+)[^,]*, its budget (\d+)", line)
        if vm and ts:
            s["vram"].append((ts, int(vm.group(1)), int(vm.group(2))))
        hm = HITCH_RE.search(line)
        if hm and ts:
            d = {k: float(v) for k, v in re.findall(r"(\w+)=([\d.]+)", hm.group(1))}
            comp = {k: v for k, v in d.items() if k.endswith("_ms") and k != "dt_ms"}
            big = hitch_kind(d)
            compile_ = big == "compile"
            s["hitches"].append((ts, d.get("dt_ms", 0), big, compile_))
        if "DLSS frame generation: paused" in line:
            s["fg_paused"] += 1
        if (" ERROR " in line or "panicked" in line) and ts:
            msg = re.sub(r"^\[\w+\]\s*\S+\s+ERROR\s+", "", line).strip()[:220]
            s["events"].append((ts, "error", msg))
        elif ("eWarnOutOfVRAM" in line or "out of video memory" in line.lower()) and ts:
            s["events"].append((ts, "vram", "Streamline/driver reported low video memory"))
        # keep memory bounded on long sessions
        for k, n in (("fps", 2000), ("vram", 600), ("hitches", 2000), ("events", 200)):
            if len(s[k]) > n:
                del s[k][: len(s[k]) - n]

    def read_new(self, path, offset, partial):
        try:
            size = os.path.getsize(path)
        except OSError:
            return offset, partial, [], False
        if size < offset:
            return 0, "", [], True        # file was started over
        if size == offset:
            return offset, partial, [], False
        with open(path, "rb") as f:
            f.seek(offset)
            chunk = partial + f.read(size - offset).decode("utf-8", errors="replace")
        lines = chunk.split("\n")
        return size, lines.pop(), [l.rstrip("\r") for l in lines], False

    def larp_launch_id(self):
        """Something that differs on every launch. The first lines of play.log are the same each time (build, exe,
        CPU), so use the game's load address (it changes every start) and the first timestamp of play.log.err."""
        head = read_text(self.path, 16000) or ""
        m = re.search(r"^mapped at\s+(0x[0-9a-fA-F]+)", head, re.M)
        first_ts = None
        src = read_text(self.err_path, 4000) if os.path.isfile(self.err_path) else head + (read_text(self.path, 400000) or "")
        t = TS_RE.search(ANSI_RE.sub("", src or ""))
        if t:
            first_ts = t.group(1)
        return (m.group(1) if m else None, first_ts)

    def poll_larp(self):
        if not os.path.isfile(self.path):
            return
        err_exists = os.path.isfile(self.err_path)
        lid = self.larp_launch_id()
        new_launch = False
        if self.larp_sig is None:
            new_launch = True                                   # first look
        elif lid[0] and self.larp_sig[0] and lid[0] != self.larp_sig[0]:
            new_launch = True                                   # different load address = new start
        elif lid[1] and self.larp_sig[1] and lid[1] != self.larp_sig[1]:
            new_launch = True                                   # different first timestamp = new start
        elif self.larp_done and err_exists and not self.err_seen_after_done:
            new_launch = True                                   # play.log.err came back after the last session closed
        if new_launch:
            self.offset, self.partial, self.err_offset, self.err_partial = 0, "", 0, ""
            self.larp_done = False
            self.err_seen_after_done = True
            self.feed("[launcher] Play • larp.exe")
        if lid[0] or lid[1]:
            self.larp_sig = (lid[0] or (self.larp_sig or (None, None))[0], lid[1] or (self.larp_sig or (None, None))[1])
        elif self.larp_sig is None:
            self.larp_sig = (None, None)
        if not self.larp_done and not err_exists and self.err_offset:
            # game closed: the launcher just copied play.log.err onto the end of play.log; we already read it
            self.larp_done = True
            self.err_seen_after_done = False
            self.offset = os.path.getsize(self.path)
            self.feed("[launcher] Play finished")
        if not self.larp_done:
            self.offset, self.partial, lines, restarted = self.read_new(self.path, self.offset, self.partial)
            if restarted:   # play.log started over: a new launch even if nothing else showed it yet
                self.err_offset, self.err_partial = 0, ""
                self.feed("[launcher] Play • larp.exe")
                self.offset, self.partial, lines, _ = self.read_new(self.path, 0, "")
            for l in lines:
                self.feed(l)
            if err_exists:
                self.err_offset, self.err_partial, lines, restarted = self.read_new(self.err_path, self.err_offset,
                                                                                    self.err_partial)
                for l in lines:
                    self.feed(l)
            # the launcher folds play.log.err into play.log and deletes it when the game closes
            if not err_exists and not self.running:
                self.larp_done = True
                self.err_seen_after_done = False
                self.feed("[launcher] Play finished")
            elif err_exists and not self.running and time.time() - os.path.getmtime(self.err_path) > 90 \
                    and self.s and not self.s["ended"]:
                self.larp_done = True
                self.err_seen_after_done = True     # stale leftover: don't treat it as a new launch
                self.feed("[launcher] Play finished")
        elif not err_exists:
            self.err_seen_after_done = False

    def poll(self):
        if self.kind in ("larp", "lmb"):
            return self.poll_larp()
        try:
            size = os.path.getsize(self.path)
        except OSError:
            return
        if self.s is None and self.offset == 0:
            self.bootstrap()
            return
        if size < self.offset:  # log rotated / cleared
            self.offset, self.partial = 0, ""
        if size == self.offset:
            return
        with open(self.path, "rb") as f:
            f.seek(self.offset)
            chunk = f.read(size - self.offset).decode("utf-8", errors="replace")
        self.offset = size
        chunk = self.partial + chunk
        lines = chunk.split("\n")
        self.partial = lines.pop()
        for line in lines:
            self.feed(line.rstrip("\r"))

    def loop(self):
        while True:
            try:
                with self.lock:
                    self.poll()
                    if not self.booted:   # sessions already over when the tuner opened aren't "just ended"
                        self.ended_events.clear()
                        self.booted = True
                    if time.time() - self.last_proc_check > 4:
                        pr = running_processes()
                        self.running = pr.get(self.exe, False)
                        self.last_proc_check = time.time()
                        vo = bool(self.running or pr.get("vodka-launcher.exe"))
                        if self.vodka_open is not None and vo != self.vodka_open:
                            threading.Thread(target=drv_on_vodka, args=(vo, self.vodka_open), daemon=True).start()
                        self.vodka_open = vo
            except Exception:
                pass
            time.sleep(1.5)

    def snapshot(self):
        with self.lock:
            s = self.s
            out = dict(running=self.running, have=bool(s), ended_events=self.ended_events[:])
            self.ended_events.clear()
            if not s:
                return out
            now = s["last"] or 0
            start = s["start"] or now
            warm = start + 180
            vals = (s["settings"] or {}).get("values") or {}
            cap = cap_fps(vals)
            fps_all = [f for t, f in s["fps"] if t >= warm]
            srt = sorted(fps_all)
            last30 = [f for t, f in s["fps"] if t >= now - 30]
            v = s["vram"][-1] if s["vram"] else None
            vpeak = max((c for _, c, _ in s["vram"]), default=None)
            busy = sorted(b for t, b in s.get("busy", []) if t >= warm)
            gpu_h = [h for h in s["hitches"] if not h[3] and h[0] >= warm]
            gpu_h2 = [h for h in gpu_h if h[0] >= now - 120]
            comp_h = [h for h in s["hitches"] if h[3]]
            played = max(0, now - warm)
            alerts = []
            l30 = sum(last30) / len(last30) if last30 else None
            if now >= warm and l30 and held_by_cap(l30, cap, vals):
                alerts.append(dict(sev="info", text=f"Held by the {cap} fps cap: with {fg_mult(vals)}x frame generation, "
                                   f"VODKA counts generated frames against it, so real fps stops at {cap // fg_mult(vals)}. "
                                   "Set the frame rate cap to 120 for more (needs a 120 Hz+ display)."))
            elif now >= warm and last30 and sum(last30) / len(last30) < STABLE_FPS - 1:
                alerts.append(dict(sev="caution", text=f"Under {STABLE_FPS} real fps for the last 30 s "
                                   f"({sum(last30) / len(last30):.0f}). If it stays there: lower upscaler mode or "
                                   "Ray Reconstruction (or let Auto do it after the session)."))
            if v and v[2] and v[1] / v[2] >= 0.9:
                alerts.append(dict(sev="risk", text=f"Video memory at {round(100 * v[1] / v[2])}% of budget. Texture "
                                   "detail, upscaler mode and Ray Reconstruction use the most."))
            if len(gpu_h2) >= 4:
                alerts.append(dict(sev="risk", text=f"{len(gpu_h2)} GPU/memory hitches in the last 2 minutes."))
            if s["events"] and s["events"][-1][0] >= now - 60 and s["events"][-1][1] == "error":
                alerts.append(dict(sev="bad", text="Error just logged: " + s["events"][-1][2]))
            for a_ts, a_kind, a_sum, _fit in (s.get("advisor") or [])[-2:]:
                if a_ts and a_ts >= now - 120:
                    alerts.append(dict(sev="bad" if a_kind == "Vram" else "risk", text=f"VODKA's advisor: {a_sum}"))
            if not alerts and now >= warm and fps_all:
                alerts.append(dict(sev="ok", text="Running clean so far."))
            # what Auto would say if the session ended now
            fake = dict(start=start, end=now, duration_s=now - start, finished=True, exit=None, advisor=s.get("advisor") or [],
                        settings=s["settings"], fps_median=srt[len(srt) // 2] if srt else None,
                        fps_low=srt[max(0, len(srt) // 10 - 1)] if len(srt) >= 10 else (srt[0] if srt else None),
                        vram_peak_mb=vpeak, vram_budget_mb=v[2] if v else None, mem_pressure=0,
                        hitches_per_min_warm=round(len(gpu_h) / (played / 60), 2) if played > 60 else None,
                        big_hitches_warm=sum(1 for h in gpu_h if h[1] >= 250),
                        compile_hitches_warm=sum(1 for h in comp_h if h[0] >= warm),
                        hitch_logging=self.kind != "larp", gpu_busy_median=busy[len(busy) // 2] if busy else None)
            if s["ended"]:
                fake["exit"] = s["exit"]
            verdict = evaluate_run(fake, [], True)
            fps_series = [(round(t - start), f) for t, f in s["fps"] if t >= now - 600]
            out.update(start=start, last=now, elapsed=now - start, ended=s["ended"], exit=s["exit"], cap=cap,
                       settings=vals, env=(s["settings"] or {}).get("env") or {},
                       fps_now=last30[-1] if last30 else None,
                       fps_30=round(sum(last30) / len(last30), 1) if last30 else None,
                       fps_median=fake["fps_median"], fps_low=fake["fps_low"], fps_series=fps_series,
                       vram_mb=v[1] if v else None, vram_budget=v[2] if v else None, vram_peak=vpeak,
                       gpu_hitches=len(gpu_h), gpu_hitches_2min=len(gpu_h2), compile_hitches=len(comp_h),
                       worst_hitch=max((h[1] for h in s["hitches"]), default=0), fg_paused=s["fg_paused"],
                       events=[dict(t=round(t - start), kind=k, text=x) for t, k, x in s["events"][-15:]],
                       recent_hitches=[dict(t=round(h[0] - start), ms=h[1], cause=h[2], compile=h[3])
                                       for h in s["hitches"][-12:]],
                       alerts=alerts, verdict=verdict["kind"], verdict_reasons=verdict["reasons"],
                       warm=now < warm, judged_after=300, kind=self.kind,
                       gpu_busy=busy[len(busy) // 2] if busy else None,
                       gpu_busy_now=s["busy"][-1][1] if s.get("busy") else None,
                       hitch_logging=self.kind != "larp")
            return out

# ---------------------------------------------------------------- NVIDIA driver profile (per-game 3D settings)
# Uses NVIDIA's own driver-settings API (NVAPI DRS), the same thing the NVIDIA app / Control Panel and
# Profile Inspector use. Changes go into a driver profile made just for the runner's exe, so nothing global changes.
import ctypes

# setting id + the values the driver understands (NvApiDriverSettings.h)
ANISO_MODE_LEVEL_ID, ANISO_MODE_SELECTOR_ID = 0x101E61A9, 0x10D2BB16
QUALITY_ENHANCEMENTS_ID = 0x00CE2691
PS_TEXFILTER_NO_NEG_LODBIAS_ID = 0x0019BB68
PREFERRED_PSTATE_ID = 0x1057EB71
FRL_FPS_ID = 0x10835002
VRR_APP_OVERRIDE_ID = 0x10A879CF
NGX_DLSS_SR_OVERRIDE_ID, NGX_DLSS_SR_PRESET_ID = 0x10E41E01, 0x10E41DF3
NGX_DLSS_RR_OVERRIDE_ID, NGX_DLSS_RR_PRESET_ID = 0x10E41E02, 0x10E41DF7
PRESET = {chr(ord("A") + i): i + 1 for i in range(15)}     # A..O = 1..15
PRESET_LATEST = 0x00FFFFFF

DX12_NOTE = ("Driver texture overrides don't always reach DirectX 12 games, and these runners draw through DX12. "
             "Compare a screenshot of a road or floor at a sharp angle before and after.")
NV_SETTINGS = [
    dict(key="aniso", label="Anisotropic filtering", group="Textures",
         desc="Sharper textures on surfaces seen at an angle: roads, floors, walls in the distance. Costs very little on modern cards.",
         options=[("app", "Let the game decide"), ("off", "Off"), ("2x", "2x"), ("4x", "4x"), ("8x", "8x"), ("16x", "16x")],
         default="app", best="16x", dx12=True),
    dict(key="texq", label="Texture filtering quality", group="Textures",
         desc="How carefully the driver filters textures. High quality turns off the driver's filtering shortcuts.",
         options=[("hq", "High quality"), ("q", "Quality (driver default)"), ("perf", "Performance"), ("hperf", "High performance")],
         default="q", best="hq", dx12=True),
    dict(key="neglod", label="Negative LOD bias", group="Textures",
         desc="Whether games may ask for extra-sharp texture detail. Clamp reduces shimmer, but it also undoes the extra "
              "sharpness DLSS asks for, so leave it on Allow when using DLSS.",
         options=[("allow", "Allow (driver default)"), ("clamp", "Clamp")], default="allow", best="allow", dx12=True),
    dict(key="power", label="Power management mode", group="Performance",
         desc="Prefer maximum performance keeps the card's clocks up while the game runs, which can smooth out dips "
              "and hitches, at the cost of more power and heat.",
         options=[("optimal", "Normal (driver default)"), ("adaptive", "Adaptive"), ("max", "Prefer maximum performance")],
         default="optimal", best="max"),
    dict(key="fpscap", label="Max frame rate (driver cap)", group="Performance",
         desc="A cap from the driver on the frames you see. Leave it off if you use the runner's own frame cap. "
              "With frame generation, set it at or just under your display's refresh rate.",
         options=[("off", "Off (driver default)")] + [(str(n), f"{n} fps") for n in (30, 40, 60, 90, 120, 144, 165, 240)],
         default="off", best="off"),
    dict(key="vrr", label="G-SYNC / variable refresh for this game", group="Display",
         desc="Whether G-SYNC / FreeSync may run for this game. Only turn it off if the game flickers or stutters with it.",
         options=[("allow", "Allow (driver default)"), ("off", "Force off")], default="allow", best="allow"),
    dict(key="dlss_sr", label="DLSS upscaler model override", group="DLSS",
         desc="Makes the driver use a newer DLSS model instead of the one the runner ships. The runner may already "
              "pick a model itself (VODKA: the DLSS preset in its launcher), and the two can fight. Leave it off "
              "unless you're testing a model.",
         options=[("off", "Off: runner decides (driver default)"), ("latest", "Latest model"),
                  ("K", "Preset K"), ("L", "Preset L"), ("M", "Preset M")], default="off", best="off", caution=True),
    dict(key="dlss_rr", label="DLSS Ray Reconstruction model override", group="DLSS",
         desc="The same for Ray Reconstruction (the denoiser). Leave it off unless you're testing a model.",
         options=[("off", "Off: runner decides (driver default)"), ("latest", "Latest model"),
                  ("D", "Preset D"), ("E", "Preset E")], default="off", best="off", caution=True),
]
NV_BY_KEY = {s["key"]: s for s in NV_SETTINGS}

def nv_values(key, opt):
    """What to write to the driver for one option: list of (setting id, dword)."""
    if key == "aniso":
        if opt == "app":
            return [(ANISO_MODE_SELECTOR_ID, 0), (ANISO_MODE_LEVEL_ID, 1)]
        return [(ANISO_MODE_SELECTOR_ID, 1), (ANISO_MODE_LEVEL_ID, 1 if opt == "off" else int(opt[:-1]))]
    if key == "texq":
        return [(QUALITY_ENHANCEMENTS_ID, {"hq": 0xFFFFFFF6, "q": 0, "perf": 10, "hperf": 20}[opt])]
    if key == "neglod":
        return [(PS_TEXFILTER_NO_NEG_LODBIAS_ID, 1 if opt == "clamp" else 0)]
    if key == "power":
        return [(PREFERRED_PSTATE_ID, {"optimal": 5, "adaptive": 0, "max": 1}[opt])]
    if key == "fpscap":
        return [(FRL_FPS_ID, 0 if opt == "off" else int(opt))]
    if key == "vrr":
        return [(VRR_APP_OVERRIDE_ID, 1 if opt == "off" else 0)]
    if key in ("dlss_sr", "dlss_rr"):
        ov, pr = ((NGX_DLSS_SR_OVERRIDE_ID, NGX_DLSS_SR_PRESET_ID) if key == "dlss_sr"
                  else (NGX_DLSS_RR_OVERRIDE_ID, NGX_DLSS_RR_PRESET_ID))
        if opt == "off":
            return [(ov, 0), (pr, 0)]
        return [(ov, 1), (pr, PRESET_LATEST if opt == "latest" else PRESET[opt])]
    raise ValueError(key)

# ---- NVAPI plumbing (structure layouts from nvapi.h; a size mismatch makes the driver refuse, not misbehave)
U16 = ctypes.c_uint16
class _BIN(ctypes.Structure):
    _fields_ = [("valueLength", ctypes.c_uint32), ("valueData", ctypes.c_uint8 * 4096)]
class _VAL(ctypes.Union):
    _fields_ = [("u32", ctypes.c_uint32), ("binary", _BIN), ("wsz", U16 * 2048)]
class NVDRS_SETTING(ctypes.Structure):
    _fields_ = [("version", ctypes.c_uint32), ("settingName", U16 * 2048), ("settingId", ctypes.c_uint32),
                ("settingType", ctypes.c_uint32), ("settingLocation", ctypes.c_uint32),
                ("isCurrentPredefined", ctypes.c_uint32), ("isPredefinedValid", ctypes.c_uint32),
                ("predefined", _VAL), ("current", _VAL)]
class NVDRS_PROFILE(ctypes.Structure):
    _fields_ = [("version", ctypes.c_uint32), ("profileName", U16 * 2048), ("gpuSupport", ctypes.c_uint32),
                ("isPredefined", ctypes.c_uint32), ("numOfApps", ctypes.c_uint32), ("numOfSettings", ctypes.c_uint32)]
class NVDRS_APPLICATION_V4(ctypes.Structure):
    _fields_ = [("version", ctypes.c_uint32), ("isPredefined", ctypes.c_uint32), ("appName", U16 * 2048),
                ("userFriendlyName", U16 * 2048), ("launcher", U16 * 2048), ("fileInFolder", U16 * 2048),
                ("flags", ctypes.c_uint32), ("commandLine", U16 * 2048)]
class NVDRS_APPLICATION_V3(ctypes.Structure):
    _fields_ = [("version", ctypes.c_uint32), ("isPredefined", ctypes.c_uint32), ("appName", U16 * 2048),
                ("userFriendlyName", U16 * 2048), ("launcher", U16 * 2048), ("fileInFolder", U16 * 2048),
                ("flags", ctypes.c_uint32)]

def _ver(struct, v):
    return ctypes.sizeof(struct) | (v << 16)

def _put(arr, text):
    for i, ch in enumerate(text[:2047]):
        arr[i] = ord(ch)
    arr[min(len(text), 2047)] = 0

NV_STATUS = {0: "OK", -9: "this driver uses a different data layout"}   # the driver's own text is shown too

class NvAPI:
    IDS = dict(Initialize=0x0150E828, GetErrorMessage=0x6C2D048C, CreateSession=0x0694D52E,
               DestroySession=0xDAD9CFF8, LoadSettings=0x375DBD6B, SaveSettings=0xFCBC7E14, SetSetting=0x577DD202,
               FindProfileByName=0x7E4A9A0B, CreateProfile=0xCC176068, CreateApplication=0x4347A9DE,
               FindApplicationByName=0xEEE566B2, GetSetting=0x73BF8338, DeleteProfileSetting=0xE4A26362,
               GetProfileInfo=0x61CD6FD6)

    def __init__(self):
        self.dll = ctypes.WinDLL("nvapi64.dll" if ctypes.sizeof(ctypes.c_void_p) == 8 else "nvapi.dll")
        qi = self.dll.nvapi_QueryInterface
        qi.restype, qi.argtypes = ctypes.c_void_p, [ctypes.c_uint32]
        self.ptr = {k: qi(v) for k, v in self.IDS.items()}
        missing = [k for k, v in self.ptr.items() if not v]
        if missing:
            raise OSError("NVIDIA driver is missing functions: " + ", ".join(missing))
        VP = ctypes.c_void_p
        F = lambda name, *args: ctypes.CFUNCTYPE(ctypes.c_int, *args)(self.ptr[name])
        self.Initialize = F("Initialize")
        self.GetErrorMessage = F("GetErrorMessage", ctypes.c_int, ctypes.c_char_p)
        self.CreateSession = F("CreateSession", ctypes.POINTER(VP))
        self.DestroySession = F("DestroySession", VP)
        self.LoadSettings = F("LoadSettings", VP)
        self.SaveSettings = F("SaveSettings", VP)
        self.SetSetting = F("SetSetting", VP, VP, ctypes.POINTER(NVDRS_SETTING))
        self.FindProfileByName = F("FindProfileByName", VP, ctypes.POINTER(U16 * 2048), ctypes.POINTER(VP))
        self.CreateProfile = F("CreateProfile", VP, ctypes.POINTER(NVDRS_PROFILE), ctypes.POINTER(VP))
        self.CreateApplication = F("CreateApplication", VP, VP, VP)
        self.FindApplicationByName = F("FindApplicationByName", VP, ctypes.POINTER(U16 * 2048), ctypes.POINTER(VP), VP)
        self.GetSetting = F("GetSetting", VP, VP, ctypes.c_uint32, ctypes.POINTER(NVDRS_SETTING))
        self.DeleteProfileSetting = F("DeleteProfileSetting", VP, VP, ctypes.c_uint32)
        self.GetProfileInfo = F("GetProfileInfo", VP, VP, ctypes.POINTER(NVDRS_PROFILE))

    def msg(self, st):
        buf = ctypes.create_string_buffer(64)
        try:
            self.GetErrorMessage(st, buf)
            text = buf.value.decode("ascii", "replace")
        except Exception:
            text = ""
        return f"{NV_STATUS.get(st, 'error')} ({st}{': ' + text if text else ''})"

def nv_available():
    if not IS_WIN:
        return dict(ok=False, why="Windows only")
    try:
        NvAPI()
        return dict(ok=True)
    except OSError as e:
        return dict(ok=False, why=str(e) if "missing" in str(e) else "NVIDIA driver not found on this PC")

NV_SETTING_NOT_FOUND = -160

def _nv_str(arr):
    out = []
    for c in arr:
        if not c:
            break
        out.append(chr(c))
    return "".join(out)

def nv_apply(exe, profile_name, writes):
    """Write [(setting id, dword or None)] for `exe`. None removes the value from the profile.
    Uses the profile that already lists the exe (VODKA or Profile Inspector may have made one); otherwise makes ours.
    Returns the profile used and each setting's value before this write (None = not set in that profile)."""
    nv = NvAPI()
    log = []
    st = nv.Initialize()
    if st != 0:
        return dict(ok=False, error="Couldn't start the NVIDIA driver interface: " + nv.msg(st))
    h = ctypes.c_void_p()
    st = nv.CreateSession(ctypes.byref(h))
    if st != 0:
        return dict(ok=False, error="Couldn't open NVIDIA settings: " + nv.msg(st))
    try:
        st = nv.LoadSettings(h)
        if st != 0:
            return dict(ok=False, error="Couldn't load NVIDIA settings: " + nv.msg(st))
        prof = ctypes.c_void_p()
        used, existing = profile_name, False
        exe_name = (U16 * 2048)()
        _put(exe_name, exe)
        for S, v in ((NVDRS_APPLICATION_V4, 4), (NVDRS_APPLICATION_V3, 3)):
            a = S()
            a.version = _ver(S, v)
            st = nv.FindApplicationByName(h, ctypes.byref(exe_name), ctypes.byref(prof), ctypes.byref(a))
            if st != -9:          # -9 = this driver wants the other layout
                break
        if st == 0 and prof.value:
            p = NVDRS_PROFILE()
            p.version = _ver(NVDRS_PROFILE, 1)
            if nv.GetProfileInfo(h, prof, ctypes.byref(p)) == 0:
                used = _nv_str(p.profileName) or used
            existing = used != profile_name
            if existing:
                log.append(f"{exe} was already in the NVIDIA profile '{used}', so the settings went there")
        else:
            name = (U16 * 2048)()
            _put(name, profile_name)
            prof = ctypes.c_void_p()
            st = nv.FindProfileByName(h, ctypes.byref(name), ctypes.byref(prof))
            if st != 0:
                p = NVDRS_PROFILE()
                p.version = _ver(NVDRS_PROFILE, 1)
                _put(p.profileName, profile_name)
                p.gpuSupport = 1          # GeForce
                st = nv.CreateProfile(h, ctypes.byref(p), ctypes.byref(prof))
                if st != 0:
                    return dict(ok=False, error="Couldn't create the NVIDIA profile: " + nv.msg(st))
                log.append(f"made NVIDIA profile '{profile_name}'")
            app_st = None
            for S, v in ((NVDRS_APPLICATION_V4, 4), (NVDRS_APPLICATION_V3, 3)):
                a = S()
                a.version = _ver(S, v)
                _put(a.appName, exe)
                _put(a.userFriendlyName, profile_name)
                app_st = nv.CreateApplication(h, prof, ctypes.byref(a))
                if app_st != -9:
                    break
            if app_st != 0:
                return dict(ok=False, error=f"Couldn't attach {exe} to the profile: " + nv.msg(app_st))
            log.append(f"attached {exe}")
        before = {}
        for sid, _val in writes:
            s = NVDRS_SETTING()
            s.version = _ver(NVDRS_SETTING, 1)
            st = nv.GetSetting(h, prof, sid, ctypes.byref(s))
            # location 0 = set in this profile itself (not inherited from the global/base profile)
            before[f"{sid:08X}"] = int(s.current.u32) if st == 0 and s.settingLocation == 0 else None
        for sid, val in writes:
            if val is None:
                st = nv.DeleteProfileSetting(h, prof, sid)
                if st in (0, NV_SETTING_NOT_FOUND):
                    continue
            else:
                s = NVDRS_SETTING()
                s.version = _ver(NVDRS_SETTING, 1)
                s.settingId = sid
                s.settingType = 0          # DWORD
                s.current.u32 = val & 0xFFFFFFFF
                st = nv.SetSetting(h, prof, ctypes.byref(s))
            if st != 0:
                return dict(ok=False, error=f"The driver refused setting 0x{sid:08X}: " + nv.msg(st), log=log)
        st = nv.SaveSettings(h)
        if st != 0:
            return dict(ok=False, error="Couldn't save NVIDIA settings: " + nv.msg(st) +
                        " (if it says access denied, run the tuner as administrator once)", log=log)
        log.append(f"saved {len(writes)} driver values")
        return dict(ok=True, log=log, profile=used, existing=existing, before=before)
    finally:
        nv.DestroySession(h)

def nv_state(runner):
    exe = (runner or {}).get("exe") or "vodka.exe"
    applied = load_json(rfile("nvidia.json"), {})
    return dict(available=nv_available(), exe=exe, profile=applied.get("profile") or f"Sammich Tuner - {exe}",
                profile_existing=bool(applied.get("existing")),
                settings=[dict(s, options=[list(o) for o in s["options"]]) for s in NV_SETTINGS],
                applied=applied.get("values", {}), applied_time=applied.get("time"))

def nv_save(runner, values):
    exe = (runner or {}).get("exe") or "vodka.exe"
    data = load_json(rfile("nvidia.json"), {})
    orig = data.get("original") or {}       # value each setting had before the tuner first touched it
    writes, clean = [], {}
    for k, opt in values.items():
        s = NV_BY_KEY.get(k)
        if not s or opt not in [o[0] for o in s["options"]]:
            return dict(ok=False, error=f"Refused odd value {k} = {opt!r}")
        for sid, val in nv_values(k, opt):
            key = f"{sid:08X}"
            if opt == s["default"] and key in orig:   # back to default = put back what was there before
                val = orig[key]
            writes.append((sid, val))
        clean[k] = opt
    if not writes:
        return dict(ok=True, log=["nothing to change"])
    try:
        res = nv_apply(exe, f"Sammich Tuner - {exe}", writes)
    except OSError as e:
        return dict(ok=False, error=str(e))
    except Exception as e:
        return dict(ok=False, error=f"{type(e).__name__}: {e}")
    if res.get("ok"):
        for key, v in (res.get("before") or {}).items():
            orig.setdefault(key, v)
        for k, opt in clean.items():          # restored: forget the original
            if opt == NV_BY_KEY[k]["default"]:
                for sid, _v in nv_values(k, opt):
                    orig.pop(f"{sid:08X}", None)
        data["original"] = orig
        data.setdefault("values", {}).update(clean)
        data["time"] = time.time()
        data["profile"], data["existing"] = res.get("profile"), res.get("existing")
        save_json(rfile("nvidia.json"), data)
    return res

# ---------------------------------------------------------------- VODKA update self-check
# When VODKA's version changes, read that version's settings table from VODKA's public source on GitHub and compare
# it with what the tuner knows: new settings are shown (Auto leaves them alone), new values are offered, removed ones
# are hidden. After the first real session on the new version, check that the logs the tuner reads were still there.
ADVISOR_RE = re.compile(r"performance advisor: alert shown kind=(\w+)(?: config_fit=(\S+))? summary=(.+?)\s*$")
COMPAT_FILE = "vodka_compat.json"
_compat_busy = {}
NEW_KEYS = set()               # settings the tuner learned at runtime: never changed by Auto
LAUNCHER_OWNED = {"resolution"}  # set through the launcher, not settings.ini

def parse_vodka_settings(src):
    """VODKA's settings table (crates/larp-game/src/settings.rs) -> {key: dict(label, about, values, section, effect, env)}."""
    consts = {}
    def choices(txt):
        txt = txt.strip().rstrip(",").strip()
        if txt.startswith("degrees![") or txt.startswith("numbers!["):
            return re.findall(r"-?\d+(?:\.\d+)?", txt)
        if txt.startswith("percentages!("):        # VODKA 0.8.0+ overlay settings: percentages!(75, 80, ...)
            return [n + "%" for n in re.findall(r"\d+", txt)]
        if txt.startswith("&["):
            v = re.findall(r'c\("([^"]+)"', txt) or re.findall(r'text: "([^"]+)"', txt)
            return v or None
        return consts.get(txt)
    for name, body in re.findall(r"const ([A-Z_0-9]+): &\[Choice\] = (&\[.*?\]|numbers!\[.*?\]|degrees!\[.*?\]);", src, re.S):
        consts[name] = choices(body)
    s = lambda t: t.replace('\\"', '"').replace("\\\\", "\\") if t is not None else None
    out = {}
    for b in re.findall(r"\n\s*Setting \{(.*?)\n\s*\},", src, re.S):
        g = lambda n: (lambda m: s(m.group(1)) if m else None)(re.search(r'\b%s: "((?:[^"\\]|\\.)*)"' % n, b))
        k = g("key")
        ch = re.search(r"choices: (degrees!\[.*?\]|numbers!\[.*?\]|percentages!\(.*?\)|&\[.*?\]|[A-Z_0-9]+),\s*\n", b, re.S)
        pg = re.search(r"page: Page::(\w+)", b)
        wh = re.search(r"when: When::(\w+)", b)
        env = re.search(r'env: Some\("([^"]+)"\)', b)
        if k:
            out[k] = dict(label=g("label"), about=g("about"), values=choices(ch.group(1)) if ch else None,
                          section=(pg.group(1).lower() if pg else "picture"), when=wh.group(1) if wh else None,
                          env=env.group(1) if env else None)
    for m in re.finditer(r'untested\(\s*"([a-z0-9_]+)",\s*"((?:[^"\\]|\\.)*)",\s*"((?:[^"\\]|\\.)*)",\s*0x[0-9a-fA-F]+,\s*'
                         r'Kind::\w+,\s*(&\[.*?\]|[A-Z_0-9]+),\s*When::(\w+)', src, re.S):
        out[m.group(1)] = dict(label=s(m.group(2)), about=s(m.group(3)), values=choices(m.group(4)), section="untested",
                               when=m.group(5), env=None)
    return out

# ---------------------------------------------------------------- quality levels: Low / Medium / High / Ultra
# Each level is a ceiling. The tuner sets every setting Auto may manage to that level, held down by what your
# hardware can run, what caused trouble before (Auto's ceilings), your RAM, VODKA's video memory estimate, and
# then, if you set a frame rate target, lowered step by step until your last session's frame rate, scaled by a
# simple cost model, reaches it. Nothing is written: the result loads as unsaved changes to review.
QUALITY_TIERS = ["low", "medium", "high", "ultra"]
TIER_FIXED = {
    "upscaler_mode": dict(low="performance", medium="balanced", high="quality", ultra="native"),
    "texture_detail": dict(low="1 level down", medium="full", high="full", ultra="full"),
    "ray_reconstruction": dict(low="off", medium="off", high="on", ultra="on"),
    "draw_scale": dict(low="70%", medium="90%", high="100%", ultra="125%"),
    "crowd_density": dict(low="65%", medium="85%", high="100%", ultra="100%"),
    "traffic_density": dict(low="65%", medium="85%", high="100%", ultra="100%"),
}
PIX = {"native": 1.0, "ultra quality": 0.59, "quality": 0.444, "balanced": 0.34, "performance": 0.25,
       "ultra performance": 0.111}

def _tier_pick(k, tier, cur_default):
    """The value for setting k at this quality level, before any hardware limit."""
    if k in TIER_FIXED:
        return TIER_FIXED[k][tier]
    lad = ladder(k)
    if not lad:
        return None
    ti = QUALITY_TIERS.index(tier)
    if set(lad) <= set(QUALITY):
        fits = [q for q in QUALITY[:ti + 1] if q in lad]
        return fits[-1] if fits else lad[0]
    if lad == UNTESTED_LADDER:
        return ["default", "default", "high", "ultra"][ti]
    if len(lad) == 2:                      # a feature switch, ordered off -> on by quality
        return lad[1] if ti >= 2 else lad[0]
    # numeric scales: anchored on the game's own value (medium), one step either side, top for ultra
    base = level(k, cur_default)
    if base is None:
        base = len(lad) // 2
    idx = [max(0, base - 1), base, min(len(lad) - 1, base + 1), len(lad) - 1][ti]
    return lad[idx]

# Frame time model. GPU ms = base + pixels + ray reconstruction + DLSS 5 + quality settings + generated frames. The shares below are only
# a starting point (measured on one PC at 1440p); every session on this PC pulls them toward what it really measured.
FPS_PRIOR = [0.22, 0.28, 0.05, 0.19, 0.23, 0.03]

def _gpu_features(vals):
    g = lambda k: vals.get(k, "default")
    um = g("upscaler_mode")
    um = DEFAULT_IS["upscaler_mode"] if um == "default" else um
    sc = _num(g("neural_rendering_scale")) if g("neural_rendering_scale") != "default" else 100
    sc = (sc or 100) / 100
    passes = {"2x": 2, "3x": 3}.get(g("neural_rendering_passes"), 1)
    nr = passes * (0.1 + 0.9 * sc * sc) if g("neural_rendering") == "on" else 0
    keys = (set(UNTESTED_AUTO) | {k for k, c in DYN["classes"].items() if c == "gpu"} | {"full_reflections"}) \
        - {"upscaler_mode", "ray_reconstruction"}
    tot = got = 0
    for k in keys:
        lad, l = ladder(k), level(k, g(k))
        if lad and l is not None and len(lad) > 1:
            w = 5 if k in FPS_GPU_HEAVY else 1
            tot += w
            got += w * l / (len(lad) - 1)
    return [1.0, PIX.get(um, 0.444), 1.0 if g("ray_reconstruction") == "on" else 0.0, nr, got / tot if tot else 0.5,
            float(fg_mult(vals) - 1)]

def _cpu_load(vals):
    """Relative CPU cost. Kept small: sessions show distance and density settings move CPU time far less than
    their names suggest."""
    d = lambda k: (_num(vals[k]) / 100) if str(vals.get(k, "")).endswith("%") and _num(vals[k]) else 1.0
    return 0.9 + 0.06 * d("draw_scale") + 0.02 * d("crowd_density") + 0.02 * d("traffic_density")

def _solve(A, y):
    n = len(y)
    M = [row[:] + [y[i]] for i, row in enumerate(A)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(M[r][i]))
        M[i], M[p] = M[p], M[i]
        for r in range(n):
            if r != i:
                f = M[r][i] / M[i][i]
                M[r] = [a_ - f * b_ for a_, b_ in zip(M[r], M[i])]
    return [M[i][n] / M[i][i] for i in range(n)]

def fps_samples(runs, ignored=()):
    """Sessions usable as measurements, newest last: steady gameplay that wasn't sitting at the frame rate cap."""
    out = []
    for r in runs or []:
        vals = (r.get("settings") or {}).get("values") or {}
        fps, secs = r.get("steady_fps"), r.get("steady_s") or 0
        if not fps and r.get("fps_median"):          # runners that don't log draw counts
            fps, secs = r["fps_median"], max(0, (r.get("duration_s") or 0) - 180)
        if r.get("kind") != "Play" or not vals or not fps or secs < 25:
            continue
        capped = held_by_cap(fps, cap_fps(vals), vals) or fps >= 0.95 * cap_fps(vals)
        busy = r.get("gpu_busy_median")
        bound = reflex_bound(r, vals) or ("cpu" if busy is not None and busy < 75 else "gpu")
        out.append(dict(start=r.get("start"), vals=vals, fps=fps, secs=secs, capped=bool(capped), bound=bound,
                        sleep=r.get("reflex_sleep_ms"), ignored=round(r.get("start") or 0) in ignored))
    return out

class FpsModel:
    """Frame rate for a set of settings, learned from this PC's sessions."""
    def __init__(self, samples):
        self.all = [x for x in samples if not x["ignored"] and not x["capped"]]
        use = [x for x in self.all if x["bound"] == "gpu"][-12:]
        self.ok, self.n = bool(use), len(use)
        cpu = [((1000 / x["fps"]) - (x["sleep"] or 0)) / _cpu_load(x["vals"]) for x in self.all
               if x["sleep"] is not None or x["bound"] == "cpu"]
        self.cpu_ms = statistics.median(cpu[-8:]) if cpu else None
        if not use:
            return
        rows = [(_gpu_features(x["vals"]), 1000 / x["fps"],
                 min(1.0, x["secs"] / 300) ** 0.5 * 0.9 ** (len(use) - 1 - i)) for i, x in enumerate(use)]
        dot = lambda c, f: sum(p * q for p, q in zip(c, f))
        s0 = sum(w * y / dot(FPS_PRIOR, f) for f, y, w in rows) / sum(w for _f, _y, w in rows)
        prior = [s0 * p for p in FPS_PRIOR]
        n = len(prior)
        A = [[0.0] * n for _ in range(n)]
        rhs = [0.0] * n
        for i in range(n):
            lam = 1 / (0.5 * prior[i]) ** 2
            A[i][i] += lam
            rhs[i] += lam * prior[i]
        for f, y, w in rows:
            g = w / (0.08 * y) ** 2
            for i in range(n):
                rhs[i] += g * f[i] * y
                for j in range(n):
                    A[i][j] += g * f[i] * f[j]
        self.A = A
        c = _solve(A, rhs)
        self.c = [min(max(v, 0.3 * p), 2.5 * p) for v, p in zip(c, prior)]
        # half of the newest session's leftover error carries over: same area of the map, same play style
        f, y, _w = rows[-1]
        self.adj = (y / dot(self.c, f)) ** 0.5

    def ms(self, vals):
        g = self.adj * sum(p * q for p, q in zip(self.c, _gpu_features(vals)))
        c = self.cpu_ms * _cpu_load(vals) if self.cpu_ms else 0
        return g, c

    def fps(self, vals):
        return 1000 / max(self.ms(vals))

    def doubt(self, vals):
        """How unsure this estimate is (share of frame time): small near settings you've played, bigger for
        changes no session has tried yet."""
        f = _gpu_features(vals)
        return max(0.0, sum(a * b for a, b in zip(f, _solve(self.A, f)))) ** 0.5 / max(self.ms(vals))

def fps_spread(samples):
    """Typical miss on this PC: predict each session from the others and compare."""
    use = [x for x in samples if not x["ignored"] and not x["capped"] and x["bound"] == "gpu"][-8:]
    miss = []
    for x in use:
        m = FpsModel([y for y in samples if y is not x])
        if m.ok:
            miss.append(abs(m.fps(x["vals"]) / x["fps"] - 1))
    if len(miss) < 2:
        return 0.2
    return min(0.35, max(0.1, 1.3 * sum(miss) / len(miss), 0.8 * max(miss)))

def fps_ignored():
    return set(load_json(rfile("fps_ignore.json"), {}).get("sessions") or [])

def real_values(st):
    """The settings as the runner will really run them: Larp More Better switches DLSS 5 off when it can't use it."""
    vals, nr = dict(st.get("values") or {}), st.get("lmb_nr")
    if st.get("runner_kind") == "lmb" and vals.get("neural_rendering") == "on" and not (
            nr and nr.get("supported") and nr.get("installed")):
        vals["neural_rendering"] = "off"
    return vals

def cap_ceiling(vals, choices, target):
    """The most real fps the frame rate cap allows: the highest cap there is when a target may raise it, else the
    current one. None when there's no fixed cap."""
    now = str(vals.get("frame_rate", "default"))
    nums = [int(c) for c in choices or [] if str(c).isdigit()]
    top = max(nums) if target and nums else int(now) if now.isdigit() else None
    return top / (fg_mult(vals) if vodka_08() else 1) if top else None

def quality_plan(tier, target=None, st=None):
    """Settings for one quality level, fitted to the hardware, past trouble and (optionally) a real-fps target."""
    if tier not in QUALITY_TIERS:
        return dict(ok=False, error="unknown level")
    st = st or TUNER.state()
    mem = AUTO.load()
    hw = hardware_scan(st["vodka_dir"])
    schema = {x["key"]: x for x in st["schema"]}
    cur = real_values(st)
    tdef = dict(mem.get("title_defaults") or {})
    for run in st["runs"]:
        tdef.update(run.get("title_defaults") or {})
    build_ladders(st["schema"], tdef)
    keys = mem.get("keys") or {}
    locked = set(mem.get("locked", [])) | bugs_testing_keys()
    extra = bool(mem.get("include_extra"))
    untested_ok = bool(mem.get("include_untested"))
    g = hw.get("gpu") or {}
    nvidia = g.get("vendor") == "nvidia"
    vram = (g.get("vram_mb") or 8192) / 1024
    cores = hw.get("cores") or 6
    ram_cap, _ram = ram_caps(hw)
    hwmax, _why = max_preset(hw, st["launcher"], True, keys)
    managed = []
    for k in list(UP_ORDER) + sorted(DYN["ladders"]):
        if k in managed or k == "frame_rate" or k not in schema or not ladder(k):
            continue
        if k in locked or k in NEW_KEYS or k in AUTO_EXCLUDE or schema[k].get("auto") is False:
            continue
        if k in EXTRA_KEYS and not extra:
            continue
        if schema[k].get("section") == "untested" and not untested_ok:
            continue
        if k in NVIDIA_ONLY and not nvidia:
            continue
        managed.append(k)
    vals, why, held = {}, {}, []
    def clamp(k, v, limit, reason):
        if limit is None or v is None:
            return v
        a, b = level(k, v), level(k, limit)
        if a is not None and b is not None and a > b:
            held.append(k)
            why[k] = reason
            return limit
        return v
    for k in managed:
        v = _tier_pick(k, tier, tdef.get(k, "default"))
        if v is None or v not in schema[k]["values"]:
            continue
        why[k] = f"{tier} level"
        if k in hwmax:
            v = clamp(k, v, hwmax[k], "held to what your hardware should run")
        if DYN["classes"].get(k) == "cpu" and _num(v) is not None and not extra:
            lad = ladder(k)
            nums = [_num(x) for x in lad]
            basev = nums[3] if len(lad) == 7 and None not in nums and nums[3] else 1.0
            if _num(v) > 2 * basev:
                fits = [x for x in lad if _num(x) is not None and _num(x) <= 2 * basev]
                v = clamp(k, v, fits[-1] if fits else v, "far distances load the CPU and streaming hard")
        if k == "texture_detail" and vram < 8:
            v = clamp(k, v, "1 level down" if vram >= 6 else "2 levels down", f"{vram:.0f} GB of video memory")
        if k == "draw_scale" and cores < 8:
            v = clamp(k, v, "100%", f"{cores}-core CPU")
        v = clamp(k, v, ram_cap.get(k), "your system RAM")
        v = clamp(k, v, (keys.get(k) or {}).get("ceiling"), "higher caused trouble in an earlier session")
        vals[k] = v
    for x in fixes_undone(dict(cur, **vals)):       # never undo a fix you confirmed in the Troubleshooter
        if vals.get(x["key"]) != cur.get(x["key"], "default"):
            vals.pop(x["key"], None)
    proj = dict(cur, **vals)
    # VODKA: check the picks against its own video memory estimate, trim like its launcher would
    vnote = None
    if st.get("runner_kind") == "vodka":
        try:
            model = vram_model(st.get("vodka_version"), fetch=False)
            fit = vram_fit(model, st.get("gpu") or {}, st.get("launcher") or {}, proj, _DISPLAY.get("size"),
                           vram_observed(st.get("settings_path")), locked=set(locked) | {"neural_rendering", "frame_warp"})
            if fit and fit["verdict"] == "over":
                for tr in fit["trims"]:
                    if not tr["launcher"] and tr["key"] in vals:
                        vals[tr["key"]] = tr["value"]
                        why[tr["key"]] = "trimmed to fit VODKA's video memory estimate"
                        held.append(tr["key"])
                proj = dict(cur, **vals)
                vnote = "Trimmed to fit VODKA's video memory estimate for your card."
        except Exception:
            pass
    # what this PC really did, from its own sessions
    samples = fps_samples(st["runs"], fps_ignored())
    fm = FpsModel(samples)
    last = next((x for x in reversed(samples) if not x["ignored"]), None)
    est = lambda vs: fm.fps(vs) if fm.ok else None
    # the level you picked comes first: a target may take a setting one level down, never further
    below = QUALITY_TIERS[max(0, QUALITY_TIERS.index(tier) - 1)]
    floor = {k: _tier_pick(k, below, tdef.get(k, "default")) for k in vals}
    lowered, reach = [], []
    ceil_fps = cap_ceiling(cur, (schema.get("frame_rate") or {}).get("values"),
                           target if "frame_rate" not in locked else None)
    asked, target = target, min(target, int(ceil_fps)) if target and ceil_fps else target
    before_vals, before_why, before_proj = dict(vals), dict(why), dict(proj)
    if target and fm.ok:
        for _ in range(300):
            e_now = est(proj)
            if e_now >= target:
                break
            best = None
            for k in vals:
                lad = ladder(k)
                lc, lf = level(k, proj.get(k, "default")), level(k, floor.get(k))
                if lc is None or lc == 0 or (lf is not None and lc <= lf):
                    continue
                gain = est(dict(proj, **{k: lad[lc - 1]})) - e_now
                score = gain * (0.3 + lc / (len(lad) - 1))              # ease everything down evenly, highest first
                if gain > 0.08 and (best is None or score > best[0]):   # not worth the looks for less than that
                    best = (score, k, lad[lc - 1])
            if not best:
                break
            proj[best[1]] = vals[best[1]] = best[2]
            why[best[1]] = f"lowered for your {target} fps target"
            if best[1] not in lowered:
                lowered.append(best[1])
        if est(proj) < target * 0.97:       # out of reach with what this may change: what would get there?
            # and don't trade away the looks for a few fps that still miss it
            vals, why, proj, lowered = before_vals, before_why, before_proj, []
            trial = dict(proj)
            def step(k, v, text):
                if k in schema and v in schema[k]["values"] and trial.get(k, "default") != v:
                    before = est(trial)
                    after = est(dict(trial, **{k: v}))
                    if est(trial) < target and after > before + 0.5:
                        trial[k] = v
                        reach.append(dict(key=k, to=v, text=text, est=round(after), locked=k in set(mem.get("locked", []))))
            um = lambda: level("upscaler_mode", trial.get("upscaler_mode", "default")) or 0
            if trial.get("neural_rendering") == "on":
                step("neural_rendering", "off", "DLSS 5 Neural Rendering off")
            for v, nm in () if "upscaler_mode" in locked else (("quality", "Quality"), ("balanced", "Balanced"), ("performance", "Performance")):
                if um() > level("upscaler_mode", v):
                    step("upscaler_mode", v, f"upscaling at {nm}")
            step("ray_reconstruction", "off", "Ray Reconstruction off")
    est_fps = est(proj)
    if est_fps and ceil_fps:
        est_fps = min(est_fps, ceil_fps)
    spread = min(0.4, (fps_spread(samples) ** 2 + fm.doubt(proj) ** 2) ** 0.5) if fm.ok else None
    bound = None
    if fm.ok:
        g_ms, c_ms = fm.ms(proj)
        bound = "cpu" if c_ms > g_ms else "gpu"
    changes = {k: dict(frm=cur.get(k, "default"), to=v, why=why.get(k, ""))
               for k, v in vals.items() if str(cur.get(k, "default")) != str(v)}
    if target and "frame_rate" in schema and "frame_rate" not in locked:
        want = cap_for_target(target, proj, schema["frame_rate"]["values"])
        now = cur.get("frame_rate", "default")
        if want and (not str(now).isdigit() or int(want) > int(now)):
            changes["frame_rate"] = dict(frm=now, to=want, why=f"cap that lets you reach {target} real fps"
                                         + (" (frame generation counts against it)" if fg_mult(proj) > 1 and vodka_08() else ""))
    notes = []
    mult = fg_mult(cur)
    if asked and target != asked:
        notes.append(f"With {mult}x frame generation, the highest frame rate cap allows {target} real fps, so this aims "
                     f"for {target} instead of {asked}. A lower multiplier allows more." if mult > 1 else
                     f"The highest frame rate cap allows {target} real fps, so this aims for that.")
    if not fm.ok:
        notes.append("No usable session measured yet, so there's no frame rate estimate and this follows your hardware "
                     "only. Play a few minutes below the frame rate cap, then pick a level again.")
    else:
        notes.append(f"Measured from {fm.n} session{'s' if fm.n != 1 else ''} on this PC. The newest ran at "
                     f"{last['fps']:.0f} real fps, limited by your {'CPU' if last['bound'] == 'cpu' else 'graphics card'}.")
        if target and est_fps < target * 0.97 and not lowered:
            txt = f"{target} real fps is out of reach at {tier.capitalize()}, so everything stays at the level you picked."
            if reach:
                txt += " Added one after another, these are estimated to give (real fps): " + ", ".join(
                    f"{x['text']}{' (on your keep-as-is list)' if x['locked'] else ''} about {x['est']}" for x in reach) + "."
            if not reach or reach[-1]["est"] < target:
                cc = 1000 / fm.ms(proj)[1] if fm.cpu_ms else None
                if cc and cc < target * 1.05:
                    txt += f" Your CPU then tops out around {cc:.0f}."
            notes.append(txt)
            if "upscaler_mode" in locked and (level("upscaler_mode", proj.get("upscaler_mode", "default")) or 0) > 2:
                um_ = proj.get("upscaler_mode", "default")
                notes.append(f"Upscaling stays at {um_.capitalize() if um_ != 'default' else 'the default'} because you "
                             "picked it. It's usually one of the biggest things you could change for more fps.")
        if lowered:
            notes.append(f"{len(lowered)} settings go one step below {tier.capitalize()} to reach {target} real fps.")
    if vnote:
        notes.append(vnote)
    if locked & set(DYN["ladders"]):
        notes.append("Settings on your keep-as-is list and fixes being tested aren't touched.")
    return dict(ok=True, tier=tier, target=target, est_fps=round(est_fps) if est_fps else None,
                est_lo=round(est_fps * (1 - spread)) if est_fps else None, est_hi=round(min(est_fps * (1 + spread), ceil_fps or 1e9)) if est_fps else None,
                reachable=bool(not asked or not est_fps or est_fps >= asked * 0.97), reach=reach,
                base_fps=round(last["fps"]) if last else None, bound=bound,
                changes=changes, lowered=lowered, held=sorted(set(held) & set(changes)), notes=notes,
                count=len(changes))

def quality_result(runs):
    """How the last quality pick turned out: its estimate against the first session that ran with those settings."""
    q = load_json(rfile("quality_pick.json"), {})
    if not q.get("time") or not q.get("est_lo"):
        return None
    for r in runs or []:
        vals = (r.get("settings") or {}).get("values") or {}
        if (r.get("start") or 0) > q["time"] and r.get("steady_fps") and \
                all(str(vals[k]) == str(v) for k, v in (q.get("values") or {}).items()
                    if k in vals and k != "neural_rendering"):
            return dict(tier=q.get("tier"), lo=q["est_lo"], hi=q["est_hi"], got=round(r["steady_fps"]))
    return None

def state_with(values):
    """The current state with the page's unsaved changes on top."""
    st = TUNER.state()
    if isinstance(values, dict) and values:
        st["values"] = dict(st["values"], **{str(k): str(v) for k, v in list(values.items())[:400]})
    return st

def quality_preview(target=None, values=None):
    out, st = [], state_with(values)
    for t in QUALITY_TIERS:
        try:
            p = quality_plan(t, target, st)
            out.append({k: p.get(k) for k in ("tier", "est_fps", "est_lo", "est_hi", "reachable", "count")}
                       | dict(lowered=len(p.get("lowered") or [])))
        except Exception as e:
            out.append(dict(tier=t, error=str(e)[:200]))
    runs = st["runs"]
    smp = [dict(id=round(x["start"] or 0), start=x["start"], fps=round(x["fps"]), ignored=x["ignored"], capped=x["capped"],
                secs=x["secs"]) for x in fps_samples(runs, fps_ignored())][-8:]
    return dict(tiers=out, target=target, sessions=smp[::-1], last=quality_result(runs))

# ---------------------------------------------------------------- frame rate target: what would get you there
FPS_GPU_HEAVY = ["volumetrics_quality", "global_illumination_quality", "reflection_quality", "directional_shadow_quality",
                 "local_shadow_quality", "rt_directional_shadows", "shadow_soft_shadows", "lighting_quality",
                 "water_quality", "tessellation"]
FPS_CPU_HEAVY = ["draw_scale", "lod_scale", "crowd_density", "traffic_density", "grass_lod", "vehicle_hd_count"]

def fps_suggestions(st, target=None):
    """Your last real session against your frame rate target, and the changes most likely to close the gap,
    biggest first. Includes features Auto leaves to you (Neural Rendering, native resolution, DLSS preset)."""
    target = target or target_fps()
    vals = real_values(st)
    schema = {x["key"]: x for x in st.get("schema") or []}
    launcher = st.get("launcher") or {}
    locked = set(load_json(rfile("auto.json"), {}).get("locked", []))
    nvidia = ((st.get("gpu") or {}).get("vendor") == "nvidia")
    plays = [r for r in (st.get("runs") or []) if r.get("kind") == "Play" and r.get("settings") and r.get("fps_median")]
    last = None
    for r in reversed(plays):
        e = evaluate_run(r, st.get("crashes") or [], False)
        if (e.get("duration_s") or 0) >= 180:
            last = e
            break
    g = lambda k: vals.get(k, "default")
    out = []
    def add(key, to, impact, why, launcher_opt=False, label=None):
        if not launcher_opt:
            x = schema.get(key)
            if not x or to not in x["values"] or g(key) == to:
                return
            if key in ("upscaler_mode", "frame_generation") and key in locked:
                return                                       # you picked this mode yourself
            label = label or x.get("label") or key
        out.append(dict(key=key, to=to, frm=(launcher.get(key) if launcher_opt else g(key)), impact=impact, why=why,
                        label=label or key, launcher=launcher_opt, locked=key in locked))
    # 1. the cap itself
    if "frame_rate" in schema:
        want = cap_for_target(target, vals, schema["frame_rate"]["values"])
        now = int(g("frame_rate")) if str(g("frame_rate")).isdigit() else 30
        if want and int(want) > now:
            add("frame_rate", want, "needed", f"the {now} fps cap stops you at {now // (fg_mult(vals) if vodka_08() else 1)} "
                                              f"real fps" + (" (frame generation counts against it)" if fg_mult(vals) > 1 and vodka_08() else ""))
    fm = (last or {}).get("fps_median")
    if fm and fm >= target * 0.97:
        return dict(target=target, fps=fm, low=(last or {}).get("fps_low"), bound=(last or {}).get("bound"),
                    reached=True, suggestions=out)
    gap = (target / fm) if fm else None
    cpu_bound = (last or {}).get("bound") == "cpu"
    gpu = []
    um = g("upscaler_mode")
    if um == "native":
        gpu.append(("upscaler_mode", "quality", "big", "renders about 45% fewer pixels; DLSS Quality looks close to native"))
    elif um in ("ultra quality", "default", "quality"):
        gpu.append(("upscaler_mode", "balanced" if um != "ultra quality" else "quality", "big" if um == "ultra quality" else "medium",
                    "fewer pixels rendered, upscaled back"))
    elif um == "balanced":
        gpu.append(("upscaler_mode", "performance", "medium", "fewer pixels rendered, upscaled back"))
    if nvidia and g("neural_rendering") == "on":
        if g("neural_rendering_passes") in ("2x", "3x"):
            gpu.append(("neural_rendering_passes", "1x", "big", "each extra DLSS 5 pass costs about as much as the first"))
        sc = g("neural_rendering_scale")
        if sc in ("default", "100%", "75%"):
            gpu.append(("neural_rendering_scale", "50%", "big", "DLSS 5 at half resolution costs about a quarter as much"))
        gpu.append(("neural_rendering", "off", "big", "DLSS 5 is the most expensive feature in the game"))
    if nvidia and str(launcher.get("dlssPreset")) in ("M", "L"):
        add("dlssPreset", "K", "medium", f"DLSS preset {launcher['dlssPreset']} is the heaviest model; K looks nearly as good",
            launcher_opt=True, label="DLSS preset (VODKA launcher)")
    if nvidia and g("ray_reconstruction") == "on":
        gpu.append(("ray_reconstruction", "off", "medium", "Ray Reconstruction runs a large model every frame"))
    if launcher.get("console") == "series-x" and g("bvh_quality") == "ultra" and g("vehicle_max_texture_quality") == "ultra":
        gpu.append(("bvh_quality", "high", "medium", "turns off PS5 Pro detail (more ray-traced geometry)"))
    for k in FPS_GPU_HEAVY:
        if g(k) == "ultra":
            gpu.append((k, "high", "small", "ultra to high"))
    if g("raw_reflections") == "on":
        gpu.append(("raw_reflections", "off", "small", "reflections go back through the game's own filters"))
    if g("full_reflections") == "on":
        gpu.append(("full_reflections", "off", "small", "reflections back to the game's own detail for your quality level"))
    if g("frame_warp") == "on":
        gpu.append(("frame_warp", "off", "small", "Frame Warp re-projects every shown frame"))
    cpu = []
    ds = g("draw_scale")
    if ds in ("150%", "125%"):
        cpu.append(("draw_scale", "100%", "medium", "draws far fewer distant objects (CPU and GPU)"))
    for k, hi, lo in (("lod_scale", ("4", "2"), "1.5"), ("grass_lod", ("4", "2"), "1.5"), ("vehicle_hd_count", ("8", "6"), "4")):
        if g(k) in hi:
            cpu.append((k, lo, "small", "less detail kept far away"))
    for k in ("crowd_density", "traffic_density"):
        if g(k) in ("125%", "150%"):
            cpu.append((k, "100%", "small", "fewer people and cars to simulate"))
    for k, to, imp, why in (cpu + gpu if cpu_bound else gpu + cpu):
        add(k, to, imp, why)
    rank = {"needed": 0, "big": 1, "medium": 2, "small": 3}
    out.sort(key=lambda s: rank[s["impact"]])
    # how many to show: a small gap needs fewer changes
    n = 3 if gap and gap < 1.15 else 5 if gap and gap < 1.5 else 7
    return dict(target=target, fps=fm, low=(last or {}).get("fps_low"), bound=(last or {}).get("bound"), reached=False,
                gap=round(gap, 2) if gap else None, suggestions=out[:n])

# ---------------------------------------------------------------- VODKA's own video memory estimate (0.8.0+)
# A port of VODKA's launcher/src/budget.ts (measure + evaluateConfigFit). The numbers are not copied into the tuner:
# vram-model.json is downloaded for the VODKA version you have, so the tuner and the launcher always agree.
VRAM_MODEL_FILE = "vram_model.json"
_vram_model_busy = {}
_RES_CHOICES = ["3840x2400", "3840x2160", "3440x1440", "2560x1600", "2560x1440", "1920x1200",
                "1920x1080", "1680x1050", "1664x936", "1280x800", "1280x720"]
_SERIES_S_NATIVE = {"1280x720", "1280x800", "1664x936", "1680x1050", "1920x1080", "1920x1200", "2560x1440"}
VRAM_TRIMS = [("neural_rendering", "off"), ("ray_reconstruction", "off"), ("frame_warp", "off"),
              ("dlssInt8", "off"), ("dlssPreset", "default"), ("texture_detail", "1 level down"),
              ("texture_detail", "2 levels down"), ("frame_generation", "off"), ("upscaler_mode", "performance"),
              ("console", "series-s")]
VRAM_LAUNCH_KEYS = {"console", "dlssPreset", "dlssInt8"}
VRAM_PART_NAMES = {"console": "Base game", "proDetail": "PS5 Pro detail", "resolution": "Resolution",
                   "upscaler_mode": "Upscaler mode", "ray_reconstruction": "Ray Reconstruction",
                   "neural_rendering": "Neural Rendering", "frame_generation": "Frame generation",
                   "frame_warp": "Frame Warp"}

def _vnum(v):
    return tuple(int(x) for x in re.findall(r"\d+", str(v or ""))[:3]) or (0,)

def vram_model(version, fetch=True):
    """VODKA's calibrated video memory model for <version>, cached. None before 0.8.0 or if never downloaded."""
    if not version or _vnum(version) < (0, 8, 0):
        return None
    c = load_json(rfile(VRAM_MODEL_FILE), {})
    if c.get("version") == version and isinstance(c.get("model"), dict):
        return c["model"]
    if fetch and not _vram_model_busy.get(version):
        def get(v=version):
            try:
                tag = v if v.startswith("v") else "v" + v
                raw = vodka_source(tag, "launcher/src/vram-model.json", 200_000)
                m = json.loads(raw.decode("utf-8-sig"))
                if isinstance(m, dict) and "series_s" in m and "fg" in m:
                    save_json(rfile(VRAM_MODEL_FILE), dict(version=v, model=m, time=time.time()))
            except Exception:
                pass
            _vram_model_busy.pop(v, None)
        _vram_model_busy[version] = True
        threading.Thread(target=get, daemon=True).start()
    return c.get("model") if isinstance(c.get("model"), dict) else None   # an older version's model beats none

def vram_observed(settings_path):
    """VODKA 0.8.0+'s record of the last session's measured video memory (written next to settings.ini)."""
    if not settings_path:
        return None
    f = os.path.join(os.path.dirname(settings_path), "vram-observed.json")
    try:
        if os.path.getsize(f) > 64 * 1024:
            return None
    except OSError:
        return None
    o = load_json(f, None)
    if not isinstance(o, dict) or o.get("schema") != 1 or (o.get("windows") or 0) < 3 or not o.get("gpu"):
        return None
    return o

def _jround(x):
    return int(math.copysign(math.floor(abs(x) + 0.5), x))     # Rust f64::round, like the launcher

def _output_size(console, resolution, display, ultrawide):
    if resolution and resolution != "default":
        return resolution
    x = console == "series-x"
    if not display:
        return "3840x2160" if x else "1920x1080"
    w, h = display
    if ultrawide and 640 <= w <= 7680 and 360 <= h <= 4320:
        return f"{w}x{h}"
    cap, largest = (3840 * 2400 if x else 2560 * 1440), None
    for size in _RES_CHOICES:
        sw, sh = map(int, size.split("x"))
        if sw > w or sh > h or sw * sh > cap:
            continue
        if sw * h == sh * w:
            return size
        largest = largest or size
    return largest or "1280x720"

def _gpu_arch(gpu):
    v, s = gpu.get("vendor"), gpu.get("rtx_series")
    if v == "nvidia" and s:
        return {20: "turing", 30: "ampere", 40: "ada", 50: "blackwell"}.get(s, "unknown")
    if v == "amd" and gpu.get("rdna"):
        return f"rdna{gpu['rdna']}"
    return "unknown"

def _fit_signature(launch, values, display, linux_pins=None):
    v = dict(values or {})
    g = lambda k: v.get(k) or "default"
    console = launch.get("console") or "series-s"
    return dict(console=console, resolution=_output_size(console, launch.get("resolution") or "default", display,
                                                         bool(launch.get("ultrawide"))),
                dlssPreset=launch.get("dlssPreset") or "default", dlssInt8=launch.get("dlssInt8") or "off",
                streamBudget=launch.get("streamBudget") or 0, cardBudget=launch.get("cardBudget") or 0,
                keptMipsMb=launch.get("keptMipsMb") or 0, upscaler=g("upscaler"), upscalerMode=g("upscaler_mode"),
                scalingMode=g("scaling_mode"), rayReconstruction=g("ray_reconstruction"),
                frameGeneration=g("frame_generation"), frameGenerator=g("frame_generator"),
                textureDetail=g("texture_detail"), frameWarp=g("frame_warp"), neuralRendering=g("neural_rendering"),
                neuralRenderingScale=g("neural_rendering_scale"), bvhQuality=g("bvh_quality"),
                vehicleMaxTextureQuality=g("vehicle_max_texture_quality"),
                proDetail=console == "series-x" and g("bvh_quality") == "ultra" and g("vehicle_max_texture_quality") == "ultra")

def _fit_measure(m, gpu, launch, values, display, observed_budget):
    clamp = lambda x, lo, hi: max(lo, min(x, hi))
    arch = _gpu_arch(gpu)
    total = round(gpu.get("vram_mb") or 0)
    reserve = clamp(total * m["reserve_percent"] // 100, m["reserve_min"], m["reserve_max"])
    budget = observed_budget if observed_budget > 0 else max(0, total - reserve)
    if launch.get("cardBudget") and launch["cardBudget"] > 0:
        budget = min(launch["cardBudget"], budget)
    tier = 0 if budget < m["split"] else 1
    s = _fit_signature(launch, values, display)
    x = s["console"] == "series-x"
    vid = str(gpu.get("vendor_id") or "").lower()
    nvidia = gpu.get("vendor") == "nvidia" or vid == "0x10de" or arch in ("turing", "ampere", "ada", "blackwell")
    amd = gpu.get("vendor") == "amd" or vid == "0x1002" or arch.startswith("rdna")
    enabled = s["upscaler"] != "off"
    dlss = nvidia and s["upscaler"] in ("dlss", "default")
    rr = dlss and s["rayReconstruction"] == "on"
    scales = m["scales"]
    mode = s["upscalerMode"]
    if mode == "native" and s["console"] == "series-s" and not (
            nvidia and s["upscaler"] in ("dlss", "default") and s["resolution"] in _SERIES_S_NATIVE):
        mode = "quality"
    ratio = scales.get(mode) or []
    if enabled:
        a, b = (ratio + [0, 0])[:2] if ratio else (0, 0)
    else:
        parts = (s["scalingMode"].split("/") + ["x"])[:2]
        a, b = (float(parts[0]), float(parts[1])) if all(re.fullmatch(r"\d+(\.\d+)?", q) for q in parts) else (0, 0)
    da, db = scales["quality" if s["console"] == "series-s" else "performance"]
    scale = a / b if a > 0 and b >= a else da / db
    rm = re.fullmatch(r"(\d+)x(\d+)", s["resolution"])
    w, h = (int(rm.group(1)), int(rm.group(2))) if rm else (0, 0)
    pixels = w * h if 0 < w <= 65535 and 0 < h <= 65535 else m["output_pixels"]
    out = pixels / 1e6
    delta = out - m["output_pixels"] / 1e6
    output = clamp(_jround(delta * m["output_rate"]), m["output_min"], m["output_max"])
    internal = clamp(_jround((out * scale * scale - m["internal_pixels"] / 1e6) * m["internal_rate"]),
                     m["internal_min"], m["internal_max"])
    base = (m["series_x"] if x else m["series_s"])[tier] + min(output, 0) + min(internal, 0)
    if amd:
        base += m["amd"][tier]
    if s["textureDetail"] == "1 level down":
        base -= m["texture_one"][tier]
    if s["textureDetail"] == "2 levels down":
        base -= m["texture_two"][tier]
    if s["streamBudget"] > 0:
        physical = total or budget
        avail = min(physical, budget)
        auto = (m["stream_x"] if x else m["stream_s"]) if avail <= 0 or physical >= m["split"] else \
            min(math.floor(avail * 16 / m["stream_divisor"]) / 16, m["stream_cap_mib"])
        base += clamp(_jround((s["streamBudget"] - auto) * m["stream_percent"] / 100), m["stream_min"], m["stream_max"])
    if s["keptMipsMb"] > 0:
        auto = clamp(budget // m["kept_divisor"], m["kept_min"], m["kept_max"])
        base += _jround((s["keptMipsMb"] - auto) * m["kept_percent"] / 100)
    segs, est = [], 0
    def add(id_, cost, kind):
        nonlocal est
        if cost <= 0:
            return
        est += cost
        segs.append(dict(id=id_, name=VRAM_PART_NAMES.get(id_, id_), mb=cost, kind=kind))
    add("console", base, "base")
    if s["proDetail"]:
        add("proDetail", m["pro"][tier], "base")
    add("resolution", output, "base")
    add("upscaler_mode", internal, "feature")
    extra = max(0, _jround(delta * m["feature_rate"]))
    if rr:
        add("ray_reconstruction", m["rr"][tier] - (m["int8_discount"] if s["dlssInt8"] != "off" else 0) + extra,
            "experimental")
    if nvidia and enabled and s["neuralRendering"] == "on":
        nr = int(s["neuralRenderingScale"][:-1]) / 100 if s["neuralRenderingScale"] in ("25%", "50%", "75%") else 1
        add("neural_rendering", m["neural_base"] + _jround(m["neural_rate"] * (out / (m["output_pixels"] / 1e6)) * nr * nr),
            "experimental")
    fallback = not nvidia and s["frameGenerator"] == "dlss"
    mult = "2x" if fallback and s["frameGeneration"] in ("3x", "4x") else s["frameGeneration"]
    fg = m["fg"][["2x", "3x", "4x"].index(mult)] if enabled and mult in ("2x", "3x", "4x") else 0
    alternate = fallback or s["frameGenerator"] in ("fsr", "xess")
    if fg:
        add("frame_generation", fg + (m["alternate_generator"] if alternate else 0) + extra, "feature")
    if nvidia and enabled and s["frameWarp"] == "on" and (not fg or not alternate):
        add("frame_warp", (m["warp_with_fg"] if fg else m["warp"]) + max(0, _jround(delta * m["warp_rate"])),
            "experimental")
    over = budget > 0 and est >= budget + m["over"]
    tight = budget > 0 and est + max(budget // m["margin_divisor"], m["margin_min"]) >= budget
    flagged = []
    if tight:
        flagged += [sg["id"] for sg in segs if sg["id"] != "console" or x]
        if s["textureDetail"] != "2 levels down":
            flagged.append("texture_detail")
    int8p = "M" if s["dlssInt8"] in ("m-int8", "m-perf") else "L" if s["dlssInt8"] in ("l-int8", "l-perf") else None
    preset = int8p or s["dlssPreset"]
    compute = budget > 0 and dlss and not rr and arch in ("turing", "ampere") and preset in ("M", "L")
    if compute:
        flagged.append("dlssInt8" if int8p else "dlssPreset")
    return dict(verdict="over" if over else "tight" if tight or compute else "fits", estimated_mb=est,
                budget_mb=budget, total_mb=total, arch=arch, segments=segs, flagged=flagged,
                preset_advice=preset if compute else None, signature=s)

def measured_vram(runs, keys):
    """The newest session with video memory readings in the tuner's own log analysis: what the card really used.
    VODKA's estimate only counts the big features, so this is what to trust when the two disagree."""
    for r in reversed(runs or []):
        peak, bud = r.get("vram_peak_mb"), r.get("vram_budget_mb")
        if peak and bud and peak >= 3500:      # like VODKA: early loading readings say nothing
            rv = ((r.get("settings") or {}).get("values") or {})
            return dict(peak_mb=peak, budget_mb=bud, when=r.get("start"),
                        pressure=(r.get("mem_pressure") or 0) >= 3,
                        values={k: str(v) for k, v in rv.items() if k in keys and k not in LAUNCHER_OWNED})
    return None

def same_settings(measured, values):
    """Did that session run with these settings? (Only settings the tuner knows; missing = default.)"""
    sv = measured.get("values") or {}
    if not sv:
        return False
    keys = set(sv) | {k for k in (values or {}) if k not in LAUNCHER_OWNED}
    return all(str(sv.get(k, "default")) == str((values or {}).get(k, "default")) for k in keys)

def vram_fit(model, gpu, launch, values, display=None, observed=None, locked=()):
    """VODKA's verdict for these settings: fits / tight / over, an estimate and, like the launcher's Trim to fit,
    the cheapest changes that would make it fit (in VODKA's order). None without a model or a known card size."""
    if not model or not (gpu or {}).get("vram_mb"):
        return None
    launch, values = dict(launch or {}), dict(values or {})
    obs = observed if observed and gpu.get("name") and observed.get("gpu", "").strip().lower() == gpu["name"].strip().lower() \
        and (not gpu.get("driver") or not observed.get("driverVersion") or observed["driverVersion"] == gpu["driver"]) else None
    try:
        meas = lambda: _fit_measure(model, gpu, launch, values, display, (obs or {}).get("medianBudgetMb") or 0)
        fit = meas()
        if obs and all(obs.get(k) == v for k, v in fit["signature"].items()):
            fit["observed"] = dict(peak_mb=obs.get("peakUsedMb"), median_mb=obs.get("medianUsedMb"),
                                   pressure=obs.get("maxPressureLevel", 0),
                                   pressure_seen=not (obs.get("maxPressureLevel", 0) <= 1 and
                                                      (obs.get("overTargetSamples") or 0) * 100 <= (obs.get("totalSamples") or 1)))
        trims, current = [], fit
        for key, value in VRAM_TRIMS:
            if current["verdict"] == "fits":
                break
            if current["verdict"] != "over" and key not in ("dlssInt8", "dlssPreset"):
                continue
            if key not in current["flagged"] or key in locked:
                continue
            if key == "texture_detail" and values.get(key) == value:
                continue
            launch_key = key in VRAM_LAUNCH_KEYS
            before = (launch if launch_key else values).get(key)
            (launch if launch_key else values)[key] = value
            nxt = meas()
            if nxt["estimated_mb"] >= current["estimated_mb"] and key not in ("dlssInt8", "dlssPreset"):
                if before is None:
                    (launch if launch_key else values).pop(key, None)
                else:
                    (launch if launch_key else values)[key] = before
                continue
            trims.append(dict(key=key, value=value, launcher=launch_key, saves_mb=current["estimated_mb"] - nxt["estimated_mb"]))
            current = nxt
        fit["trims"] = trims
        fit["after_trims"] = dict(verdict=current["verdict"], estimated_mb=current["estimated_mb"]) if trims else None
        fit.pop("signature", None)
        fit["uncertainty_mb"] = 150 if fit.get("observed") else 300
        return fit
    except Exception:
        return None

# ---------------------------------------------------------------- preset codes: share settings as a short text code
PRESET_TAG = "SAMMICH1-"

def preset_export():
    """Your current settings (only the ones not at default) as a code. Settings only: no names, paths or PC details
    beyond the graphics card model, so the person pasting it knows what it was tuned on."""
    import base64, zlib
    st = TUNER.state()
    known = {x["key"] for x in st.get("schema") or []} - LAUNCHER_OWNED
    vals = {k: v for k, v in (st.get("values") or {}).items() if k in known and v not in (None, "", "default")}
    if not vals:
        return dict(ok=False, error="All your settings are at default, so there's nothing to share yet.")
    g = st.get("gpu") or {}
    card = re.sub(r"^(NVIDIA|AMD|Intel\(R\))\s+(GeForce\s+)?", "", g.get("name") or "").strip()
    payload = dict(t=(st.get("runner") or {}).get("kind", "vodka"), rv=st.get("runner_version"), tv=APP_VERSION,
                   g=(card + (f" {round(g['vram_mb'] / 1024)} GB" if g.get("vram_mb") else "")).strip() or None, s=vals)
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()
    code = PRESET_TAG + base64.urlsafe_b64encode(zlib.compress(raw, 9)).decode().rstrip("=")
    return dict(ok=True, code=code, count=len(vals), card=payload["g"])

def preset_import(code):
    """Read a code and say what it would change. Nothing is saved here: the page loads it as unsaved edits."""
    import base64, zlib
    code = re.sub(r"\s+", "", str(code or ""))
    if not code.startswith(PRESET_TAG) or len(code) > 20000:
        return dict(ok=False, error="That doesn't look like a Sammich Tuner settings code (they start with SAMMICH1-).")
    try:
        b = code[len(PRESET_TAG):]
        d = zlib.decompressobj()
        raw = d.decompress(base64.urlsafe_b64decode(b + "=" * (-len(b) % 4)), 200_000)
        p = json.loads(raw)
        assert isinstance(p, dict) and isinstance(p.get("s"), dict)
    except Exception:
        return dict(ok=False, error="That code is damaged or cut off. Ask for it again and copy the whole thing.")
    st = TUNER.state()
    schema = {x["key"]: x for x in st.get("schema") or []}
    cur = st.get("values") or {}
    locked = set(load_json(rfile("auto.json"), {}).get("locked", []))
    changes, skipped, same = [], [], 0
    for k, v in list(p["s"].items())[:400]:
        k, v = str(k), str(v)
        x = schema.get(k)
        if not x or k in LAUNCHER_OWNED:
            skipped.append(dict(key=k, value=v, why="not a setting in your runner version"))
        elif v not in x["values"]:
            skipped.append(dict(key=k, value=v, label=x.get("label"), why="that value isn't offered in your version"))
        elif k in locked:
            skipped.append(dict(key=k, value=v, label=x.get("label"), why="you set it to never change"))
        elif (cur.get(k) or "default") == v:
            same += 1
        else:
            changes.append(dict(key=k, label=x.get("label") or k, cur=cur.get(k) or "default", new=v))
    # settings you changed that the code leaves at default
    resets = [dict(key=k, label=schema[k].get("label") or k, cur=v, new="default") for k, v in cur.items()
              if k in schema and k not in p["s"] and v not in (None, "", "default") and k not in locked and k not in LAUNCHER_OWNED]
    kind = (st.get("runner") or {}).get("kind", "vodka")
    return dict(ok=True, card=p.get("g"), runner=p.get("t"), runner_version=p.get("rv"), tuner_version=p.get("tv"),
                other_runner=p.get("t") not in (None, kind), changes=changes, resets=resets, skipped=skipped, same=same)

def compare_sessions(a_start, b_start):
    """Two play sessions side by side: their numbers, and the settings that differed between them."""
    st = TUNER.state()
    runs = {round(r.get("start") or 0, 1): r for r in st.get("runs") or [] if r.get("kind") == "Play"}
    pick = [runs.get(round(float(x), 1)) for x in (a_start, b_start)]
    if not all(pick):
        return dict(ok=False, error="Couldn't find both sessions in the launcher log any more.")
    pick.sort(key=lambda r: r.get("start") or 0)
    labels = {x["key"]: x.get("label") or x["key"] for x in st.get("schema") or []}
    out = []
    for r in pick:
        e = evaluate_run(r, st.get("crashes") or [], False)
        fg = ((r.get("settings") or {}).get("values") or {}).get("frame_generation", "default")
        out.append(dict(start=r.get("start"), minutes=round((e.get("duration_s") or 0) / 60, 1),
                        verdict=e.get("kind"), verdict_name=KIND_NAME.get(e.get("kind"), e.get("kind")),
                        reasons=e.get("reasons") or [], fps_median=e.get("fps_median"), fps_low=e.get("fps_low"),
                        cap=e.get("cap"), frame_gen=fg, vram_pct=e.get("vram_pct"),
                        hitches_per_min=e.get("hitches_per_min_warm"), bound=e.get("bound"),
                        hitch_mix=e.get("hitch_mix") or {}, worst_ms=r.get("hitch_worst_ms"),
                        crashed=e.get("kind") == "crash", texture_drops=r.get("stream_drops"),
                        ram_free=r.get("pc_ram_free_min_mb")))
    va = ((pick[0].get("settings") or {}).get("values") or {})
    vb = ((pick[1].get("settings") or {}).get("values") or {})
    diff = [dict(key=k, label=labels.get(k, k), a=va.get(k, "default"), b=vb.get(k, "default"))
            for k in sorted(set(va) | set(vb)) if va.get(k, "default") != vb.get(k, "default")]
    short = [i for i, x in enumerate(out) if (x["minutes"] or 0) < 5]
    return dict(ok=True, a=out[0], b=out[1], diff=diff, short=short)

def vodka_source(tag, path, limit):
    """A file from VODKA's source for one version: GitHub first, then the official mirror its README names."""
    err = None
    for base in (f"https://raw.githubusercontent.com/skuza-oss/vodka/{tag}/", f"https://git.gtahub.st/skuza/vodka/raw/tag/{tag}/"):
        try:
            return _gh_get(base + path, binary=True, limit=limit)
        except Exception as e:
            err = err or e
    raise err

def vodka_exe_check():
    """Without the source: are the settings the tuner knows still named in the installed vodka.exe?"""
    try:
        with open(os.path.join(vodka_dir(read_launcher_config()[1]) or "", "vodka.exe"), "rb") as f:
            b = f.read(200_000_000)
    except OSError:
        return None
    gone = [x["key"] for x in SCHEMA["schema"] if x["key"].encode() not in b]
    return dict(total=len(SCHEMA["schema"]), gone=gone) if len(gone) < 20 else None      # that many means unreadable

def vodka_compat_check(version, force=False):
    """Compare VODKA <version>'s settings with the tuner's list. Saves the result; never raises."""
    if not version:
        return None
    path = rfile(COMPAT_FILE)
    c = load_json(path, {})
    if c.get("version") == version and not force and (c.get("status") in ("ok", "changes") or (
            c.get("status") == "program" and time.time() - (c.get("time") or 0) < 6 * 3600)):
        return c
    tag = version if version.startswith("v") else "v" + version
    try:
        src = vodka_source(tag, "crates/larp-game/src/settings.rs", 3_000_000).decode("utf-8", "replace")
        theirs = parse_vodka_settings(src)
        try:   # VODKA 0.8.0+ keeps the F9/F10 overlay settings in a second file; older tags don't have it
            extra = vodka_source(tag, "crates/larp-hle/src/settings/panels.rs", 500_000).decode("utf-8", "replace")
            theirs.update({k: v for k, v in parse_vodka_settings(extra).items() if k not in theirs})
        except Exception:
            pass
        if len(theirs) < 20:
            raise ValueError("the settings list didn't look right")
    except Exception as e:
        x, same = vodka_exe_check(), c.get("version") == version
        out = dict(version=version, status="unchecked", why=str(e)[:200], time=time.time(),
                   seen=c.get("seen") if same else None, logs=c.get("logs") if same else None)
        if x:
            names = {y["key"]: y["label"] for y in SCHEMA["schema"]}
            out.update(status="changes" if x["gone"] else "program", by="program", added=[], changed={}, **x,
                       labels={k: names[k] for k in x["gone"]})
        save_json(path, out)
        return out
    ours = {x["key"]: x for x in SCHEMA["schema"]}
    eff = dict(Now="at once", Reset="at once: the title makes its renderer's resources again", Start="at the next start")
    added, changed, gone = [], {}, []
    for k, t in theirs.items():
        if k in LAUNCHER_OWNED:
            continue
        if k not in ours:
            if t.get("values"):
                added.append(dict(key=k, section=t["section"], label=t.get("label") or k, desc=t.get("about") or "",
                                  values=["default"] + t["values"], effect=eff.get(t.get("when"), "at once"),
                                  env=t.get("env"), cat="New in your version", new=True, since=version))
        elif t.get("values") and ours[k]["values"][1:] != t["values"]:
            changed[k] = ["default"] + t["values"]
    gone = [k for k in ours if k not in theirs]
    labels = {k: (ours.get(k) or {}).get("label") or (theirs.get(k) or {}).get("label") or k for k in list(changed) + gone}
    out = dict(version=version, status="changes" if (added or changed or gone) else "ok", time=time.time(),
               total=len(theirs), added=added, changed=changed, gone=gone, labels=labels,
               logs=c.get("logs") if c.get("version") == version else None,
               seen=None)
    save_json(path, out)
    return out

def vodka_compat_logs(runs, crashes, version):
    """After the first real session (5+ min) on a new VODKA version, check the logs had what the tuner reads."""
    path = rfile(COMPAT_FILE)
    c = load_json(path, {})
    if c.get("version") != version or c.get("logs"):
        return
    for r in reversed(runs or []):
        if r.get("kind") != "Play" or (r.get("duration_s") or 0) < 300 or (r.get("version") not in (None, version)):
            continue
        try:
            e = evaluate_run(r, crashes or [], False)
        except Exception:
            return
        missing = [n for n, ok in (("frame rate", e.get("fps_median") is not None),
                                   ("video memory", e.get("vram_pct") is not None)) if not ok]
        c["logs"] = dict(ok=not missing, missing=missing, time=time.time())
        c["seen"] = None if missing else c.get("seen")
        save_json(path, c)
        return

def compat_schema(schema):
    """Apply the saved check to the built-in list: add new settings, offer new values, hide removed ones."""
    c = load_json(rfile(COMPAT_FILE), {})
    if c.get("status") != "changes":
        return schema
    gone, changed = set(c.get("gone") or []), c.get("changed") or {}
    out = []
    for x in schema:
        if x["key"] in gone:
            continue
        if x["key"] in changed:
            x = dict(x, values=changed[x["key"]])
        out.append(x)
    have = {x["key"] for x in out}
    for a in c.get("added") or []:
        if a["key"] not in have:
            out.append(dict(a))
            NEW_KEYS.add(a["key"])
    return out

# ---------------------------------------------------------------- AMD / Intel driver settings (experimental)
# AMD (ADLX, amdadlx64.dll): 3D settings apply to the whole card, every game. So the tuner swaps the player's
# choices in while VODKA is open and puts their own values back when it closes, only with their consent.
# Intel (IGCL, ControlLib.dll): 3D settings can be set for one program, so they're stored for vodka.exe only.
# Layouts follow the official SDK headers (GPUOpen ADLX SDK/Include, intel/drivers.gpu.control-library igcl_api.h).

def _onoff(desc_on, desc_off="Off"):
    return [("off", desc_off), ("on", desc_on)]

AMD_SETTINGS = [
    dict(key="anti_lag", label="Radeon Anti-Lag", group="Latency",
         desc="Lowers input lag by pacing the CPU to the GPU. Usually safe to leave on.",
         options=_onoff("On"), best="on"),
    dict(key="chill", label="Radeon Chill", group="Frame rate",
         desc="Lowers the frame rate when you're not moving to save power. Causes uneven frame rates in a game like this.",
         options=_onoff("On"), best="off"),
    dict(key="boost", label="Radeon Boost", group="Frame rate",
         desc="Drops resolution during fast movement. VODKA's own upscaler already handles resolution, so this mostly blurs.",
         options=_onoff("On"), best="off"),
    dict(key="frtc", label="Frame Rate Target Control", group="Frame rate",
         desc="A driver frame cap. VODKA has its own cap (frame_rate); use one or the other.",
         options=[("off", "Off")] + [(str(f), f"{f} fps") for f in (30, 40, 60, 90, 120, 144, 165)], best="off"),
    dict(key="vsync", label="Wait for Vertical Refresh (VSync)", group="Display",
         desc="The driver's VSync override. 'Off, unless the game asks' lets VODKA decide.",
         options=[("always_off", "Always off"), ("off_unless_app", "Off, unless the game asks"),
                  ("on_unless_app", "On, unless the game asks"), ("always_on", "Always on")], best="off_unless_app"),
    dict(key="enhanced_sync", label="Enhanced Sync", group="Display",
         desc="AMD's tear-reducing sync. Can cause stutter with frame generation.",
         options=_onoff("On"), best="off"),
    dict(key="sharpening", label="Radeon Image Sharpening", group="Image",
         desc="Driver sharpening on top of the game. VODKA already sharpens (RCAS/CAS), so this usually over-sharpens.",
         options=_onoff("On"), best="off"),
    dict(key="rsr", label="Radeon Super Resolution", group="Image",
         desc="Driver upscaling for games without their own. VODKA upscales itself, so leave this off.",
         options=_onoff("On"), best="off"),
    dict(key="afmf", label="AMD Fluid Motion Frames", group="Frame rate",
         desc="Driver frame generation. Don't stack it with VODKA's own frame generation.",
         options=_onoff("On"), best="off"),
]
AMD_BY_KEY = {s["key"]: s for s in AMD_SETTINGS}
_VSYNC = ["always_off", "off_unless_app", "on_unless_app", "always_on"]

INTEL_SETTINGS = [
    dict(key="low_latency", label="Low latency", group="Latency", desc="Intel's latency reduction for this game.",
         options=[("off", "Off"), ("on", "On"), ("boost", "On + Boost")], best="on"),
    dict(key="frame_limit", label="Frame rate limiter", group="Frame rate",
         desc="A driver frame cap for this game. VODKA has its own cap; use one or the other.",
         options=[("off", "Off")] + [(str(f), f"{f} fps") for f in (30, 40, 60, 90, 120, 144)], best="off"),
    dict(key="frame_pacing", label="Frame pacing", group="Frame rate", desc="Intel's frame pacing smoothing for this game.",
         options=[("off", "Off"), ("no_smoothing", "On, no smoothing"), ("max_smoothing", "On, max smoothing"),
                  ("competitive", "Competitive")], best="off"),
    dict(key="sharpening", label="Sharpening filter", group="Image",
         desc="Driver sharpening. VODKA already sharpens, so this usually over-sharpens.",
         options=_onoff("On"), best="off"),
]
INTEL_BY_KEY = {s["key"]: s for s in INTEL_SETTINGS}
_PACING = ["off", "no_smoothing", "max_smoothing", "competitive"]
_LOWLAT = ["off", "on", "boost"]

def _ref(x):
    """Address of a ctypes object, as a plain pointer argument."""
    import ctypes as C
    return C.c_void_p(C.addressof(x))

class _Vt:
    """Call a method on a C interface pointer by its vtable slot. Every argument is a ctypes scalar
    (pointers to outputs go in as _ref(x))."""
    def __init__(self, ptr):
        self.p = ptr
    def __call__(self, idx, *args, restype=None):
        import ctypes as C
        vt = C.cast(C.c_void_p(self.p), C.POINTER(C.POINTER(C.c_void_p)))[0]
        fn = C.CFUNCTYPE(restype or C.c_int, C.c_void_p, *[type(a) for a in args])(vt[idx])
        return fn(self.p, *args)
    def release(self):
        try:
            if self.p:
                self(1)
        except Exception:
            pass

class ADLX:
    """Minimal ADLX client: the first AMD GPU with the most memory, 3D settings services."""
    def __init__(self):
        import ctypes as C
        if not IS_WIN:
            raise OSError("AMD driver settings need Windows")
        try:
            self.dll = C.CDLL("amdadlx64.dll")
        except OSError:
            raise OSError("AMD Software (Adrenalin) driver not found: amdadlx64.dll isn't installed")
        ver = C.c_uint64(0)
        self.dll.ADLXQueryFullVersion.argtypes = [C.POINTER(C.c_uint64)]
        if self.dll.ADLXQueryFullVersion(C.byref(ver)) != 0:
            raise OSError("ADLX didn't report its version")
        sysp = C.c_void_p()
        self.dll.ADLXInitialize.argtypes = [C.c_uint64, C.POINTER(C.c_void_p)]
        r = self.dll.ADLXInitialize(ver.value, C.byref(sysp))
        if r not in (0, 1, 12) or not sysp.value:      # OK, ALREADY_ENABLED, ALREADY_INITIALIZED
            raise OSError(f"ADLX failed to start (code {r})")
        self.sys = _Vt(sysp.value)
        self.held = []
        lst = C.c_void_p()
        if self.sys(1, _ref(lst)) != 0 or not lst.value:
            raise OSError("ADLX found no GPUs")
        L = _Vt(lst.value)
        n = L(3, restype=C.c_uint)
        best, best_mem = None, -1
        for i in range(n):
            g = C.c_void_p()
            if L(11, C.c_uint(i), _ref(g)) == 0 and g.value:
                mem = C.c_uint(0)
                _Vt(g.value)(11, _ref(mem))
                if mem.value > best_mem:
                    if best:
                        best.release()
                    best, best_mem = _Vt(g.value), mem.value
                else:
                    _Vt(g.value).release()
        L.release()
        if not best:
            raise OSError("ADLX found no AMD GPU")
        self.gpu = best
        self.held.append(best)
        nm = C.c_char_p()
        self.gpu_name = (nm.value or b"").decode(errors="replace") if self.gpu(7, _ref(nm)) == 0 else ""
        svc = C.c_void_p()
        if self.sys(7, _ref(svc)) != 0 or not svc.value:
            raise OSError("ADLX 3D settings aren't available")
        self.svc = _Vt(svc.value)
        self.held.append(self.svc)
        s1 = C.c_void_p()
        self.svc1 = _Vt(s1.value) if self.svc(2, C.c_wchar_p("IADLX3DSettingsServices1"), _ref(s1)) == 0 and s1.value else None
        if self.svc1:
            self.held.append(self.svc1)

    def _feat(self, key):
        """(interface, kind) for a setting, or (None, why)."""
        import ctypes as C
        idx = dict(anti_lag=3, chill=4, boost=5, sharpening=6, enhanced_sync=7, vsync=8, frtc=9)
        p = C.c_void_p()
        if key in idx:
            r = self.svc(idx[key], C.c_void_p(self.gpu.p), _ref(p))
        elif key == "rsr":
            r = self.svc(14, _ref(p))
        elif key == "afmf":
            if not self.svc1:
                return None
            r = self.svc1(17, _ref(p))
        else:
            return None
        if r != 0 or not p.value:
            return None
        f = _Vt(p.value)
        sup = C.c_uint8(0)
        if f(3, _ref(sup)) != 0 or not sup.value:
            f.release()
            return None
        self.held.append(f)
        return f

    def read(self, keys=None):
        import ctypes as C
        out = {}
        for k in keys or AMD_BY_KEY:
            f = self._feat(k)
            if not f:
                out[k] = None          # not supported on this card/driver
                continue
            b = C.c_uint8(0)
            f(4, _ref(b))
            if k == "vsync":
                m = C.c_int(0)
                f(5, _ref(m))
                out[k] = _VSYNC[m.value] if 0 <= m.value < 4 else "off_unless_app"
            elif k == "frtc":
                fps = C.c_int(0)
                f(6, _ref(fps))
                out[k] = str(fps.value) if b.value else "off"
                out["_frtc_fps"] = fps.value          # the number Adrenalin remembers even while it's off
            else:
                out[k] = "on" if b.value else "off"
        return out

    def write(self, vals):
        import ctypes as C
        res = {}
        for k, v in vals.items():
            if k.startswith("_"):
                continue
            f = self._feat(k)
            if not f:
                res[k] = "not supported"
                continue
            if k == "vsync":
                r = f(6, C.c_int(_VSYNC.index(v)))
            elif k == "frtc":
                if v == "off":
                    if vals.get("_frtc_fps"):
                        f(8, C.c_int(int(vals["_frtc_fps"])))
                    r = f(7, C.c_uint8(0))
                else:
                    rng = (C.c_int * 3)()
                    f(5, _ref(rng))
                    fps = max(rng[0], min(rng[1] or 999, int(v))) if rng[1] else int(v)
                    r = f(8, C.c_int(fps))
                    r = f(7, C.c_uint8(1)) if r in (0, 1) else r
            else:
                slot = dict(anti_lag=5, chill=8, boost=7, sharpening=7, enhanced_sync=5, rsr=5, afmf=5)[k]
                r = f(slot, C.c_uint8(1 if v == "on" else 0))
            res[k] = "ok" if r in (0, 1) else f"error {r}"
        return res

    def close(self):
        for f in reversed(self.held):
            f.release()
        self.held = []
        try:
            self.dll.ADLXTerminate()
        except Exception:
            pass

_drv_lock = threading.Lock()

def amd_call(fn):
    """Run fn(ADLX) safely: start ADLX, do the work, always shut it down."""
    with _drv_lock:
        a = None
        try:
            a = ADLX()
            return fn(a)
        finally:
            if a:
                a.close()

class IGCL:
    """Minimal Intel Graphics Control Library client for per-game 3D features."""
    def __init__(self):
        import ctypes as C
        if not IS_WIN:
            raise OSError("Intel driver settings need Windows")
        try:
            self.dll = C.CDLL("ControlLib.dll")
        except OSError:
            raise OSError("Intel graphics driver control library (ControlLib.dll) not found")
        class Uid(C.Structure):
            _fields_ = [("Data1", C.c_uint32), ("Data2", C.c_uint16), ("Data3", C.c_uint16), ("Data4", C.c_uint8 * 8)]
        class Init(C.Structure):
            _fields_ = [("Size", C.c_uint32), ("Version", C.c_uint8), ("AppVersion", C.c_uint32), ("flags", C.c_uint32),
                        ("SupportedVersion", C.c_uint32), ("ApplicationUID", Uid)]
        class PBool(C.Structure):
            _fields_ = [("Enable", C.c_bool)]
        class PInt(C.Structure):
            _fields_ = [("Enable", C.c_bool), ("Value", C.c_int32)]
        class PEnum(C.Structure):
            _fields_ = [("EnableType", C.c_uint32)]
        class Prop(C.Union):
            _fields_ = [("BoolType", PBool), ("IntType", PInt), ("EnumType", PEnum), ("_pad", C.c_uint8 * 8)]
        class GetSet(C.Structure):
            _fields_ = [("Size", C.c_uint32), ("Version", C.c_uint8), ("FeatureType", C.c_int32),
                        ("ApplicationName", C.c_char_p), ("ApplicationNameLength", C.c_int8), ("bSet", C.c_bool),
                        ("ValueType", C.c_int32), ("Value", Prop), ("CustomValueSize", C.c_int32), ("pCustomValue", C.c_void_p)]
        self.GetSet = GetSet
        ia = Init(Size=C.sizeof(Init), Version=0, AppVersion=(1 << 16) | 1, flags=0)
        self.h = C.c_void_p()
        if self.dll.ctlInit(C.byref(ia), C.byref(self.h)) != 0:
            raise OSError("Intel control library failed to start")
        n = C.c_uint32(0)
        self.dll.ctlEnumerateDevices(self.h, C.byref(n), None)
        if not n.value:
            raise OSError("No Intel graphics adapter found")
        devs = (C.c_void_p * n.value)()
        self.dll.ctlEnumerateDevices(self.h, C.byref(n), devs)
        self.dev = devs[0]
        self.dll.ctlGetSet3DFeature.argtypes = [C.c_void_p, C.POINTER(GetSet)]

    FEATURE = dict(low_latency=(16, 4), frame_limit=(2, 2), frame_pacing=(0, 4), sharpening=(7, 2))

    def _gs(self, key, app, value=None):
        import ctypes as C
        ft, vt = self.FEATURE[key]
        name = app.encode()
        g = self.GetSet(Size=C.sizeof(self.GetSet), Version=0, FeatureType=ft, ApplicationName=name,
                        ApplicationNameLength=len(name), bSet=value is not None, ValueType=vt)
        if value is not None:
            if vt == 4:
                g.Value.EnumType.EnableType = value
            else:
                g.Value.IntType.Enable, g.Value.IntType.Value = value
        r = self.dll.ctlGetSet3DFeature(self.dev, C.byref(g))
        return r, g

    def read(self, app):
        out = {}
        for k in INTEL_BY_KEY:
            r, g = self._gs(k, app)
            if r != 0:
                out[k] = None
            elif k == "low_latency":
                e = g.Value.EnumType.EnableType
                out[k] = _LOWLAT[e] if e < 3 else "off"
            elif k == "frame_pacing":
                e = g.Value.EnumType.EnableType
                out[k] = _PACING[e] if e < 4 else "off"
            elif k == "frame_limit":
                out[k] = str(g.Value.IntType.Value) if g.Value.IntType.Enable else "off"
            else:
                out[k] = "on" if g.Value.IntType.Enable else "off"
                out["_sharp_value"] = g.Value.IntType.Value
        return out

    def write(self, app, vals, sharp_value=None):
        res = {}
        for k, v in vals.items():
            if k == "low_latency":
                val = _LOWLAT.index(v)
            elif k == "frame_pacing":
                val = _PACING.index(v)
            elif k == "frame_limit":
                val = (False, 0) if v == "off" else (True, int(v))
            elif k == "sharpening":
                val = (v == "on", int(sharp_value or 50))
            else:
                continue
            r, _ = self._gs(k, app, val)
            res[k] = "ok" if r == 0 else f"error {r:#x}"
        return res

    def close(self):
        try:
            self.dll.ctlClose(self.h)
        except Exception:
            pass

def intel_call(fn):
    with _drv_lock:
        a = None
        try:
            a = IGCL()
            return fn(a)
        finally:
            if a:
                a.close()

DRV_FILE = "gpu_driver.json"

def drv_data():
    return load_json(rfile(DRV_FILE), {})

def drv_vendor():
    return (_gpu_cache.get("vendor") or "") if _gpu_cache else ""

_drv_cache = {}

def drv_state(runner, fresh=False):
    """What the vendor tab shows: settings, the player's choices, the driver's current values, consent and history."""
    vendor = drv_vendor()
    d = drv_data()
    exe = (runner or {}).get("exe") or "vodka.exe"
    out = dict(vendor=vendor, exe=exe, consent=d.get("consent"), wanted=d.get("wanted", {}),
               snapshot=d.get("snapshot"), prior=d.get("prior"), last_apply=d.get("last_apply"),
               last_restore=d.get("last_restore"), notice=d.get("notice"))
    if vendor not in ("amd", "intel"):
        return out
    out["settings"] = [dict(s, options=[list(o) for o in s["options"]]) for s in
                       (AMD_SETTINGS if vendor == "amd" else INTEL_SETTINGS)]
    # the driver is only read when the tab asks (or after a change); the page's regular refresh uses the last reading
    if not fresh and _drv_cache.get("vendor") == vendor and _drv_cache.get("t"):
        out.update(current=_drv_cache.get("current"), available=_drv_cache.get("available"), gpu=_drv_cache.get("gpu"))
        return out
    try:
        if vendor == "amd":
            cur, gpu = amd_call(lambda a: (a.read(), a.gpu_name))
        else:
            cur, gpu = intel_call(lambda a: a.read(exe)), ""
        av = dict(ok=True)
    except Exception as e:
        cur, gpu, av = {}, "", dict(ok=False, why=str(e))
    _drv_cache.update(t=time.time(), vendor=vendor, current=cur, available=av, gpu=gpu)
    out.update(current=cur, available=av, gpu=gpu)
    return out

def drv_save(runner, body):
    vendor = drv_vendor()
    d = drv_data()
    if "consent" in body:
        if body["consent"] not in ("yes", "no"):
            return dict(ok=False, error="odd consent value")
        d["consent"] = body["consent"]
        d["consent_time"] = time.time()
        save_json(rfile(DRV_FILE), d)
        if body["consent"] == "no" and d.get("snapshot"):
            return drv_restore("you opted out")
        return dict(ok=True)
    table = AMD_BY_KEY if vendor == "amd" else INTEL_BY_KEY if vendor == "intel" else {}
    wanted = {}
    for k, v in (body.get("wanted") or {}).items():
        s = table.get(k)
        if not s or (v != "leave" and v not in [o[0] for o in s["options"]]):
            return dict(ok=False, error=f"Refused odd value {k} = {v!r}")
        if v != "leave":
            wanted[k] = v
    d["wanted"] = wanted
    save_json(rfile(DRV_FILE), d)
    if vendor == "intel":          # per-game: write now, remember what was there before the first change
        exe = (runner or {}).get("exe") or "vodka.exe"
        try:
            def work(a):
                cur = a.read(exe)
                prior = d.get("prior") or {}
                for k in wanted:
                    prior.setdefault(k, cur.get(k))
                back = {k: v for k, v in prior.items() if k not in wanted and v and k in INTEL_BY_KEY}
                res = a.write(exe, {**back, **wanted}, cur.get("_sharp_value"))
                return prior, res
            prior, res = intel_call(work)
        except Exception as e:
            return dict(ok=False, error=str(e))
        d["prior"] = {k: v for k, v in prior.items() if k in wanted}
        d["last_apply"] = dict(time=time.time(), results=res)
        save_json(rfile(DRV_FILE), d)
        _drv_cache.clear()
        return dict(ok=True, results=res)
    _drv_cache.clear()
    return dict(ok=True)

def drv_apply_amd(reason):
    """VODKA opened: remember the player's own AMD values, then switch to their tuner choices."""
    d = drv_data()
    if drv_vendor() != "amd" or d.get("consent") != "yes" or not d.get("wanted") or d.get("snapshot"):
        return
    wanted = d["wanted"]
    try:
        def work(a):
            before = a.read(list(wanted))
            if "frtc" not in wanted:
                before.pop("_frtc_fps", None)
            res = a.write({k: v for k, v in wanted.items() if before.get(k) is not None})
            return before, res
        before, res = amd_call(work)
    except Exception as e:
        d["last_apply"] = dict(time=time.time(), error=str(e), reason=reason)
        save_json(rfile(DRV_FILE), d)
        return
    snap = {k: v for k, v in before.items() if v is not None}
    d["snapshot"] = dict(time=time.time(), values=snap)
    d["prior"] = dict(time=time.time(), values=snap)       # kept after the restore, as a reminder
    d["last_apply"] = dict(time=time.time(), results=res, reason=reason)
    save_json(rfile(DRV_FILE), d)
    _drv_cache.clear()

def drv_restore(reason):
    """Put the player's own AMD values back, read them again and say whether they match."""
    d = drv_data()
    snap = (d.get("snapshot") or {}).get("values")
    if not snap:
        return dict(ok=True, nothing=True)
    try:
        def work(a):
            res = a.write(snap)
            after = a.read([k for k in snap if not k.startswith("_")])
            return res, after
        res, after = amd_call(work)
    except Exception as e:
        d["last_restore"] = dict(time=time.time(), error=str(e), reason=reason, expected=snap)
        d["notice"] = "restore_failed"
        save_json(rfile(DRV_FILE), d)
        return dict(ok=False, error=str(e))
    bad = {k: dict(expected=v, now=after.get(k)) for k, v in snap.items() if after.get(k) != v}
    d["last_restore"] = dict(time=time.time(), reason=reason, expected=snap, mismatches=bad, results=res)
    d["notice"] = "restore_check" if not bad else "restore_mismatch"
    d.pop("snapshot", None)
    save_json(rfile(DRV_FILE), d)
    _drv_cache.clear()
    return dict(ok=not bad, mismatches=bad)

def drv_on_vodka(open_now, was_open):
    """Called by the session watcher when VODKA (launcher or game) opens or closes."""
    try:
        if open_now and not was_open:
            drv_apply_amd("VODKA opened")
        elif was_open and not open_now:
            drv_restore("VODKA closed")
    except Exception:
        pass

def drv_startup_check():
    """A snapshot left over means the tuner was closed while VODKA ran: put the player's values back."""
    try:
        d = drv_data()
        if d.get("snapshot"):
            pr = running_processes()
            if not (pr.get("vodka.exe") or pr.get("vodka-launcher.exe")):
                hardware_scan(vodka_dir(read_launcher_config()[1]))
                if drv_vendor() == "amd":
                    drv_restore("the tuner was closed while VODKA was open")
    except Exception:
        pass

# ---------------------------------------------------------------- the Troubleshooter: symptoms -> likely settings
# Each candidate: (key regex, action, why). Actions: default | lower | raise | on | off | set:VALUE.
# "@untested" = any untested setting that isn't at default (newest changes first).
SYMPTOMS = [
    dict(id="lighting", icon="💡", label="Lighting looks wrong", group="Look",
         desc="Rooms too dark or blown out, light leaking through walls, odd colors",
         fixes=[("global_illumination_quality", "default", "global illumination decides how light bounces around rooms"),
                ("lighting_quality", "default", "the main lighting quality setting"),
                ("rt_(directional|local)_shadows", "default", "ray-traced shadows also block light; lowering them can let it leak"),
                ("rt_(lod_light|dynamic)_shadows", "default", "ray-traced light shadows"),
                ("timecycle_quality", "default", "controls time-of-day lighting and color grading"),
                ("volumetrics_lighting_quality", "default", "light in fog and haze"),
                ("ray_reconstruction", "off", "Ray Reconstruction re-draws ray-traced lighting and can shift it")]),
    dict(id="flicker", icon="⚡", label="Flickering lights or shadows", group="Look",
         desc="Shadows or lights popping, blinking or crawling",
         fixes=[("shadow_soft_shadows", "default", "soft-shadow filtering can flicker at the edges"),
                ("directional_screen_space_shadow_quality", "default", "screen-space shadows flicker as the camera moves"),
                ("rt_dynamic_shadows", "default", "ray-traced shadows from moving objects"),
                ("rt_local_shadows", "default", "ray-traced shadows from street lights and lamps"),
                ("local_shadow_quality", "lower", "shadows from street lights and lamps"),
                ("directional_shadow_quality", "lower", "sun and moon shadows"),
                ("frame_generation", "lower", "generated frames can show shadows in between positions")]),
    dict(id="ghosting", icon="👻", label="Ghosting or trails", group="Motion",
         desc="See-through copies or trails behind cars, people or the camera",
         fixes=[("frame_generation", "lower", "frame generation is the most common cause of trails"),
                ("ray_reconstruction", "off", "Ray Reconstruction can leave trails on moving reflections and shadows"),
                ("motion_blur", "off", "motion blur can look like ghosting"),
                ("upscaler_mode", "raise", "a higher render resolution gives the upscaler more to work with"),
                ("taa", "default", "the game's own anti-aliasing setting")]),
    dict(id="smear", icon="🫥", label="Blurry or smeary in motion", group="Motion",
         desc="Sharp when still, smudgy when moving",
         fixes=[("motion_blur", "off", "motion blur"), ("ray_reconstruction", "off", "Ray Reconstruction smooths fine detail in motion"),
                ("frame_generation", "lower", "generated frames are softer"), ("upscaler_mode", "raise", "higher render resolution"),
                ("depth_of_field", "off", "depth of field blurs anything out of focus")]),
    dict(id="hud", icon="🔤", label="HUD or text smearing", group="Motion",
         desc="Map, text or icons jitter or smudge while moving",
         fixes=[("frame_generation", "lower", "frame generation guesses HUD pixels between frames"),
                ("upscaler_mode", "raise", "higher render resolution")]),
    dict(id="shimmer", icon="✨", label="Shimmering or jaggy edges", group="Look",
         desc="Fences, wires and edges crawl or sparkle",
         fixes=[("upscaler_mode", "raise", "a higher render resolution means fewer jaggies"),
                ("taa", "default", "anti-aliasing smooths edges over time"),
                ("manual_mip_bias|texture_level_bias", "default", "a sharper texture bias adds shimmer"),
                ("upscaler_sharpening", "lower", "sharpening makes shimmer stand out"),
                ("vrs_enabled", "off", "variable-rate shading can make edges uneven")]),
    dict(id="trees", icon="🌲", label="Shimmering trees and leaves", group="Look",
         desc="Leaves and branches sparkle, crawl or boil, more so when moving or in wind",
         fixes=[("upscaler_sharpener", "default", "CAS sharpens every leaf edge so they sparkle; the default filter (RCAS) is gentler on foliage"),
                ("ray_reconstruction", "off", "Ray Reconstruction re-draws lighting on thin, see-through leaves and can make them boil"),
                ("shadow_alpha_shadow_quality", "default", "the shadows leaves cast on themselves and the ground; high values can flicker as leaves move"),
                ("frame_generation", "lower", "generated frames guess what's between real ones, and thousands of small moving leaves are hard to guess"),
                ("manual_mip_bias|texture_level_bias", "default", "a sharper texture bias makes leaf textures crawl"),
                ("upscaler_mode", "raise", "a higher render resolution gives thin branches more pixels"),
                ("tree_quality", "default", "very high tree detail packs in thinner branches that are harder to draw cleanly"),
                ("tree_tessellation_enabled", "default", "tree tessellation adds fine geometry that can flicker"),
                ("taa", "default", "the game's own anti-aliasing smooths foliage over time"),
                ("@untested", "default", "another untested setting")]),
    dict(id="blocky", icon="🔲", label="Blocky or pixelated shadows", group="Look",
         desc="Stair-stepped shadow edges, or shadows that pop in as boxes",
         fixes=[("rt_local_shadows", "default", "ray-traced shadows from street lights and lamps; VODKA 0.7.0 was still fixing square blocks in these on NVIDIA cards"),
                ("rt_directional_shadows", "default", "ray-traced sun and moon shadows"),
                ("rt_lod_light_shadows", "default", "ray-traced shadows from distant lights"),
                ("world_height_shadow_quality", "default", "the large-scale shadow map; above default it can draw in tiles"),
                ("ray_reconstruction", "off", "the ray-tracing denoiser can leave square patches in shadows"),
                ("rt_dynamic_shadows", "default", "ray-traced shadows from moving objects"),
                ("local_shadow_quality", "raise", "a sharper lamp shadow map smooths stair-stepped edges"),
                ("directional_screen_space_shadow_quality", "default", "screen-space shadows"),
                ("@untested", "default", "another untested setting")]),
    dict(id="artifacts", icon="🟥", label="Glitches, blocks or colored squares", group="Look",
         desc="Garbage pixels, colored or black squares, stretched shapes",
         fixes=[("dark_edges", "default", "turning dark edges off is known to cause square blocks"),
                ("rt_local_shadows", "default", "ray-traced lamp shadows: VODKA has been fixing square blocks in these on NVIDIA cards"),
                ("rt_directional_shadows", "default", "ray-traced sun and moon shadows"),
                ("@untested", "default", "untested settings are the likeliest cause of visual glitches"),
                ("vrs_enabled", "off", "variable-rate shading"), ("particle_quality", "default", "particles have had color bugs before"),
                ("upscaler_sharpener", "default", "the sharpening filter"),
                ("frame_generator", "default", "the frame generator choice")]),
    dict(id="textures", icon="🧱", label="Blurry or missing textures", group="Look",
         desc="Low-res, blurry or blank surfaces that stay that way",
         fixes=[("texture_detail", "raise", "texture detail"),
                ("texture_streaming_quality", "default", "texture streaming"),
                ("max_tex_upgrades_per_frame|texture_upgrades_a_frame", "raise", "how fast textures sharpen"),
                ("manual_mip_bias|texture_level_bias", "default", "texture sharpness bias"),
                ("tex_lod_scale_\\w+|texture_distance_\\w+", "default", "texture detail distances"),
                ("decoration_resolution_shift|decoration_texture_shift", "default", "decoration texture resolution")]),
    dict(id="popflicker", icon="🚗", label="Things popping in and out", group="Look",
         desc="Cars, trees, props or lights appearing and vanishing, even close by",
         fixes=[("lod_scale", "default", "object detail above 1× asks the console's fixed streaming memory to hold far more models; when it fills, nearby ones get dropped and reloaded"),
                ("@group:tex_lod_scale_\\w+:Texture detail distances", "default", "all texture detail distances at once (they add up to a lot of streaming)"),
                ("draw_scale", "default", "draw distance above 100% loads more of the city than the game expects"),
                ("vehicle_hd_count", "default", "more high-detail cars than the game was built for"),
                ("rt_lod_light_shadows", "default", "ray-traced shadows of distant lights switch on and off as lights change detail level"),
                ("grass_lod", "default", "grass detail distance"),
                ("max_tex_upgrades_per_frame|texture_upgrades_a_frame", "default", "very fast texture upgrades can churn the texture memory"),
                ("small_cull_threshold", "default", "drawing every tiny object adds to the load"),
                ("imposter_quality", "default", "far-away stand-in models"),
                ("texture_streaming_quality", "lower", "texture streaming")]),
    dict(id="popin", icon="🌳", label="Far things appear late", group="Look",
         desc="Distant buildings, trees or props show up only when you get close",
         fixes=[("draw_scale", "raise", "draw distance"), ("lod_scale|object_detail_distance", "raise", "detail distance"),
                ("grass_lod", "raise", "grass distance"), ("tree_quality", "raise", "tree detail"),
                ("imposter_quality", "raise", "far-away stand-in models"), ("small_cull_threshold", "default", "small-object culling")]),
    dict(id="glass", icon="🚘", label="Car windows flickering", group="Look",
         desc="Car glass shimmering, blinking or showing patches, mostly while moving",
         fixes=[("ssro_sample_count", "default", "screen-space reflection samples feed the reflections on glass; VODKA has fixed square patches in glass reflections on NVIDIA before"),
                ("frame_generation", "lower", "generated frames guess what's between real ones, and see-through, reflective glass is what they guess worst"),
                ("reflection_quality", "default", "reflection quality"),
                ("ray_reconstruction", "off", "Ray Reconstruction rebuilds reflections, and VODKA has fixed car-window artifacts from it before"),
                ("upscaler_sharpener", "default", "CAS sharpens bright glints so they sparkle; the default filter (RCAS) also calms them"),
                ("mirror_quality", "default", "mirror reflections"),
                ("bvh_quality", "default", "the ray-tracing scene detail"),
                ("shadow_alpha_tinted_shadows|shadow_alpha_shadow_quality", "default", "shadows of see-through surfaces"),
                ("taa", "default", "the game's own anti-aliasing")]),
    dict(id="reflections", icon="🪞", label="Reflections wrong or missing", group="Look",
         desc="Mirrors, glass or puddles show the wrong thing or nothing",
         fixes=[("reflection_quality", "default", "reflection quality"), ("mirror_quality", "default", "mirrors"),
                ("water_reflection_\\w+", "default", "water reflections"), ("ray_reconstruction", "off", "Ray Reconstruction re-draws reflections")]),
    dict(id="noise", icon="🌫️", label="Grainy or noisy shadows and lighting", group="Look",
         desc="Speckled, boiling or sandy-looking light and shadows",
         fixes=[("ray_reconstruction", "on", "Ray Reconstruction is the denoiser for ray-traced light"),
                ("upscaler_sharpener", "default", "RCAS (the default) also denoises; CAS doesn't"),
                ("upscaler_sharpening", "lower", "sharpening brings out noise"),
                ("rt_(directional|local)_shadows", "default", "ray-traced shadows")]),
    dict(id="water", icon="🌊", label="Water looks wrong", group="Look", desc="Foam, waves, edges or color look off",
         fixes=[("water_\\w+", "default", "water settings")]),
    dict(id="fog", icon="💨", label="Fog, smoke or explosions look wrong", group="Look",
         desc="Blocky fog, bright squares, odd-colored smoke",
         fixes=[("volumetrics_\\w+", "default", "fog and haze"), ("particle_quality", "default", "smoke, fire and explosions"),
                ("heat_haze", "default", "heat shimmer")]),
    dict(id="oversharp", icon="🔪", label="Over-sharpened or halos", group="Look",
         desc="Bright outlines around edges, crunchy look",
         fixes=[("upscaler_sharpening", "lower", "sharpening strength"), ("upscaler_sharpener", "default", "sharpening filter"),
                ("manual_mip_bias|texture_level_bias", "default", "texture sharpness bias")]),
    dict(id="dark", icon="🌑", label="Picture too dark or washed out", group="Look",
         desc="Crushed blacks, grey haze, colors off",
         fixes=[("gamma", "default", "gamma"), ("hdr", "default", "HDR"), ("vignette", "default", "vignette darkens the corners"),
                ("aim_vignette", "default", "aim vignette also changes exposure")]),
    dict(id="stutter", icon="🐢", label="Stutter or hitches", group="Performance",
         desc="Freezes for a moment, jerky camera, uneven frame pacing",
         fixes=[("max_tex_upgrades_per_frame|texture_upgrades_a_frame", "lower", "texture upgrades cause spikes while streaming"),
                ("draw_scale", "lower", "draw distance is heavy on the CPU"), ("crowd_density", "lower", "crowds"),
                ("traffic_density", "lower", "traffic"), ("lod_scale|object_detail_distance", "lower", "detail distance"),
                ("tex_lod_scale_\\w+|texture_distance_\\w+", "lower", "texture distances stream more data"),
                ("texture_streaming_quality", "default", "texture streaming")]),
    dict(id="lowfps", icon="📉", label="Low frame rate", group="Performance", desc="Under 30 fps, or slower than you'd like",
         fixes=[("upscaler_mode", "lower", "render resolution is the biggest lever"), ("ray_reconstruction", "off", "Ray Reconstruction"),
                ("global_illumination_quality", "lower", "global illumination"), ("reflection_quality", "lower", "reflections"),
                ("volumetrics_quality", "lower", "fog"), ("directional_shadow_quality", "lower", "sun shadows"),
                ("draw_scale", "lower", "draw distance")]),
    dict(id="lag", icon="🎮", label="Input lag", group="Performance", desc="Controls feel floaty or delayed",
         fixes=[("frame_generation", "lower", "frame generation adds latency"), ("reflex", "set:on", "Reflex cuts latency"),
                ("frame_rate", "raise", "a higher frame cap")]),
    dict(id="vram", icon="🧠", label="Out of video memory", group="Stability",
         desc="The tuner flagged a session as out of video memory, or you get big hitches, blurry textures or crashes after playing a while",
         fixes=[("texture_streaming_quality", "lower", "the texture streaming pool is the biggest single use of video memory"),
                ("tex_lod_scale_global|tex_lod_scale_hd|tex_lod_scale_objects", "lower",
                 "texture detail distance keeps sharp textures loaded far away; lowering it frees a lot with little visible loss"),
                ("hair_gpu_memory_budget", "lower", "hair simulation reserves its own block of video memory"),
                ("water_reflection_res_x|water_reflection_res_y", "lower", "high-resolution water reflections need large buffers"),
                ("ray_reconstruction", "off", "Ray Reconstruction keeps extra buffers in video memory"),
                ("reflection_quality", "lower", "reflections"),
                ("volumetrics_quality", "lower", "fog and volumetric lighting buffers"),
                ("texture_detail", "lower", "overall texture resolution: frees the most, but you'll see it"),
                ("upscaler_mode", "lower", "a lower render resolution shrinks every screen-sized buffer"),
                ("frame_generation", "lower", "frame generation keeps extra frames in video memory")]),
    dict(id="crash", icon="💥", label="Crashes or freezes", group="Stability", desc="Game closes, locks up or the screen goes black",
         fixes=[("@untested", "default", "untested settings are the likeliest crash causes"),
                ("async_compute_enabled", "default", "async compute had crash bugs before"),
                ("transfer_queues_enabled", "default", "transfer queues had crash bugs before"),
                ("map_msaa", "default", "map multisampling (extra graphics)"),
                ("max_tex_upgrades_per_frame|texture_upgrades_a_frame", "default", "fast texture upgrades (extra graphics)"),
                ("ray_reconstruction", "off", "Ray Reconstruction uses extra video memory")]),
]
# VODKA 0.7.2+: experimental opt-ins (off by default). When a player has turned one on, it's the first suspect.
_NR = ("neural_rendering", "default", "DLSS 5 Neural Rendering is experimental, redraws lighting and detail, and costs fps and video memory")
_FW = ("frame_warp", "default", "Frame Warp is an experimental camera prediction that can smear edges and leave trails")
for _s in SYMPTOMS:
    _first = ([_NR] if _s["id"] in ("lighting", "flicker", "ghosting", "smear", "artifacts", "oversharp", "noise", "trees",
                                    "glass", "reflections", "dark", "lowfps", "stutter", "crash", "vram") else []) + \
             ([_FW] if _s["id"] in ("ghosting", "smear", "hud", "artifacts", "lag") else [])
    _s["fixes"] = _first + _s["fixes"]
SYM_BY_ID = {s["id"]: s for s in SYMPTOMS}

def _step(key, schema_x, cur, up):
    lad = ladder(key)
    if lad:
        lv = level(key, cur)
        if lv is None:
            return None
        nl = lv + (1 if up else -1)
        return lad[nl] if 0 <= nl < len(lad) else None
    vals = [v for v in schema_x["values"] if v != "default"]       # e.g. frame_generation: off, 2x, 3x, 4x
    if cur not in vals:
        return None
    i = vals.index(cur) + (1 if up else -1)
    return vals[i] if 0 <= i < len(vals) else None

def fix_options(key, schema_x, cur, action, to):
    """Values the player can pick for a fix, in its direction, nearest first: "lower" and "raise" list every step
    that way; "default" lists the steps between where it is now and the default, then the default itself."""
    vals = [v for v in schema_x["values"] if v != "default"]
    lad = ladder(key) or (vals if cur in vals else None)
    if action not in ("lower", "raise", "default") or not lad:
        return [to]
    lv = level(key, cur) if ladder(key) else (vals.index(cur) if cur in vals else None)
    if lv is None:
        return [to]
    if action == "default":
        dv = level(key, "default") if ladder(key) else None
        if dv is None or dv == lv:
            return [to]
        step = -1 if dv < lv else 1
        opts = [lad[i] for i in range(lv + step, dv, step)] + ["default"]
    else:
        opts = lad[lv + 1:] if action == "raise" else list(reversed(lad[:lv]))
    opts = [o for o in opts if o == "default" or o in schema_x["values"]]
    if to not in opts:
        opts = [to] + opts
    return opts[:12] or [to]

def scale_base(vals):
    """VODKA's distance scales are a base amount times 1/4, 1/2, 3/4, 1, 1.5, 2 and 4: the 1x value is the game's own."""
    try:
        nums = [float(v) for v in vals]
    except ValueError:
        return None
    if len(nums) == 7 and nums[3] > 0 and all(abs(n / nums[3] - r) < 0.01 for n, r in
                                             zip(nums, (0.25, 0.5, 0.75, 1, 1.5, 2, 4))):
        return vals[3]
    return "1" if "1" in vals else None

def group_options(grp, schema, action):
    """Choices for a fix that moves several settings together: N steps lower each (stopping at each one's
    default), or all the way. Each choice carries the exact value for every setting in it."""
    if action not in ("lower", "default"):
        return None
    per = {}
    for k, (c, to) in grp.items():
        vals = [v for v in schema[k]["values"] if v != "default"]
        if c not in vals:
            per[k] = [to]
            continue
        i = vals.index(c)
        dflt = DEFAULT_IS.get(k) or DYN["defaults"].get(k)
        if dflt not in vals and action == "default":
            dflt = scale_base(vals)   # scale settings: never step below the game's own 1x amount
        floor = vals.index(dflt) if dflt in vals else 0
        steps = [vals[j] for j in range(i - 1, floor - 1, -1)] if i > floor else []
        if action == "default":
            steps = [v for v in steps if v != dflt] + ["default"]
        per[k] = steps or [to]
    most = max(len(v) for v in per.values())
    opts = []
    for n in range(1, min(most, 4)):
        g = {k: [grp[k][0], v[min(n, len(v)) - 1]] for k, v in per.items()}
        opts.append(dict(label=f"{n} step{'s' if n > 1 else ''} lower each", group=g))
    last = "game default" if action == "default" else "as low as they go"
    opts.append(dict(label=last, group={k: [grp[k][0], v[-1]] for k, v in per.items()}))
    # drop choices that change nothing new
    seen, out = set(), []
    for o in opts:
        sig = tuple(sorted((k, v[1]) for k, v in o["group"].items()))
        if sig not in seen:
            seen.add(sig)
            out.append(o)
    return out if len(out) > 1 else None

def bug_candidates(symptom, st, exclude, locked):
    schema = {x["key"]: x for x in st["schema"]}
    cur = st["values"]
    plays = [r for r in st.get("runs") or [] if r.get("kind") == "Play" and r.get("settings")]
    exclude = set(exclude) | set(((plays[-1]["settings"] or {}).get("env") or {}) if plays else {})   # the runner sets these itself
    # fixes already tried for this problem that didn't help (and the setting is still back where it was)
    ruled_out = set()
    for b in bugs_load():
        if b.get("symptom") == symptom.get("id") and b.get("status") in ("no_effect", "reverted"):
            pairs = fix_pairs(b)
            if all(cur.get(k, "default") == f for k, (f, t) in pairs.items()):
                ruled_out |= set(pairs)
    exclude = exclude | ruled_out
    if (st.get("gpu") or {}).get("vendor") in ("amd", "intel"):
        exclude = exclude | NVIDIA_ONLY
    recent = []
    for h in reversed(load_json(rfile("history.json"), [])[-12:]):
        for k in h.get("diff", {}):
            if k not in recent:
                recent.append(k)
    out = []
    for order, (pat, action, why) in enumerate(symptom["fixes"]):
        if pat.startswith("@group:"):
            _, rx, glabel = pat.split(":", 2)
            grp = {}
            for k in schema:
                if not re.fullmatch(rx, k) or k in exclude or k in locked:
                    continue
                c = cur.get(k, "default")
                to = "default" if action == "default" else _step(k, schema[k], c, action == "raise")
                if to and to != c and to in schema[k]["values"]:
                    grp[k] = [c, to]
            if len(grp) == 1:
                k, (c, to) = next(iter(grp.items()))
                out.append(dict(key=k, frm=c, to=to, why=why, label=schema[k].get("label", k),
                                recent=k in recent, order=order, options=fix_options(k, schema[k], c, action, to), suggested=to))
            elif grp:
                first = sorted(grp)[0]
                gopts = group_options(grp, schema, action)
                out.append(dict(key=first, group=grp, frm=f"{len(grp)} settings", to="game default" if action == "default" else "lower",
                                why=why, label=glabel, recent=any(k in recent for k in grp), order=order,
                                group_options=gopts, suggested="game default" if action == "default" else "lower"))
            continue
        if pat == "@untested":
            keys = [k for k in recent if schema.get(k, {}).get("section") == "untested"] + \
                   [k for k in schema if schema[k].get("section") == "untested" and k not in recent]
        else:
            keys = [k for k in schema if re.fullmatch(pat, k)]
        for k in keys:
            if k in exclude or k in locked:
                continue
            c = cur.get(k, "default")
            if action == "default":
                to = "default"
            elif action in ("on", "off"):
                to = action
            elif action.startswith("set:"):
                to = action[4:]
            else:
                to = _step(k, schema[k], c, action == "raise")
            if not to or to == c or to not in schema[k]["values"]:
                continue
            out.append(dict(key=k, frm=c, to=to, why=why, label=schema[k].get("label", k),
                            recent=k in recent, order=order, options=fix_options(k, schema[k], c, action, to), suggested=to))
    # known causes keep their order; within a group, settings changed lately come first
    out.sort(key=lambda x: (x["order"], 0 if x["recent"] else 1))
    return out

def bugs_load():
    return load_json(rfile("bugs.json"), [])

def bugs_save(items):
    save_json(rfile("bugs.json"), items[-200:])

def bugs_view(runs):
    items = bugs_load()
    plays = [r for r in runs if r.get("kind") == "Play" and r.get("start")]
    for b in items:
        if b["status"] == "testing":
            b["played_since"] = any(r["start"] > b["tried_at"] + 5 and (r.get("duration_s") or 0) >= 120 for r in plays)
    return items

def fix_pairs(b):
    """{key: (from, to)} for a fix: one setting, or a group changed together."""
    g = b.get("group")
    if g:
        return {k: (v[0], v[1]) for k, v in g.items()}
    return {b["key"]: (b.get("frm", "default"), b.get("to", "default"))}

def fixes_undone(values):
    """Fixes you confirmed in the Troubleshooter ("yes, fixed") that are no longer in place: the setting is back
    above (or, for on/off settings, back to) what caused the problem. Newest confirmation per setting wins."""
    newest = {}
    for b in bugs_load():
        if b.get("status") != "fixed":
            continue
        for k, (frm, to) in fix_pairs(b).items():
            if k not in newest or (b.get("answered_at") or 0) >= (newest[k][2].get("answered_at") or 0):
                newest[k] = (frm, to, b)
    out = []
    for k, (frm, to, b) in newest.items():
        now = (values or {}).get(k, "default")
        lt, ln = level(k, to), level(k, now)
        undone = (ln > lt) if (lt is not None and ln is not None) else (now != to and now == frm)
        if undone:
            out.append(dict(key=k, fixed=to, now=now, symptom=b.get("symptom"),
                            label=SYM_BY_ID.get(b.get("symptom"), {}).get("label", b.get("symptom"))))
    return out

def bugs_testing_keys():
    out = set()
    for b in bugs_load():
        if b["status"] == "testing":
            out |= set(fix_pairs(b))
    return out

# ---------------------------------------------------------------- privacy
# Nothing personal is stored in this program. On screen, your user folder shows as "~" and your Windows
# ------------------------------------------------------------------ runner updates: notes -> plain words + setting tips
import urllib.request, urllib.error

RELEASES_API = "https://api.github.com/repos/skuza-oss/vodka/releases?per_page=15"
RELEASES_PAGE = "https://github.com/skuza-oss/vodka/releases"

def _vt(v):
    try:
        return tuple(int(x) for x in str(v).lstrip("v").split("."))
    except Exception:
        return (0,)

def changelog_sections(text):
    """CHANGELOG.md -> {version: body}."""
    out, cur, buf = {}, None, []
    for line in (text or "").splitlines():
        m = re.match(r"^#{1,3}\s*\[?v?(\d+\.\d+\.\d+)\]?", line)
        if m:
            if cur:
                out[cur] = "\n".join(buf).strip()
            cur, buf = m.group(1), []
            continue
        if cur:
            buf.append(line)
    if cur:
        out[cur] = "\n".join(buf).strip()
    return out

def fetch_github_notes():
    """Public release notes. Sends nothing about you: a plain GET with a generic user agent."""
    req = urllib.request.Request(RELEASES_API, headers={"User-Agent": "SammichTuner", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=8) as resp:
        data = json.loads(resp.read().decode("utf-8", "replace"))
    out = {}
    for r in data if isinstance(data, list) else []:
        m = re.search(r"(\d+\.\d+\.\d+)", r.get("tag_name") or "")
        if m:
            out[m.group(1)] = dict(body=r.get("body") or "", date=(r.get("published_at") or "")[:10],
                                   title=r.get("name") or r.get("tag_name"), url=r.get("html_url") or RELEASES_PAGE)
    return out

# jargon -> everyday words (applied once per term, case-insensitive, whole words)
PLAIN = [
    (r"D3D12(?:\.X)?|DirectX ?12|DX12", "DirectX 12"), (r"VRAM", "video memory"), (r"OOM|out[- ]of[- ]memory", "running out of memory"),
    (r"PSOs?|pipeline state objects?", "shaders"), (r"pipeline cache|shader cache", "shader cache"), (r"TDR", "driver reset"),
    (r"device[- ]removed|device lost", "graphics driver crash"), (r"HLE", "emulation layer"), (r"swap ?chain", "display output"),
    (r"VRR", "G-Sync/FreeSync"), (r"MFG", "multi frame generation"), (r"FG", "frame generation"), (r"RR", "Ray Reconstruction"),
    (r"LODs?", "detail levels"), (r"mips?|mipmaps?", "texture detail levels"), (r"hitch(?:es|ing)?", "stutter"),
    (r"regression", "bug that crept in earlier"), (r"env(?:ironment)? var(?:iable)?s?", "launch options"),
    (r"borderless", "borderless window"), (r"tearing", "screen tearing"), (r"async(?:hronous)? compute", "async compute"),
    (r"texture streaming", "texture loading"), (r"G-?buffer", "render buffers"), (r"upscaler", "upscaler (DLSS/FSR/XeSS)"),
]
KIND_WORDS = [
    ("fixed", r"\b(fix(ed)?\b|fixes (a|an|the)\b|crash(es|ed)?|no longer|resolved|bug|broken|regression|freez|black screen|hang)"),
    ("perf", r"\b(faster|reduc(e|ed|es)|improv|perf(ormance)?|fps|frame ?rate|stutter|hitch|smooth|lower (cpu|gpu|memory)|less (cpu|memory|vram)|speed(s)? up|quicker|latency)"),
    ("removed", r"\b(removed?|dropped|deprecated|no longer (supported|used|needed))"),
    ("new", r"\b(add(s|ed)?|new (option|setting|mode|feature|toggle)|introduc|now supports|support for)"),
    ("changed", r"\b(default|now|changed?|renamed|replaced|tweak|adjust)"),
]
KIND_ORDER = ["fixed", "perf", "new", "changed", "removed", "other"]
KIND_LABEL = dict(fixed="Fixed", perf="Runs better", new="New", changed="Changed", removed="Removed", other="Good to know")
NATIVE_RX = re.compile(r"\b(now (on |off )?(by default|automatic(ally)?|handled|the default|default|built[- ]in|does this)|by default|"
                       r"handled (by|natively|automatically)|automatically|natively|no longer need(s|ed)?|auto[- ]?detect|picks? (it|this) (for you|itself))", re.I)
STABILITY_RX = re.compile(r"\b(crash|freez|hang|black screen|device (removed|lost)|tdr|corrupt|flicker|artifact|stab)", re.I)

def _clean_md(body):
    body = re.sub(r"```.*?```", "", body or "", flags=re.S)
    body = re.sub(r"<[^>]+>", "", body)
    lines, skip = [], False
    for line in body.splitlines():
        h = re.match(r"^\s*#{1,6}\s*(.*)", line)
        if h:
            skip = bool(re.search(r"checksum|sha-?256|verif|hash|download|how to install|credits?|thanks|contribut|acknowledg|development|sponsor", h.group(1), re.I))
        if not skip:
            lines.append(line)
    return "\n".join(lines)

def _strip_inline(s):
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"\((?:[^()]*?\b(?:[0-9a-f]{7,40}|#\d+|PR ?#?\d+|commit[^()]*)\b[^()]*?)\)", "", s, flags=re.I)
    s = re.sub(r"[*_]{1,3}([^*_]+)[*_]{1,3}", r"\1", s).replace("`", "")
    return re.sub(r"\s+", " ", s).strip(" -:;")

def plain_words(s):
    used = set()
    for rx, rep in PLAIN:
        def sub(m):
            if rep in used or rep.lower() in m.group(0).lower():
                return m.group(0)
            used.add(rep)
            return rep
        s = re.sub(r"(?<![\w-])(?:" + rx + r")(?![\w-])", sub, s, count=1, flags=re.I)
    m = re.match(r"^(.{60,220}?[.!?])\s", s + " ")
    if len(s) > 240 and m:
        s = m.group(1)
    elif len(s) > 260:
        s = s[:250].rsplit(" ", 1)[0] + "…"
    return s[:1].upper() + s[1:]

def parse_notes(body, version):
    items, section, parent = [], "", None
    for line in _clean_md(body).splitlines():
        h = re.match(r"^\s*#{1,6}\s*(.*)", line)
        if h:
            section = _strip_inline(h.group(1))
            continue
        b = re.match(r"^(\s*)(?:[-*+]|\d+[.)])\s+(.*)", line)
        if b:
            txt = _strip_inline(b.group(2))
            if not txt or len(txt) < 4 or (len(re.findall(r"#\d+", txt)) >= 3 and len(re.findall(r"[A-Za-z]{3,}", re.sub(r"#\d+", "", txt))) < 8):
                continue
            sub = len(b.group(1).replace("\t", "    ")) >= 2 and parent is not None
            it = dict(version=version, section=section, raw=txt, sub=sub)
            if not sub:
                parent = it
            items.append(it)
            continue
        t = _strip_inline(line)
        if t and not line.startswith(">") and len(t) > 30 and not items and not re.search(r"\|", line):
            items.append(dict(version=version, section="Summary", raw=t, sub=False, intro=True))
    for it in items:
        hay = (it["section"] + " " + it["raw"])
        sec = it["section"].lower()
        kind = "fixed" if "fix" in sec else "new" if "new" in sec else None
        if not kind and re.match(r"(choose|adjust|use|pick|select|set|resize|manage|hold|control|start)\b", it["raw"], re.I):
            kind = "new"
        if not kind or kind == "new":
            for k, rx in KIND_WORDS:
                if re.search(rx, it["raw"], re.I):
                    kind = k if not (kind == "new" and k in ("changed",)) else kind
                    break
        it["kind"] = "other" if it.get("intro") else (kind or "other")
        it["plain"] = plain_words(it["raw"])
        it["stability"] = bool(STABILITY_RX.search(hay))
        it["native"] = bool(NATIVE_RX.search(it["raw"]))
    return items

def _aliases(schema, launcher):
    out = {}
    generic = {"quality", "shadows", "default", "options", "settings", "render", "mode", "scale", "resolution", "frame rate"}
    for x in schema:
        k = x["key"]
        lab = (x.get("label") or "").lower()
        names = {k.lower(), k.replace("_", " ").lower(), lab}
        for n in list(names):   # "texture streaming quality" -> "texture streaming"
            stem = re.sub(r"\s+(quality|level|mode|amount|setting)$", "", n)
            if stem != n and (" " in stem or len(stem) >= 8):
                names.add(stem)
        out[k] = sorted(n for n in names if len(n) >= 5 and n not in generic)
    for k in (launcher or {}):
        sp = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", k).lower()
        if len(k) >= 5:
            out["launcher:" + k] = sorted({k.lower(), sp} - generic)
    return out

def _mentions(text, aliases):
    """[(key, the sentence that names it)]"""
    found = []
    for sent in re.split(r"(?<=[.!?])\s+", text):
        t = sent.lower()
        for k, names in aliases.items():
            if k not in [f[0] for f in found] and any(re.search(r"(?<![a-z0-9_])" + re.escape(n) + r"(?![a-z0-9_])", t) for n in names):
                found.append((k, sent))
    return found

def _upath():
    return rfile("updates.json")

def _env_of(run):
    return sorted(((run.get("settings") or {}).get("env") or {}).keys())

def updates_track(version, schema, runs):
    """Remembers the version seen; flags an update when it changes."""
    u = load_json(_upath(), {})
    keys = sorted(x["key"] for x in schema)
    plays = [r for r in runs if r.get("kind") == "Play" and r.get("start") and r.get("settings")]
    if version and u.get("seen_version") != version:
        if u.get("seen_version"):
            at = u.get("last_check") or time.time()       # last moment the old version was known to be current
            before = [r for r in plays if r["start"] <= at]
            u["update"] = dict(frm=u["seen_version"], to=version, at=at, keys_before=u.get("schema_keys") or [],
                               env_before=_env_of(before[-1]) if before else u.get("env_keys"), keys_after=None, env_after=None)
            u["read"] = False
        u["seen_version"] = version
    upd = u.get("update")
    if upd and upd.get("to") == version:
        after = [r for r in plays if r["start"] > upd["at"]]
        if after:   # the runner rewrites settings.ini and logs its own picks on the first launch
            if upd.get("env_after") is None:
                upd["env_after"] = _env_of(after[0])
            if upd.get("keys_after") is None and keys:
                upd["keys_after"] = keys
    if keys:
        u["schema_keys"] = keys
    if plays:
        u["env_keys"] = _env_of(plays[-1])
    u["last_check"] = time.time()
    save_json(_upath(), u)
    return u

def updates_view(version, vdir, schema, values, launcher, runs):
    u = updates_track(version, schema, runs)
    local = changelog_sections(read_text(os.path.join(vdir, "CHANGELOG.md")) if vdir else "")
    online = u.get("online") or {}
    upd = u.get("update") if (u.get("update") or {}).get("to") == version else None
    frm = upd["frm"] if upd else None
    # versions to explain: everything after the old one up to the current one (skipped updates included)
    want = sorted({v for v in list(local) + list(online) if _vt(v) <= _vt(version or "0") and (frm is None and v == version or frm and _vt(v) > _vt(frm))},
                  key=_vt, reverse=True) if version else []
    if version and version not in want:
        want.insert(0, version)
    notes, raws, src = [], [], set()
    for v in want:
        body, where = (local.get(v), "changelog") if local.get(v) else ((online.get(v) or {}).get("body"), "github")
        if not body:
            continue
        src.add(where)
        raws.append(dict(version=v, body=body, source=where, date=(online.get(v) or {}).get("date"),
                         url=(online.get(v) or {}).get("url") or RELEASES_PAGE))
        notes += parse_notes(body, v)
    missing = [v for v in want if not local.get(v) and not online.get(v)]
    tips = update_tips(notes, schema, values, launcher, upd, u)
    groups = [dict(kind=k, label=KIND_LABEL[k], items=[n for n in notes if n["kind"] == k]) for k in KIND_ORDER]
    groups = [g for g in groups if g["items"]]
    head = ", ".join(f"{len(g['items'])} {g['label'].lower()}" for g in groups if g["kind"] != "other" and not g["items"][0].get("intro"))
    return dict(version=version, update=dict(frm=upd["frm"], to=upd["to"], at=upd["at"]) if upd else None,
                unread=bool(upd) and not u.get("read", False), versions=want, missing=missing,
                sources=sorted(src), groups=groups, raw=raws, tips=tips, headline=head,
                online_allowed=prefs().get("online_notes", True), last_fetch=u.get("last_fetch"),
                fetch_error=u.get("fetch_error"), page=RELEASES_PAGE)

def update_tips(notes, schema, values, launcher, upd, u):
    """Settings worth a look because of what the update says or what the runner now does on its own."""
    sk = {x["key"]: x for x in schema}
    aliases = _aliases(schema, launcher)
    mem = load_json(rfile("auto.json"), {})
    mkeys = mem.get("keys") or {}
    bug_items = [b for b in bugs_load() if b.get("status") in ("fixed", "helped", "testing")]
    dismissed = set(u.get("dismissed") or [])
    tips, seen = [], set()

    def add(tid, key, kind, text, action=None, value=None, src=None):
        if tid in dismissed or tid in seen:
            return
        seen.add(tid)
        lab = (sk.get(key) or {}).get("label") or key.replace("launcher:", "")
        tips.append(dict(id=tid, key=key, label=lab, kind=kind, text=text, action=action, value=value, src=src,
                         current=values.get(key, "default") if key in sk else (launcher or {}).get(key.replace("launcher:", ""))))
    for n in notes:
        for k, sent in _mentions(n["raw"], aliases):
            cur = values.get(k, "default")
            src = f"v{n['version']}: {plain_words(sent)}"
            native = bool(NATIVE_RX.search(sent))
            removed = bool(re.search(KIND_WORDS[2][1], sent, re.I))
            renamed = bool(re.search(r"\b(renamed|default|replaced|changed|now (uses|means))\b", sent, re.I))
            if k.startswith("launcher:"):
                lv = (launcher or {}).get(k.split(":", 1)[1])
                if lv in (False, None, "", "off") and not removed:
                    continue   # you don't use it
                if native or removed or renamed:
                    add(f"{n['version']}:{k}", k, "info", "This launcher option changed in the update. Check it in VODKA's launcher.", src=src)
                continue
            if removed:
                if cur != "default":
                    add(f"{n['version']}:{k}:rm", k, "native", f"The update removed or retired this. Your value ({cur}) probably does nothing now.", "set", "default", src)
            elif native:
                if cur != "default":
                    add(f"{n['version']}:{k}:nat", k, "native", f"The runner now picks this on its own. Your manual value ({cur}) can override or fight it; going back to default lets the runner decide.", "set", "default", src)
            elif n["kind"] in ("fixed", "perf"):
                ks = mkeys.get(k) or {}
                if ks.get("ceiling") is not None or ks.get("bad"):
                    why = ", ".join(sorted({b.get("reason", "?") for b in ks.get("bad") or []}))
                    add(f"{n['version']}:{k}:retry", k, "retry",
                        f"Auto capped this at {ks.get('ceiling') or 'a lower value'}{' after a ' + why if why else ' earlier'}. The update says this area was "
                        f"{'fixed' if n['kind'] == 'fixed' else 'improved'}, so it may be worth trying higher again.", "retry", None, src)
                for b in bug_items:
                    if b["key"] == k and cur == b["to"] and n["kind"] == "fixed":
                        add(f"{n['version']}:{k}:bug:{b['id']}", k, "bug",
                            f"You changed this from {b['frm']} to {b['to']} to work around a problem. The update says it fixed something here, "
                            f"so you may be able to go back to {b['frm']}.", "set", b["frm"], src)
            elif renamed:
                add(f"{n['version']}:{k}:info", k, "info", "The update changed how this setting works or what its options are called. Worth a quick look.", src=src)
    if upd:
        before, after = set(upd.get("env_before") or []), set(upd.get("env_after") or [])
        if upd.get("env_after") is not None:
            for k in sorted(after - before):
                if k in sk:
                    add(f"{upd['to']}:{k}:env", k, "native", "Since this update the runner sets this itself (the log lists it as fixed by the environment), "
                        "so your value in the tuner is ignored. Setting it back to default keeps things tidy.",
                        "set" if values.get(k, "default") != "default" else None, "default", "seen in the launcher log")
        kb, ka = set(upd.get("keys_before") or []), set(upd.get("keys_after") or [])
        if kb and ka:
            for k in sorted(ka - kb):
                add(f"{upd['to']}:{k}:new", k, "new", "New setting in this version. It starts at default; Auto includes it next time.", src="new in settings.ini")
            for k in sorted(kb - ka):
                add(f"{upd['to']}:{k}:gone", k, "info", "This setting is gone in this version.", src="missing from settings.ini")
    order = dict(bug=0, retry=1, native=2, new=3, info=4)
    tips.sort(key=lambda t: order.get(t["kind"], 9))
    return tips

def updates_fetch():
    u = load_json(_upath(), {})
    try:
        got = fetch_github_notes()
        u["online"] = {**(u.get("online") or {}), **got}
        u["fetch_error"] = None
    except Exception as e:
        u["fetch_error"] = f"{type(e).__name__}: {str(e)[:120]}"
    u["last_fetch"] = time.time()
    save_json(_upath(), u)
    return u.get("fetch_error")

def updates_apply_tip(tip):
    st = TUNER.state()
    if tip["action"] == "set":
        return TUNER.save(st["settings_path"], {tip["key"]: tip["value"]}, st["settings_mtime"])
    if tip["action"] == "retry":
        mem = AUTO.load()
        ks = (mem.get("keys") or {}).get(tip["key"])
        if ks:
            ks["ceiling"] = None
            ks["bad"] = []
            mem.setdefault("steps", []).append(dict(time=time.time(), verdict="update", mode=mem.get("mode", "climb"),
                                                    changes={}, note=f"cap lifted for {tip['key']} after a runner update"))
            save_json(AUTO.path, mem)
        return dict(ok=True)
    return dict(ok=False, error="nothing to do")


# ------------------------------------------------------------------ tuner updates from the publisher's GitHub
# Filled in when the publisher builds a release ("Publish this version"). Empty = no update checks.
UPDATE_REPO = "SammichVendor/sammich-tuner"
UPDATE_KEY = "543c787d95e2612af23b56f0403fe2e771e6ff8124f90bf02ba8f7ac1233464a"

# Ed25519 (RFC 8032), plain Python: lets friends' copies check that an update really came from the publisher.
_EP = 2 ** 255 - 19
_EL = 2 ** 252 + 27742317777372353535851937790883648493
def _einv(x):
    return pow(x, _EP - 2, _EP)
_ED = -121665 * _einv(121666) % _EP
_EI = pow(2, (_EP - 1) // 4, _EP)

def _erecover(y, sign):
    if y >= _EP:
        return None
    x2 = (y * y - 1) * _einv(_ED * y * y + 1) % _EP
    if x2 == 0:
        return None if sign else 0
    x = pow(x2, (_EP + 3) // 8, _EP)
    if (x * x - x2) % _EP != 0:
        x = x * _EI % _EP
    if (x * x - x2) % _EP != 0:
        return None
    if (x & 1) != sign:
        x = _EP - x
    return x

_EBy = 4 * _einv(5) % _EP
_EBx = _erecover(_EBy, 0)
_EB = (_EBx, _EBy, 1, _EBx * _EBy % _EP)

def _eadd(p, q):
    x1, y1, z1, t1 = p
    x2, y2, z2, t2 = q
    a = (y1 - x1) * (y2 - x2) % _EP
    b = (y1 + x1) * (y2 + x2) % _EP
    c = t1 * 2 * _ED * t2 % _EP
    d = z1 * 2 * z2 % _EP
    e, f, g, h = b - a, d - c, d + c, b + a
    return (e * f % _EP, g * h % _EP, f * g % _EP, e * h % _EP)

def _emul(s, p):
    q = (0, 1, 1, 0)
    while s > 0:
        if s & 1:
            q = _eadd(q, p)
        p = _eadd(p, p)
        s >>= 1
    return q

def _eenc(p):
    x, y, z, _t = p
    zi = _einv(z)
    x, y = x * zi % _EP, y * zi % _EP
    return (y | ((x & 1) << 255)).to_bytes(32, "little")

def _edec(b):
    if len(b) != 32:
        return None
    y = int.from_bytes(b, "little")
    sign = y >> 255
    y &= (1 << 255) - 1
    x = _erecover(y, sign)
    if x is None:
        return None
    return (x, y, 1, x * y % _EP)

def _eexpand(seed):
    h = hashlib.sha512(seed).digest()
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= 1 << 254
    return a, h[32:]

def ed25519_public(seed):
    a, _ = _eexpand(seed)
    return _eenc(_emul(a, _EB))

def ed25519_sign(seed, msg):
    a, prefix = _eexpand(seed)
    pub = _eenc(_emul(a, _EB))
    r = int.from_bytes(hashlib.sha512(prefix + msg).digest(), "little") % _EL
    rb = _eenc(_emul(r, _EB))
    h = int.from_bytes(hashlib.sha512(rb + pub + msg).digest(), "little") % _EL
    s = (r + h * a) % _EL
    return rb + s.to_bytes(32, "little")

def ed25519_verify(pub, msg, sig):
    if len(sig) != 64:
        return False
    A, R = _edec(pub), _edec(sig[:32])
    if A is None or R is None:
        return False
    s = int.from_bytes(sig[32:], "little")
    if s >= _EL:
        return False
    h = int.from_bytes(hashlib.sha512(sig[:32] + pub + msg).digest(), "little") % _EL
    return _eenc(_emul(s, _EB)) == _eenc(_eadd(R, _emul(h, A)))

def _manifest_bytes(m):
    return json.dumps({k: v for k, v in m.items() if k != "sig"}, sort_keys=True, separators=(",", ":")).encode()

def _vt3(v):
    try:
        return tuple(int(x) for x in str(v).split("."))
    except Exception:
        return (0,)

REPO_RX = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})/[A-Za-z0-9._-]{1,100}$")

# ---- publisher side (only on the PC that holds the key)
def publisher_path():
    return os.path.join(TUNER_DIR, "publisher.json")

def publisher_state():
    p = load_json(publisher_path(), {})
    return dict(ready=bool(p.get("key")), repo=p.get("repo"), last=p.get("last_published"),
                fingerprint=(p.get("pub") or "")[:16], has_token=bool(p.get("token")))

def publisher_setup(repo):
    if not REPO_RX.match(repo or ""):
        return dict(ok=False, error="Use the form name/repository, for example sammich-maker/sammich-tuner.")
    p = load_json(publisher_path(), {})
    if not p.get("key"):
        seed = os.urandom(32)
        p["key"], p["pub"] = seed.hex(), ed25519_public(seed).hex()
    p["repo"] = repo
    save_json(publisher_path(), p)
    return dict(ok=True, **publisher_state())

def own_source_path():
    return os.path.abspath(sys.argv[0])

def publish_build(notes, open_pages=True):
    p = load_json(publisher_path(), {})
    if not p.get("key") or not p.get("repo"):
        return dict(ok=False, error="Set up publishing first.")
    src = read_text(own_source_path())
    if not src or "UPDATE_REPO = " not in src:
        return dict(ok=False, error="Couldn't read the tuner's own file.")
    src = re.sub(r'^UPDATE_REPO = "[^"\r\n]*"', f'UPDATE_REPO = "{p["repo"]}"', src, count=1, flags=re.M)
    src = re.sub(r'^UPDATE_KEY = "[^"\r\n]*"', f'UPDATE_KEY = "{p["pub"]}"', src, count=1, flags=re.M)
    data = src.encode("utf-8")
    m = dict(app="Sammich Tuner", version=APP_VERSION, sha256=hashlib.sha256(data).hexdigest(), size=len(data),
             notes=[str(n)[:300] for n in (notes or [])][:30], published=int(time.time()))
    m["sig"] = ed25519_sign(bytes.fromhex(p["key"]), _manifest_bytes(m)).hex()
    out = os.path.join(os.path.dirname(own_source_path()), "release")
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        if f in ("sammich_tuner.py", "manifest.json"):
            os.remove(os.path.join(out, f))
    with open(os.path.join(out, "sammich_tuner.py"), "wb") as f:
        f.write(data)
    save_json(os.path.join(out, "manifest.json"), m)
    p["last_published"] = APP_VERSION
    save_json(publisher_path(), p)
    if not open_pages:
        return dict(ok=True, folder=out, version=APP_VERSION, repo=p["repo"])
    if IS_WIN:
        try:
            os.startfile(out)
        except Exception:
            pass
    webbrowser.open(f"https://github.com/{p['repo']}/releases/new?tag=v{APP_VERSION}&title=Sammich%20Tuner%20{APP_VERSION}")
    return dict(ok=True, folder=out, version=APP_VERSION, repo=p["repo"])


# ---- one-click publishing straight to GitHub (publisher's own token, kept next to the signing key)
FALLBACK_BAT = (b'@echo off\r\ncd /d "%~dp0"\r\nrem Opens Sammich Tuner in its own window (no console). Use --browser for a normal browser tab.\r\n'
                b'where pyw >nul 2>nul\r\nif %errorlevel%==0 (\r\n  start "" pyw -3 sammich_tuner.py %*\r\n  exit /b 0\r\n)\r\n'
                b'where pythonw >nul 2>nul\r\nif %errorlevel%==0 (\r\n  start "" pythonw sammich_tuner.py %*\r\n  exit /b 0\r\n)\r\n'
                b'where py >nul 2>nul\r\nif %errorlevel%==0 (\r\n  py -3 sammich_tuner.py %*\r\n  exit /b 0\r\n)\r\n'
                b'echo Python 3 was not found. Install it with:  winget install Python.Python.3.13\r\npause\r\n')

def starter_bat():
    bat_path = os.path.join(os.path.dirname(own_source_path()), "Start Sammich Tuner.bat")
    try:
        with open(bat_path, "rb") as f:
            b = f.read()
        if b"sammich_tuner.py" in b and len(b) < 4000:
            return b
    except Exception:
        pass
    return FALLBACK_BAT

def release_zip(py_bytes):
    import io, zipfile
    bat = starter_bat()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("Sammich Tuner/sammich_tuner.py", py_bytes)
        z.writestr("Sammich Tuner/Start Sammich Tuner.bat", bat)
    return buf.getvalue()

def _gh_api(method, url, token, data=None, ctype="application/json"):
    body = None if data is None else (data if isinstance(data, bytes) else json.dumps(data).encode())
    req = urllib.request.Request(url, data=body, method=method, headers={
        "User-Agent": "SammichTuner", "Accept": "application/vnd.github+json", "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28", **({"Content-Type": ctype} if body is not None else {})})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except Exception:
            return e.code, {}

def publisher_token(token):
    p = load_json(publisher_path(), {})
    if not p.get("repo"):
        return dict(ok=False, error="Set up publishing first.")
    token = (token or "").strip()
    if token and not re.match(r"^(github_pat_|ghp_)[A-Za-z0-9_]{20,}$", token):
        return dict(ok=False, error="That doesn't look like a GitHub token (they start with github_pat_).")
    if token:
        st, j = _gh_api("GET", f"https://api.github.com/repos/{p['repo']}", token)
        if st != 200:
            return dict(ok=False, error=f"GitHub didn't accept the token for {p['repo']} ({st}). Check it has access to this repository.")
        if not (j.get("permissions") or {}).get("push"):
            return dict(ok=False, error="The token can read the repository but can't publish. Give it Contents: Read and write.")
        p["token"] = token
    else:
        p.pop("token", None)
    save_json(publisher_path(), p)
    return dict(ok=True, **publisher_state())

def release_body(notes, last=None):
    """Group 'Added: …' / 'Changed: …' / 'Fixed: …' lines under headings for the GitHub release page."""
    groups, other = {"Added": [], "Changed": [], "Fixed": []}, []
    for n in notes or []:
        m = re.match(r"\s*(added|new|changed|improved|fixed)\s*:\s*(.+)", str(n), re.I)
        if m:
            k = m.group(1).lower()
            groups["Added" if k in ("added", "new") else "Changed" if k in ("changed", "improved") else "Fixed"].append(m.group(2))
        elif str(n).strip():
            other.append(str(n).strip())
    out = [f"Changes since v{last}:" if last and last != APP_VERSION else "Changes in this version:"]
    for k, items in groups.items():
        if items:
            out.append(f"\n### {k}\n" + "\n".join(f"- {i}" for i in items))
    if other:
        out.append("\n### Other\n" + "\n".join(f"- {i}" for i in other))
    if len(out) == 1:
        out.append("- Small fixes and improvements.")
    return "## What's new\n" + "\n".join(out)

REPO_FILES_B64 = "eyJSRUFETUUubWQiOiAiPGRpdiBhbGlnbj1cImNlbnRlclwiPlxuXG4jIFx1ZDgzZVx1ZGQ2YSBTYW1taWNoIFR1bmVyXG5cbioqQSBncmFwaGljcyB0dW5pbmcgY29tcGFuaW9uIGZvciB0aGUgVk9ES0EgYW5kIExhcnAgTW9yZSBCZXR0ZXIgR1RBIFZJIHJ1bm5lcnMgb24gV2luZG93cyoqXG5cbiFbUGxhdGZvcm1dKGh0dHBzOi8vaW1nLnNoaWVsZHMuaW8vYmFkZ2UvcGxhdGZvcm0tV2luZG93cyUyMDEwJTIwJTdDJTIwMTEtMDA3OEQ2KVxuIVtQeXRob25dKGh0dHBzOi8vaW1nLnNoaWVsZHMuaW8vYmFkZ2UvcHl0aG9uLTMuMTAlMkItMzc3NkFCKVxuIVtWT0RLQV0oaHR0cHM6Ly9pbWcuc2hpZWxkcy5pby9iYWRnZS9WT0RLQS0wLjkuMi04QTJCRTIpXG4hW1N0YXR1c10oaHR0cHM6Ly9pbWcuc2hpZWxkcy5pby9iYWRnZS9zdGF0dXMtd29yayUyMGluJTIwcHJvZ3Jlc3Mtb3JhbmdlKVxuIVtVcGRhdGVzXShodHRwczovL2ltZy5zaGllbGRzLmlvL2JhZGdlL3VwZGF0ZXMtc2lnbmVkLXN1Y2Nlc3MpXG5cblsqKlx1MmIwNyBEb3dubG9hZCB0aGUgbGF0ZXN0IHZlcnNpb24qKl0oaHR0cHM6Ly9naXRodWIuY29tL1NhbW1pY2hWZW5kb3Ivc2FtbWljaC10dW5lci9yZWxlYXNlcy9sYXRlc3QvZG93bmxvYWQvU2FtbWljaC1UdW5lci56aXApIFx1MDBiNyBbUmVsZWFzZSBub3Rlc10oaHR0cHM6Ly9naXRodWIuY29tL1NhbW1pY2hWZW5kb3Ivc2FtbWljaC10dW5lci9yZWxlYXNlcykgXHUwMGI3IFtSZXBvcnQgYW4gaXNzdWVdKGh0dHBzOi8vZ2l0aHViLmNvbS9TYW1taWNoVmVuZG9yL3NhbW1pY2gtdHVuZXIvaXNzdWVzKVxuXG48L2Rpdj5cblxuLS0tXG5cbj4gWyFOT1RFXVxuPiAqKlNhbW1pY2ggVHVuZXIgaXMgYSB3b3JrIGluIHByb2dyZXNzLioqIFRoZSBydW5uZXJzIGl0IHN1cHBvcnRzIGNoYW5nZSBvZnRlbiwgYW5kIGV2ZXJ5IFBDIGlzIGRpZmZlcmVudC4gVGhlIHR1bmVyIGdldHMgbW9zdCBzZXR1cHMgdG8gYSBnb29kIHBsYWNlIG9uIGl0cyBvd24sIGJ1dCBleHBlY3QgdG8gbWFrZSBhbiBvY2Nhc2lvbmFsIG1hbnVhbCBhZGp1c3RtZW50LCBlc3BlY2lhbGx5IHJpZ2h0IGFmdGVyIGEgcnVubmVyIHVwZGF0ZS4gRmVlZGJhY2sgYW5kIGJ1ZyByZXBvcnRzIGFyZSB3ZWxjb21lLlxuXG4jIyBXaGF0IGl0IGRvZXNcblxuVk9ES0EncyBsYXVuY2hlciBwaWNrcyBnb29kIHN0YXJ0aW5nIHNldHRpbmdzLiBTYW1taWNoIFR1bmVyIGlzIGZvciB3aGF0IGNvbWVzIGFmdGVyOiB3aGVuIHRoZSBnYW1lIHN0dXR0ZXJzLCBjcmFzaGVzIG9yIGxvb2tzIHdyb25nLCBhbmQgeW91IHdhbnQgdG8ga25vdyB3aGljaCBzZXR0aW5nIGlzIHRvIGJsYW1lLlxuXG5JdCByZWFkcyB5b3VyIGhhcmR3YXJlLCBWT0RLQSdzIHNldHRpbmdzIGZpbGUgYW5kIFZPREtBJ3Mgb3duIHNlc3Npb24gbG9ncy4gSXQgZXhwbGFpbnMgd2hhdCBlYWNoIHNldHRpbmcgZG9lcyBhbmQgd2hhdCBpdCBjYW4gYnJlYWssIGp1ZGdlcyBob3cgeW91ciBzZXNzaW9ucyBhY3R1YWxseSByYW4sIHN1Z2dlc3RzIGZpeGVzIG9uZSBjaGFuZ2UgYXQgYSB0aW1lLCBhbmQga2VlcHMgYSB3YXkgYmFjayB0byBhIHNldHVwIHRoYXQgd29ya2VkLlxuXG4jIyBGZWF0dXJlc1xuXG4jIyMgVHVuaW5nXG4tICoqRXZlcnkgc2V0dGluZywgZXhwbGFpbmVkOioqIGFsbCBvZiBWT0RLQSdzIHNldHRpbmdzLCBpbmNsdWRpbmcgdGhlIHVudGVzdGVkIG9uZXMgaXRzIGxhdW5jaGVyIGRvZXNuJ3Qgc2hvdywgd2l0aCBwbGFpbi1sYW5ndWFnZSBkZXNjcmlwdGlvbnMsIHdoZW4gZWFjaCBjaGFuZ2UgdGFrZXMgZWZmZWN0LCBhbmQgd2FybmluZ3MgZm9yIHZhbHVlcyB0aGF0IGNyYXNoLCBsb29rIHdyb25nLCBuZWVkIGEgbWlzc2luZyBkb3dubG9hZCBvciBkbyBub3RoaW5nIG9uIHlvdXIgY2FyZC5cbi0gKipBdXRvIHByZXNldDoqKiBzY2FucyB5b3VyIEdQVSwgQ1BVIGFuZCBSQU0sIHRoZW4gdHVuZXMgb3ZlciBhIGZldyBwbGF5IHNlc3Npb25zLiAqQ2xpbWIgdXAqIHJhaXNlcyBxdWFsaXR5IG9uZSBzdGVwIGF0IGEgdGltZTsgKlN0YXJ0IGF0IG1heCogYmVnaW5zIGhpZ2ggYW5kIGJhY2tzIG9mZiB3aGF0ZXZlciBjYXVzZXMgdHJvdWJsZS4gU2V0dGluZ3MgeW91IG1hcmsgKmtlZXAgYXMgaXMqIGFyZSBuZXZlciB0b3VjaGVkLlxuLSAqKkxlYXJucyBmcm9tIHlvdXIgc2Vzc2lvbnM6KioganVkZ2VzIGVhY2ggc2Vzc2lvbiBmcm9tIFZPREtBJ3MgbG9ncyAoZnJhbWUgcmF0ZSwgdmlkZW8gbWVtb3J5LCBzeXN0ZW0gUkFNLCBzdHV0dGVyLCBjcmFzaGVzKSBhbmQgdGVsbHMgQ1BVLXNpZGUgc3R1dHRlciBmcm9tIEdQVS1zaWRlIHN0dXR0ZXIsIHNvIGl0IGxvd2VycyB0aGUgcmlnaHQgc2V0dGluZ3MuXG4tICoqXHVkODNjXHVkZmFmIEZyYW1lIHJhdGUgdGFyZ2V0OioqIHBpY2sgdGhlIHJlYWwgZnBzIHlvdSB3YW50LiBBdXRvIHR1bmVzIHRvd2FyZCBpdCAoaW5jbHVkaW5nIHRoZSBmcmFtZSByYXRlIGNhcCBpdCBuZWVkcyksIGFuZCB0aGUgVHVuZSB0YWIgbGlzdHMgdGhlIGNoYW5nZXMgbW9zdCBsaWtlbHkgdG8gZ2V0IHlvdSB0aGVyZSwgYmlnZ2VzdCBmaXJzdCwgd2l0aCBvbmUtY2xpY2sgYXBwbHkuXG4tICoqRExTUyBtb2RlIGFuZCBmcmFtZSBnZW46KiogcGljayB5b3VyIG93biBtb2RlIChOYXRpdmUsIFF1YWxpdHkgYW5kIHNvIG9uKSBhbmQgbXVsdGlwbGllciBpbiB0aGUgdG9vbGJhciwgYW5kIGV2ZXJ5dGhpbmcgZWxzZSBpcyB0dW5lZCBhcm91bmQgaXQuXG4tICoqXHVkODNkXHVkY2JlIFNhdmVzKio6IGZpbmQgZWFjaCBsYXVuY2hlcidzIHNhdmUgZm9sZGVyLCBhbmQgY29weSB5b3VyIHByb2dyZXNzIGJldHdlZW4gbGF1bmNoZXJzIHdpdGggYm90aCBzaWRlcyBiYWNrZWQgdXAgZmlyc3QgYW5kIG9uZS1jbGljayB1bmRvLlxuLSAqKlZpZGVvIG1lbW9yeSBlc3RpbWF0ZToqKiB1c2VzIFZPREtBJ3Mgb3duIG1vZGVsLCB0aGUgc2FtZSBvbmUgaXRzIGxhdW5jaGVyIHNob3dzLCB1cGRhdGVkIGxpdmUgYXMgeW91IGNoYW5nZSBzZXR0aW5ncy4gTmV4dCB0byBpdCBpcyB3aGF0IHlvdXIgbGFzdCBzZXNzaW9uIHJlYWxseSB1c2VkLCBiZWNhdXNlIHRoZSBtZWFzdXJlbWVudCBiZWF0cyBhbnkgZXN0aW1hdGUuXG4tICoqU3RhYmxlIHNuYXBzaG90czoqKiByZW1lbWJlcnMgc2V0dXBzIHRoYXQgcmFuIHdlbGwgYW5kIHJlc3RvcmVzIG9uZSBpbiBhIGNsaWNrLlxuXG4jIyMgRml4aW5nIHByb2JsZW1zXG4tICoqXHVkODNlXHVkZTdhIFRyb3VibGVzaG9vdGVyOioqIHBpY2sgd2hhdCB5b3Ugc2F3LCBzdWNoIGFzIGJsb2NreSBzaGFkb3dzLCBzaGltbWVyaW5nIHRyZWVzLCBmbGlja2VyaW5nIGNhciB3aW5kb3dzLCBnaG9zdGluZywgcG9wLWluLCBvdXQgb2YgdmlkZW8gbWVtb3J5LCBzdHV0dGVyIG9yIGNyYXNoZXMuIFRoZSB0dW5lciBzdWdnZXN0cyB0aGUgbW9zdCBsaWtlbHkgc2V0dGluZyB0byBjaGFuZ2U7IGNob29zZSBob3cgZmFyIHRvIGxvd2VyIGl0LiBBZnRlciB5b3VyIG5leHQgc2Vzc2lvbiBpdCBhc2tzIHdoZXRoZXIgaXQgaGVscGVkLCBrZWVwcyB3aGF0IHdvcmtlZCBhbmQgdW5kb2VzIHdoYXQgZGlkbid0LlxuLSAqKkNvbmZpcm1lZCBmaXhlcyBzdGljazoqKiBBdXRvIG5ldmVyIHVuZG9lcyBhIGZpeCB5b3UgY29uZmlybWVkLCBhbmQgdGhlIHR1bmVyIHdhcm5zIHlvdSBpZiBvbmUgZ2V0cyBjaGFuZ2VkIGJhY2suXG4tICoqTGl2ZSBzZXNzaW9uIHZpZXc6KiogcmVhbC10aW1lIGZyYW1lIHJhdGUsIHZpZGVvIG1lbW9yeSBhbmQgaGl0Y2hlcyB3aGlsZSB5b3UgcGxheSwgcGx1cyBWT0RLQSdzIG93biBwZXJmb3JtYW5jZSB3YXJuaW5ncy5cbi0gKipDb21wYXJlIHNlc3Npb25zOioqIHRpY2sgdHdvIHNlc3Npb25zIHRvIHNlZSBzaWRlIGJ5IHNpZGUgd2hhdCBjaGFuZ2VkIGFuZCBob3cgaXQgcmFuLlxuLSAqKlx1ZDgzZFx1ZGNlNCBTaGFyZSByZXBvcnQ6KiogdHVybnMgeW91ciBzZXNzaW9ucywgY3Jhc2hlcyBhbmQgZml4ZXMgaW50byBhIHJlYWR5LXRvLXBvc3QgR2l0SHViIGlzc3VlLCB3aXRoIG5vdGhpbmcgdGhhdCBpZGVudGlmaWVzIHlvdS5cblxuIyMjIEtlZXBpbmcgdXAgd2l0aCBWT0RLQVxuLSAqKlVwZGF0ZSBjaGVjazoqKiB3aGVuIFZPREtBIHVwZGF0ZXMsIHRoZSB0dW5lciByZWFkcyBpdHMgc291cmNlIHRvIGZpbmQgbmV3LCBjaGFuZ2VkIG9yIHJlbW92ZWQgc2V0dGluZ3MgYW5kIGNoZWNrcyB0aGF0IHlvdXIgZmlyc3Qgc2Vzc2lvbiBvbiB0aGUgbmV3IHZlcnNpb24gY2FuIGJlIHJlYWQuXG4tICoqVXBkYXRlIG5vdGVzIGluIHBsYWluIHdvcmRzOioqIFZPREtBJ3MgcmVsZWFzZSBub3RlcyBzdW1tYXJpemVkLCB3aXRoIHNldHRpbmdzIHdvcnRoIHJldmlzaXRpbmcgYmVjYXVzZSBvZiB0aGUgdXBkYXRlLlxuXG4jIyMgQ29udmVuaWVuY2Vcbi0gKipHcmFwaGljcyBkcml2ZXIgc2V0dGluZ3M6KipcbiAgLSAqKk5WSURJQToqKiBhbmlzb3Ryb3BpYyBmaWx0ZXJpbmcsIHRleHR1cmUgZmlsdGVyaW5nIHF1YWxpdHksIHBvd2VyIG1vZGUgYW5kIG1vcmUsIGFwcGxpZWQgb25seSB0byB0aGUgZ2FtZSdzIHByb2ZpbGUgYW5kIGZ1bGx5IHJldmVyc2libGUuXG4gIC0gKipBTUQgYW5kIEludGVsIChleHBlcmltZW50YWwpOioqIEFudGktTGFnLCBDaGlsbCwgc2hhcnBlbmluZyBhbmQgc2ltaWxhci4gQU1EIHNldHRpbmdzIGFwcGx5IHRvIGFsbCBnYW1lcywgc28gdGhlIHR1bmVyIGFza3MgZmlyc3QsIHNob3dzIHlvdXIgcHJldmlvdXMgdmFsdWVzLCBhbmQgcHV0cyB0aGVtIGJhY2sgd2hlbiBWT0RLQSBjbG9zZXMuXG4tICoqXHVkODNkXHVkY2NiIFNldHRpbmdzIGNvZGVzOioqIGNvcHkgeW91ciB3aG9sZSBzZXR1cCBhcyBhIHNob3J0IGNvZGUgYW5kIHBhc3RlIG9uZSBmcm9tIGEgZnJpZW5kLlxuLSAqKk9wZW4gYW5kIGNsb3NlIFZPREtBKiogZnJvbSB0aGUgdHVuZXIsIHdpdGggcHJvbXB0cyBzbyB0aGUgbGF1bmNoZXIgbmV2ZXIgb3ZlcndyaXRlcyB5b3VyIGNoYW5nZXMuXG4tICoqQmFja3VwcyBiZWZvcmUgZXZlcnkgY2hhbmdlKiosIG5hbWVkIHByb2ZpbGVzLCBhbmQgYSBmdWxsIGNoYW5nZSBoaXN0b3J5LlxuLSAqKkd1aWRlZCB0b3VycyoqIGZvciBldmVyeSB0YWIsIGFuZCBhIHNob3J0IHRvdXIgb2Ygd2hhdCdzIG5ldyBhZnRlciBlYWNoIHVwZGF0ZS5cblxuIyMgU3VwcG9ydGVkIHJ1bm5lcnNcblxuU2FtbWljaCBUdW5lciB3YXMgZGVzaWduZWQgYXJvdW5kICoqVk9ES0EqKiwgYW5kIFZPREtBIGlzIHdoZXJlIGl0IHdvcmtzIGJlc3QuIEV2ZXJ5IGZlYXR1cmUgaXMgYnVpbHQgYW5kIHRlc3RlZCBhZ2FpbnN0IGl0LlxuXG58IFJ1bm5lciB8IFN0YXR1cyB8XG58LS0tfC0tLXxcbnwgKipWT0RLQSoqIDAuOC54IHwgXHUyNzA1ICoqRnVsbHkgc3VwcG9ydGVkLioqIFRoZSBmb2N1cyBvZiB0aGUgcHJvamVjdDogZXZlcnkgZmVhdHVyZSBhYm92ZS4gfFxufCAqKkxhcnAgTW9yZSBCZXR0ZXIqKiAwLjgueCB8IFx1ZDgzZVx1ZGRlYSAqKk5ldy4qKiBTZXR0aW5ncyAoYWxsIG9mIGBsbWIudG9tbGApLCBsYXVuY2hlciwgc2Vzc2lvbiBoaXN0b3J5LCBBdXRvLCB0aGUgVHJvdWJsZXNob290ZXIgYW5kIHRoZSBmcmFtZSByYXRlIHRhcmdldC4gSXRzIGxvZ3MgZG9uJ3QgaW5jbHVkZSB2aWRlbyBtZW1vcnkgb3Igc3R1dHRlciBkZXRhaWxzLCBzbyBzZXNzaW9ucyBhcmUganVkZ2VkIGJ5IGZyYW1lIHJhdGUgYW5kIGNyYXNoZXMuIHxcbnwgKipMYXJwQ2l0eSBDb21tdW5pdHkqKiBhbmQgb3RoZXIgbGFycC1iYXNlZCBydW5uZXJzIHwgXHUyNmEwXHVmZTBmICoqRXhwZXJpbWVudGFsLioqIFRoZSB0dW5lciBjYW4gZmluZCB0aGVtIGFuZCBjaGFuZ2UgdGhlaXIgc2V0dGluZ3MsIGJ1dCB0aGlzIGhhcyBvbmx5IGJlZW4gdHJpZWQgYnJpZWZseSB0byBjb25maXJtIGl0IHdvcmtzLiBJdCBoYXNuJ3QgYmVlbiB0ZXN0ZWQgaW4gcmVndWxhciBwbGF5LCBzbyBwcm9ibGVtcyBhcmUgdW5rbm93bi4gfFxuXG4+IFshV0FSTklOR11cbj4gVXNpbmcgU2FtbWljaCBUdW5lciB3aXRoIHJ1bm5lcnMgb3RoZXIgdGhhbiBWT0RLQSBpcyAqKmF0IHlvdXIgb3duIGRpc2NyZXRpb24qKi4gU2V0dGluZ3MsIGxvZyBmb3JtYXRzIGFuZCBiZWhhdmlvciBkaWZmZXIgYmV0d2VlbiBydW5uZXJzLCBzbyBhZHZpY2UsIEF1dG8gcHJlc2V0IGRlY2lzaW9ucyBhbmQgcHJvYmxlbSBmaXhlcyBtYXkgYmUgd3Jvbmcgb3IgaGF2ZSBubyBlZmZlY3QuIFlvdXIgc2V0dGluZ3MgZmlsZSBpcyBzdGlsbCBiYWNrZWQgdXAgYmVmb3JlIGV2ZXJ5IGNoYW5nZS5cblxuVGhlIHR1bmVyIGZpbmRzIGluc3RhbGxlZCBydW5uZXJzIGF1dG9tYXRpY2FsbHk7IHlvdSBjYW4gc3dpdGNoIGJldHdlZW4gdGhlbSBhdCB0aGUgdG9wIG9mIHRoZSB3aW5kb3cuXG5cbiMjIFJlcXVpcmVtZW50c1xuXG4tIFdpbmRvd3MgMTAgb3IgMTFcbi0gW1B5dGhvbl0oaHR0cHM6Ly93d3cucHl0aG9uLm9yZy9kb3dubG9hZHMvKSAzLjEwIG9yIG5ld2VyIChub3RoaW5nIGVsc2UgdG8gaW5zdGFsbClcbi0gVk9ES0EgaW5zdGFsbGVkIGFuZCBzZXQgdXAgKG90aGVyIHJ1bm5lcnMgYXJlIGV4cGVyaW1lbnRhbDsgc2VlIGFib3ZlKVxuLSBBIGdyYXBoaWNzIGNhcmQgVk9ES0Egc3VwcG9ydHMuIE5WSURJQSBSVFggY2FyZHMgYXJlIHRlc3RlZCBtb3N0LiBBTUQgYW5kIEludGVsIGNhcmRzIHdvcmssIGFuZCB0aGVpciBkcml2ZXIgdGFiIGlzIGV4cGVyaW1lbnRhbC5cblxuIyMgSW5zdGFsbGF0aW9uXG5cbjEuICoqRG93bmxvYWQqKiBbU2FtbWljaC1UdW5lci56aXBdKGh0dHBzOi8vZ2l0aHViLmNvbS9TYW1taWNoVmVuZG9yL3NhbW1pY2gtdHVuZXIvcmVsZWFzZXMvbGF0ZXN0L2Rvd25sb2FkL1NhbW1pY2gtVHVuZXIuemlwKS4gVGhpcyBsaW5rIGFsd2F5cyBnaXZlcyB0aGUgbmV3ZXN0IHZlcnNpb24uXG4yLiAqKkV4dHJhY3QqKiBpdCB0byBhIGZvbGRlciBvZiB5b3VyIGNob2ljZSwgZm9yIGV4YW1wbGUgYERlc2t0b3BcXFNhbW1pY2ggVHVuZXJgLlxuMy4gKipJbnN0YWxsIFB5dGhvbioqIGlmIHlvdSBkb24ndCBoYXZlIGl0LiBPcGVuIFBvd2VyU2hlbGwgYW5kIHJ1bjpcbiAgIGBgYHBvd2Vyc2hlbGxcbiAgIHdpbmdldCBpbnN0YWxsIFB5dGhvbi5QeXRob24uMy4xM1xuICAgYGBgXG40LiAqKlJ1bioqIGBTdGFydCBTYW1taWNoIFR1bmVyLmJhdGAuIElmIFdpbmRvd3Mgc2F5cyB0aGUgcHVibGlzaGVyIGNvdWxkbid0IGJlIHZlcmlmaWVkLCBjaG9vc2UgKipSdW4qKiAob3IgKipNb3JlIGluZm8gXHUyMTkyIFJ1biBhbnl3YXkqKikuXG5cblRoZSB0dW5lciBvcGVucyBpbiBpdHMgb3duIHdpbmRvdyBhbmQgb2ZmZXJzIGEgc2hvcnQgdG91ciB0aGUgZmlyc3QgdGltZS4gVG8gbWFrZSBhIGRlc2t0b3AgYW5kIFN0YXJ0IG1lbnUgc2hvcnRjdXQsIGdvIHRvICoqQmFja3VwcyAmIHByb2ZpbGVzIFx1MjE5MiBTaG9ydGN1dCoqLlxuXG4jIyBHZXR0aW5nIHN0YXJ0ZWRcblxuMS4gUHJlc3MgKipBdXRvIHByZXNldCoqIGFuZCBjaG9vc2UgYW4gYXBwcm9hY2guIFlvdXIgY3VycmVudCBzZXR0aW5ncyBhcmUgYmFja2VkIHVwIGZpcnN0LlxuMi4gUGxheSBmb3IgYXQgbGVhc3QgKio1IG1pbnV0ZXMqKi5cbjMuIFByZXNzICoqQXV0byBwcmVzZXQqKiBhZ2Fpbi4gVGhlIHR1bmVyIGp1ZGdlcyB0aGUgc2Vzc2lvbiBhbmQgYWRqdXN0cy5cbjQuIElmIHNvbWV0aGluZyBsb29rcyB3cm9uZywgb3BlbiAqKlx1ZDgzZVx1ZGU3YSBUcm91Ymxlc2hvb3RlcioqIGluc3RlYWQgb2YgZ3Vlc3NpbmcuXG41LiBPbmNlIHlvdSdyZSBoYXBweSwgdGhlIHNldHVwIGlzIHNhdmVkIHVuZGVyICoqU3RhYmxlIHNldHRpbmdzKiogZm9yIHNhZmVrZWVwaW5nLlxuXG5BIHJlYWwgZnJhbWUgcmF0ZSBvZiAqKjMwIGZwcyBvciBtb3JlKiogKDYwIHNob3duIHdpdGggMnggZnJhbWUgZ2VuZXJhdGlvbikgaXMgdHJlYXRlZCBhcyBzdGFibGUgZm9yIHRoZXNlIHJ1bm5lcnMuXG5cbiMjIFVwZGF0ZXNcblxuVGhlIHR1bmVyIGNoZWNrcyB0aGlzIHBhZ2Ugb25jZSBhIGRheS4gV2hlbiBhIG5ldyB2ZXJzaW9uIGlzIG91dCwgYSBiYW5uZXIgc2hvd3Mgd2hhdCdzIG5ldyBhbmQgYW4gKipVcGRhdGUqKiBidXR0b24gaW5zdGFsbHMgaXQgYW5kIHJlc3RhcnRzLiBZb3VyIHNldHRpbmdzLCBoaXN0b3J5IGFuZCBub3RlcyBhcmUga2VwdCwgYW5kIHRoZSBwcmV2aW91cyB2ZXJzaW9uIGlzIHNhdmVkIGluIGNhc2UgeW91IG5lZWQgaXQuXG5cbkV2ZXJ5IHVwZGF0ZSBpcyAqKmNyeXB0b2dyYXBoaWNhbGx5IHNpZ25lZCoqLiBUaGUgdHVuZXIgdmVyaWZpZXMgdGhlIHNpZ25hdHVyZSBhbmQgdGhlIGZpbGUgYmVmb3JlIGluc3RhbGxpbmcsIGFuZCByZWZ1c2VzIGFueXRoaW5nIHRoYXQgd2Fzbid0IHB1Ymxpc2hlZCBieSB0aGlzIHByb2plY3QuXG5cblRoZSBmdWxsIHNvdXJjZSBpcyBpbiB0aGlzIHJlcG9zaXRvcnk6IFtgc2FtbWljaF90dW5lci5weWBdKHNhbW1pY2hfdHVuZXIucHkpIGlzIHRoZSBzYW1lIGZpbGUgdGhlIHJlbGVhc2UgemlwIGNvbnRhaW5zLlxuXG4jIyBQcml2YWN5XG5cbi0gRXZlcnl0aGluZyBzdGF5cyBvbiB5b3VyIFBDOiB5b3VyIHNldHRpbmdzLCBzZXNzaW9uIGhpc3RvcnksIG5vdGVzIGFuZCBiYWNrdXBzLlxuLSBUaGUgdHVuZXIgY29udGFpbnMgbm90aGluZyB0aGF0IGlkZW50aWZpZXMgeW91LCBhbmQgb24gc2NyZWVuIHlvdXIgdXNlciBmb2xkZXIgaXMgc2hvd24gYXMgYH5gLlxuLSBJdCBvbmx5IGdvZXMgb25saW5lIHRvIHJlYWQgcHVibGljIEdpdEh1YiBwYWdlczogdGhpcyBwYWdlIGZvciB0dW5lciB1cGRhdGVzLCBhbmQgVk9ES0EncyBwdWJsaWMgcmVwb3NpdG9yeSBmb3IgaXRzIHJlbGVhc2Ugbm90ZXMsIHNldHRpbmdzIGxpc3QgYW5kIHZpZGVvIG1lbW9yeSBtb2RlbC4gTm9uZSBvZiB0aGVzZSByZXF1ZXN0cyBzZW5kIGFueXRoaW5nIGFib3V0IHlvdSBvciB5b3VyIFBDLlxuLSAqKlNoYXJlIHJlcG9ydCoqIHNlbmRzIG5vdGhpbmcgYnkgaXRzZWxmLiBJdCBvcGVucyBhIHByZS1maWxsZWQgR2l0SHViIGlzc3VlIHRoYXQgeW91IGNhbiByZWFkIGFuZCBlZGl0IGJlZm9yZSBwb3N0aW5nLlxuLSBJdCBydW5zIGFzIGEgc21hbGwgbG9jYWwgd2ViIHBhZ2UgaW4gaXRzIG93biB3aW5kb3csIHJlYWNoYWJsZSBvbmx5IGZyb20geW91ciBvd24gUEMuXG5cbiMjIEtub3duIGxpbWl0YXRpb25zXG5cbi0gKipTdGlsbCBpbiBwcm9ncmVzczoqKiBzdWdnZXN0aW9ucyBhcmUgZWR1Y2F0ZWQgZ3Vlc3NlcyB0aGF0IGltcHJvdmUgd2l0aCBlYWNoIHNlc3Npb24uIFNvbWUgc2V0dGluZ3Mgc3RpbGwgbmVlZCBhIG1hbnVhbCB0b3VjaCwgcGFydGljdWxhcmx5IGFmdGVyIGEgcnVubmVyIHVwZGF0ZSBjaGFuZ2VzIGhvdyB0aGV5IGJlaGF2ZS5cbi0gKipPdGhlciBydW5uZXJzIGFyZSB1bnRlc3RlZDoqKiBvbmx5IFZPREtBIGlzIGZ1bGx5IHN1cHBvcnRlZC4gT3RoZXIgcnVubmVycyBoYXZlIGhhZCBicmllZiB0cmlhbHMgb25seSwgc28gaXNzdWVzIHdpdGggdGhlbSBhcmUgdW5rbm93bi5cbi0gKipOZXcgVk9ES0Egc2V0dGluZ3M6KiogdGhlIHVwZGF0ZSBjaGVjayBmaW5kcyBuZXcgc2V0dGluZ3MgYW5kIHB1dHMgdGhlbSBvbiB0aGUgVHVuZSB0YWIsIGJ1dCBBdXRvIGxlYXZlcyB0aGVtIGFsb25lIHVudGlsIHRoZSB0dW5lciBpcyB1cGRhdGVkIHRvIHVuZGVyc3RhbmQgdGhlbS5cbi0gKipWaWRlbyBtZW1vcnkgZXN0aW1hdGVzIHJ1biBsb3c6KiogVk9ES0EncyBtb2RlbCBjb3VudHMgb25seSB0aGUgYmlnIGZlYXR1cmVzIChyZXNvbHV0aW9uLCB1cHNjYWxlciwgUmF5IFJlY29uc3RydWN0aW9uLCBmcmFtZSBnZW5lcmF0aW9uKSwgbm90IHNoYWRvd3MsIHJlZmxlY3Rpb25zIG9yIHN0cmVhbWluZy4gUmVhbCBzZXNzaW9ucyBvZnRlbiB1c2UgbW9yZSwgd2hpY2ggaXMgd2h5IHRoZSB0dW5lciBzaG93cyBib3RoLlxuLSAqKkFNRCBhbmQgSW50ZWwgZHJpdmVyIHNldHRpbmdzIGFyZSBleHBlcmltZW50YWw6KiogdGhleSB3ZXJlIGJ1aWx0IGZyb20gdGhlIHZlbmRvcnMnIG9mZmljaWFsIGRvY3VtZW50YXRpb24sIG5vdCB0ZXN0ZWQgb24gZXZlcnkgY2FyZC4gQ2hlY2sgeW91ciBkcml2ZXIgYXBwIGFmdGVyIHRoZSBnYW1lIGNsb3Nlcy5cbi0gKipEcml2ZXIgdGV4dHVyZSBvdmVycmlkZXMqKiBkb24ndCBhbHdheXMgdGFrZSBlZmZlY3QgaW4gRGlyZWN0WCAxMiBnYW1lcywgYW5kIHRoZSBydW5uZXJzIHJlbmRlciB0aHJvdWdoIERpcmVjdFggMTIuIENvbXBhcmUgYmVmb3JlIGFuZCBhZnRlci5cbi0gKipPbGRlciBHUFVzOioqIGNhcmRzIHdpdGhvdXQgaGFyZHdhcmUgcmF5IHRyYWNpbmcgb3IgbWVzaCBzaGFkZXJzIChzdWNoIGFzIHRoZSBHVFggMTAgc2VyaWVzKSBhcmUgYmVsb3cgd2hhdCB0aGUgcnVubmVycyBuZWVkLlxuLSAqKjE2IEdCIG9mIHN5c3RlbSBSQU0gaXMgdGlnaHQ6KiogdGhlIGdhbWUgYWxvbmUgY2FuIHVzZSAxNSBHQiBvciBtb3JlLiBDbG9zZSBvdGhlciBhcHBzIGFuZCBrZWVwIFdpbmRvd3MnIHBhZ2UgZmlsZSBvbi5cblxuIyMgRGlzY2xhaW1lclxuXG5TYW1taWNoIFR1bmVyIGlzIGFuIHVub2ZmaWNpYWwsIGZhbi1tYWRlIHRvb2wuIEl0IGlzIG5vdCBhZmZpbGlhdGVkIHdpdGggb3IgZW5kb3JzZWQgYnkgUm9ja3N0YXIgR2FtZXMsIFRha2UtVHdvIEludGVyYWN0aXZlLCBOVklESUEsIEFNRCwgSW50ZWwsIG9yIHRoZSBWT0RLQSBvciBMYXJwQ2l0eSBwcm9qZWN0cy4gSXQgb25seSBjaGFuZ2VzIHRoZSBydW5uZXJzJyBvd24gc2V0dGluZ3MgZmlsZXMgYW5kIHlvdXIgZ3JhcGhpY3MgZHJpdmVyIHNldHRpbmdzLCBhbmQgaXQgYmFja3MgdXAgdGhlIHNldHRpbmdzIGZpbGUgYmVmb3JlIGV2ZXJ5IGNoYW5nZS4gVXNlIGl0IGF0IHlvdXIgb3duIHJpc2suXG4iLCAiLmdpdGh1Yi9JU1NVRV9URU1QTEFURS9wcm9ibGVtLnltbCI6ICJuYW1lOiBQcm9ibGVtIHJlcG9ydFxuZGVzY3JpcHRpb246IFNvbWV0aGluZyBsb29rZWQgd3JvbmcsIHJhbiBiYWRseSBvciBjcmFzaGVkXG50aXRsZTogXCJSZXBvcnQ6IFwiXG5ib2R5OlxuICAtIHR5cGU6IG1hcmtkb3duXG4gICAgYXR0cmlidXRlczpcbiAgICAgIHZhbHVlOiB8XG4gICAgICAgIFRoYW5rcyBmb3IgaGVscGluZyBpbXByb3ZlIFNhbW1pY2ggVHVuZXIhXG4gICAgICAgICoqVGlwOioqIHRoZSB0dW5lciBjYW4gZmlsbCB0aGlzIGluIGZvciB5b3UuIEluIHRoZSB0dW5lciwgb3BlbiAqKlx1ZDgzZVx1ZGU3YSBUcm91Ymxlc2hvb3RlcioqIChvciAqKlNlc3Npb25zICYgY3Jhc2hlcyoqKSBhbmQgY2xpY2sgKipcdWQ4M2RcdWRjZTQgU2hhcmUgcmVwb3J0KiouXG4gIC0gdHlwZTogZHJvcGRvd25cbiAgICBpZDogcnVubmVyXG4gICAgYXR0cmlidXRlczpcbiAgICAgIGxhYmVsOiBSdW5uZXJcbiAgICAgIG9wdGlvbnM6XG4gICAgICAgIC0gVk9ES0FcbiAgICAgICAgLSBMYXJwQ2l0eSAoZXhwZXJpbWVudGFsKVxuICAgICAgICAtIE90aGVyIHJ1bm5lciAoZXhwZXJpbWVudGFsKVxuICAgIHZhbGlkYXRpb25zOlxuICAgICAgcmVxdWlyZWQ6IHRydWVcbiAgLSB0eXBlOiBpbnB1dFxuICAgIGlkOiB2ZXJzaW9uc1xuICAgIGF0dHJpYnV0ZXM6XG4gICAgICBsYWJlbDogVmVyc2lvbnNcbiAgICAgIGRlc2NyaXB0aW9uOiBUaGUgU2FtbWljaCBUdW5lciB2ZXJzaW9uICh0b3AgbGVmdCBvZiB0aGUgd2luZG93KSBhbmQgeW91ciBydW5uZXIncyB2ZXJzaW9uLlxuICAgICAgcGxhY2Vob2xkZXI6IFwiVHVuZXIgdjIuMjcuMSwgVk9ES0EgMC44LjFcIlxuICAgIHZhbGlkYXRpb25zOlxuICAgICAgcmVxdWlyZWQ6IHRydWVcbiAgLSB0eXBlOiBpbnB1dFxuICAgIGlkOiBoYXJkd2FyZVxuICAgIGF0dHJpYnV0ZXM6XG4gICAgICBsYWJlbDogR3JhcGhpY3MgY2FyZCwgQ1BVIGFuZCBSQU1cbiAgICAgIHBsYWNlaG9sZGVyOiBcIlJUWCA0MDcwIFRpIDEyIEdCLCBSeXplbiA3IDU4MDBYM0QsIDMyIEdCXCJcbiAgLSB0eXBlOiBjaGVja2JveGVzXG4gICAgaWQ6IHByb2JsZW1zXG4gICAgYXR0cmlidXRlczpcbiAgICAgIGxhYmVsOiBXaGF0IGRpZCB5b3Ugc2VlP1xuICAgICAgb3B0aW9uczpcbiAgICAgICAgLSBsYWJlbDogQ3Jhc2ggb3IgZnJlZXplXG4gICAgICAgIC0gbGFiZWw6IExvdyBmcmFtZSByYXRlIG9yIHN0dXR0ZXJcbiAgICAgICAgLSBsYWJlbDogQmxvY2t5IG9yIHBpeGVsYXRlZCBzaGFkb3dzLCBvciBibGFjayBzcXVhcmVzXG4gICAgICAgIC0gbGFiZWw6IEZsaWNrZXJpbmcgbGlnaHRzLCBzaGFkb3dzIG9yIGNhciB3aW5kb3dzXG4gICAgICAgIC0gbGFiZWw6IFRoaW5ncyBwb3BwaW5nIGluIGFuZCBvdXRcbiAgICAgICAgLSBsYWJlbDogU2hpbW1lcmluZyB0cmVlcyBvciBmb2xpYWdlXG4gICAgICAgIC0gbGFiZWw6IE91dCBvZiB2aWRlbyBtZW1vcnlcbiAgICAgICAgLSBsYWJlbDogR2hvc3RpbmcsIHNtZWFyaW5nIG9yIHRyYWlsc1xuICAgICAgICAtIGxhYmVsOiBTb21ldGhpbmcgZWxzZVxuICAtIHR5cGU6IHRleHRhcmVhXG4gICAgaWQ6IHdoYXRcbiAgICBhdHRyaWJ1dGVzOlxuICAgICAgbGFiZWw6IFdoYXQgaGFwcGVuZWQ/XG4gICAgICBkZXNjcmlwdGlvbjogV2hlcmUgeW91IHdlcmUsIHdoYXQgaXQgbG9va2VkIGxpa2UsIGFuZCB3aGF0IHlvdSBjaGFuZ2VkIGJlZm9yZSBpdCBzdGFydGVkLiBTY3JlZW5zaG90cyBoZWxwIGEgbG90LlxuICAgIHZhbGlkYXRpb25zOlxuICAgICAgcmVxdWlyZWQ6IHRydWVcbiAgLSB0eXBlOiB0ZXh0YXJlYVxuICAgIGlkOiB0cmllZFxuICAgIGF0dHJpYnV0ZXM6XG4gICAgICBsYWJlbDogV2hhdCBkaWQgeW91IHRyeSwgYW5kIGRpZCBpdCBoZWxwP1xuICAgICAgcGxhY2Vob2xkZXI6IFwiU2V0IHJheS10cmFjZWQgbGFtcCBzaGFkb3dzIGJhY2sgdG8gZGVmYXVsdDogZml4ZWQgaXQuXCJcbiJ9"   # the repo's README and issue form, bundled by build.py so Publish keeps them current

def repo_files():
    import base64
    try:
        return {k: v.encode("utf-8") for k, v in json.loads(base64.b64decode(REPO_FILES_B64).decode("utf-8")).items()}
    except Exception:
        return {}

def commit_source(repo, tok, files, message):
    """Put the release's files in the repo as one commit, so the code can be read on GitHub.
    The commit is signed with the account's private no-reply address, never a real email."""
    st, info = _gh_api("GET", f"https://api.github.com/repos/{repo}", tok)
    if st != 200:
        return dict(ok=False, error=f"couldn't read the repo ({st})")
    branch, owner = info.get("default_branch") or "main", info.get("owner") or {}
    who = dict(name=owner.get("login") or "Sammich Tuner",
               email=f"{owner.get('id')}+{owner.get('login')}@users.noreply.github.com" if owner.get("id") else
               "noreply@users.noreply.github.com")
    st, ref = _gh_api("GET", f"https://api.github.com/repos/{repo}/git/ref/heads/{branch}", tok)
    if st != 200:
        return dict(ok=False, error=f"couldn't find the {branch} branch ({st})")
    parent = ref["object"]["sha"]
    st, pc = _gh_api("GET", f"https://api.github.com/repos/{repo}/git/commits/{parent}", tok)
    if st != 200:
        return dict(ok=False, error=f"couldn't read the last commit ({st})")
    tree = [dict(path=path, mode="100644", type="blob", content=data.decode("utf-8")) for path, data in files.items()]
    st, t = _gh_api("POST", f"https://api.github.com/repos/{repo}/git/trees", tok, dict(base_tree=pc["tree"]["sha"], tree=tree))
    if st != 201:
        return dict(ok=False, error=f"GitHub refused the files ({st}): {t.get('message', '')}")
    if t.get("sha") == pc["tree"]["sha"]:
        return dict(ok=True, unchanged=True, branch=branch)
    st, c = _gh_api("POST", f"https://api.github.com/repos/{repo}/git/commits", tok,
                    dict(message=message, tree=t["sha"], parents=[parent], author=who, committer=who))
    if st != 201:
        return dict(ok=False, error=f"GitHub refused the commit ({st}): {c.get('message', '')}")
    st, r = _gh_api("PATCH", f"https://api.github.com/repos/{repo}/git/refs/heads/{branch}", tok, dict(sha=c["sha"]))
    if st != 200:
        return dict(ok=False, error=f"couldn't move {branch} to the new commit ({st}): {r.get('message', '')}")
    return dict(ok=True, sha=c["sha"], branch=branch)

def publish_to_github(notes):
    """Build, sign and publish a release with all three files. Replaces files on a release that already has this version."""
    p = load_json(publisher_path(), {})
    if not p.get("token"):
        return dict(ok=False, error="No GitHub token saved; use the manual steps or add a token.")
    b = publish_build(notes, open_pages=False)
    if not b.get("ok"):
        return b
    out, repo, tok, tag = b["folder"], p["repo"], p["token"], f"v{APP_VERSION}"
    with open(os.path.join(out, "sammich_tuner.py"), "rb") as f:
        py = f.read()
    with open(os.path.join(out, "manifest.json"), "rb") as f:
        man = f.read()
    zipb = release_zip(py)
    with open(os.path.join(out, "Sammich-Tuner.zip"), "wb") as f:
        f.write(zipb)
    body = release_body(notes, p.get("last_published")) + \
           "\n\n**New here?** Download **Sammich-Tuner.zip**, extract it and run *Start Sammich Tuner.bat*. " \
           "Already have it? The tuner offers this update on its own."
    src = commit_source(repo, tok, {"sammich_tuner.py": py, "Start Sammich Tuner.bat": starter_bat(), **repo_files()},
                        f"Sammich Tuner {APP_VERSION}")
    target = src.get("sha") or src.get("branch") or "main"
    st, rel = _gh_api("POST", f"https://api.github.com/repos/{repo}/releases", tok,
                      dict(tag_name=tag, target_commitish=target, name=f"Sammich Tuner {APP_VERSION}", body=body, make_latest="true"))
    if st == 422:   # this version was released before: update it in place
        st, rel = _gh_api("GET", f"https://api.github.com/repos/{repo}/releases/tags/{tag}", tok)
        if st == 200:
            _gh_api("PATCH", f"https://api.github.com/repos/{repo}/releases/{rel['id']}", tok, dict(body=body, make_latest="true"))
    if st not in (200, 201) or not rel.get("id"):
        return dict(ok=False, error=f"GitHub refused the release ({st}): {(rel or {}).get('message', '')}", folder=out)
    names = {"manifest.json": (man, "application/json"), "sammich_tuner.py": (py, "text/x-python"),
             "Sammich-Tuner.zip": (zipb, "application/zip")}
    for a in rel.get("assets") or []:   # replace same-named files, and stray older zips
        if a.get("name") in names or a.get("name", "").lower().replace(".", "-").replace(" ", "-") == "sammich-tuner-zip":
            _gh_api("DELETE", f"https://api.github.com/repos/{repo}/releases/assets/{a['id']}", tok)
    for name, (data, ctype) in names.items():
        st2, j = _gh_api("POST", f"https://uploads.github.com/repos/{repo}/releases/{rel['id']}/assets?name={name}",
                         tok, data, ctype)
        if st2 not in (200, 201):
            return dict(ok=False, error=f"Uploading {name} failed ({st2}): {j.get('message', '')}", folder=out,
                        url=rel.get("html_url"))
    return dict(ok=True, version=APP_VERSION, url=rel.get("html_url"), auto=True, repo=repo,
                source=dict(ok=src.get("ok"), error=src.get("error"), unchanged=src.get("unchanged")))


# ---------------------------------------------------------------- "Share report": a tidy, reviewed, anonymous report for GitHub
KEY_SETTINGS = ["upscaler", "upscaler_mode", "frame_generation", "frame_generator", "ray_reconstruction", "frame_rate",
                "reflex", "draw_scale", "texture_detail", "texture_streaming_quality", "global_illumination_quality",
                "reflection_quality", "lighting_quality", "directional_shadow_quality", "local_shadow_quality",
                "rt_local_shadows", "rt_directional_shadows", "lod_scale"]

def report_repo():
    if UPDATE_REPO:
        return UPDATE_REPO
    return load_json(publisher_path(), {}).get("repo")

def build_report(note="", focus=None):
    st = TUNER.state()
    r = st.get("runner") or {}
    kind = r.get("kind", "vodka")
    hw = st.get("hw") or {}
    g = st.get("gpu") or {}
    L = []
    title_bits = []
    L.append("### Setup")
    L.append(f"- **Sammich Tuner:** {APP_VERSION}")
    L.append(f"- **Runner:** {'VODKA' if kind == 'vodka' else (r.get('name') or kind) + ' (experimental)'} {st.get('runner_version') or ''}".rstrip())
    if st.get("game_build"):
        L.append(f"- **Game build:** {st['game_build']}")
    L.append(f"- **GPU:** {g.get('name') or 'unknown'}" + (f", {round(g['vram_mb'] / 1024)} GB" if g.get("vram_mb") else "") +
             (f", driver {g['driver']}" if g.get("driver") else ""))
    if hw.get("cpu"):
        cpu_name = re.sub(r"\s+", " ", hw["cpu"]).strip()
        L.append(f"- **CPU:** {cpu_name}" + (f" ({hw.get('cores')}c/{hw.get('threads')}t)" if hw.get("cores") else ""))
    if hw.get("ram_gb"):
        L.append(f"- **RAM:** {round(hw['ram_gb'])} GB")
    la = st.get("launcher") or {}
    lbits = [f"{k}={la[k]}" for k in ("resolution", "console", "dlssPreset", "rt") if la.get(k) not in (None, "")]
    if lbits:
        L.append(f"- **Launcher:** {', '.join(str(x) for x in lbits)}")
    vals = st.get("values") or {}
    ks = [f"{k}={vals[k]}" for k in KEY_SETTINGS if vals.get(k, "default") != "default"]
    changed = sum(1 for x in st.get("schema") or [] if vals.get(x["key"], "default") != "default")
    L.append(f"- **Current settings:** {', '.join(ks) or 'all default'} ({changed} settings changed in total; sessions below may have used older values)")
    locked = st.get("leave_alone") or []
    if locked:
        L.append(f"- **Kept as is by the user:** {', '.join(locked)}")
    fu = st.get("fixes_undone") or []
    if fu:
        L.append("- **Confirmed fixes no longer in place:** " + ", ".join(
            f"{x['key']} is {x['now']} again (setting it to {x['fixed']} fixed {str(x['label']).lower()})" for x in fu))

    bugs = [b for b in (st.get("bugs") or []) if not focus or b.get("symptom") in focus]
    if bugs:
        L.append("")
        L.append("### Problems and fixes tried")
        L.append("| Problem | Change | Result |")
        L.append("|---|---|---|")
        word = dict(fixed="✅ fixed", helped="➕ helped", no_effect="➖ no difference", reverted="❌ made it worse",
                    testing="⏳ testing", closed="closed", undone_after_fix="put back after the fix")
        for b in bugs[-15:]:
            sym = SYM_BY_ID.get(b.get("symptom"), {}).get("label", b.get("symptom"))
            ch = (b.get("label") or b["key"]) + f": {b.get('frm')} → {b.get('to')}"
            L.append(f"| {sym} | {ch} | {word.get(b.get('status'), b.get('status'))} |")
        title_bits += sorted({SYM_BY_ID.get(b.get('symptom'), {}).get('label', '') for b in bugs if b.get('status') != 'closed'} - {''})

    plays = [x for x in (st.get("runs") or []) if x.get("kind") == "Play" and x.get("settings")][-3:]
    if plays:
        L.append("")
        L.append("### Recent sessions")
        L.append("| Length | Verdict | FPS cap used | Real fps (median / low) | Video memory | System RAM (game peak / lowest free) | Hitches/min | Hitch causes |")
        L.append("|---|---|---|---|---|---|---|---|")
        for run in plays:
            e = evaluate_run(run, st.get("crashes") or [], False)
            mins = round((e.get("duration_s") or 0) / 60)
            fps = f"{e['fps_median']:.0f} / {e['fps_low']:.0f}" if e.get("fps_median") and e.get("fps_low") else "–"
            vr = f"{e['vram_pct']}%" if e.get("vram_pct") is not None else "–"
            mix = e.get("hitch_mix") or {}
            causes = ", ".join(f"{k} {v}" for k, v in sorted(mix.items(), key=lambda kv: -kv[1])) if mix else "–"
            if e.get("bound") in ("cpu", "gpu"):
                causes = f"mostly {e['bound'].upper()} ({causes})"
            elif e.get("bound") == "mixed":
                causes = f"mixed ({causes})"
            fg = ((run.get("settings") or {}).get("values") or {}).get("frame_generation", "default")
            capu = f"{e.get('cap')}" + (f" (+{fg} frame gen)" if fg not in ("default", "off") else "")
            gb_ = lambda mb: f"{mb / 1024:.1f} GB" if mb is not None else "–"
            gr, rf, cf = run.get("game_ram_max_mb"), run.get("pc_ram_free_min_mb"), run.get("pc_commit_free_min_mb")
            ram = "–" if gr is None and rf is None else f"{gb_(gr)} / {gb_(rf)}" + (f" (commit {gb_(cf)})" if cf is not None else "")
            L.append(f"| {mins} min | {KIND_NAME.get(e['kind'], e['kind'])} | {capu} | {fps} | {vr} | {ram} | {e.get('hitches_per_min_warm') if e.get('hitches_per_min_warm') is not None else '–'} | {causes} |")
    since = (plays[0].get("start") or 0) - 120 if plays else 0     # only crashes from the sessions shown
    cr = [c for c in (st.get("crashes") or []) if (c.get("time") or 0) >= since][:3]
    if cr:
        L.append("")
        L.append("### Recent crashes")
        for c in cr:
            when = datetime.datetime.fromtimestamp(c.get("time") or 0).strftime("%Y-%m-%d")
            L.append(f"- {when}: {c.get('why') or 'crash'}" + (f" (`{c['code']}`)" if c.get("code") else "") +
                     (f" ×{c['count']}" if c.get("count", 1) > 1 else ""))
    note = (note or "").strip()
    if note:
        L.append("")
        L.append("### What happened (in the user's words)")
        L.append(note[:1500])
    L.append("")
    L.append("<sub>Made with Sammich Tuner's Share report. No names, paths or PC details beyond the hardware above are included.</sub>")
    body = mask_json(json.dumps("\n".join(L)))   # same scrubbing as the window: user folder → ~, names → <user>/<pc>
    body = json.loads(body)
    title = "Report: " + (", ".join(title_bits[:3]) if title_bits else "session results") + f" ({'VODKA' if kind == 'vodka' else 'experimental runner'})"
    return dict(ok=True, title=title, body=body, repo=report_repo())

def open_issue(title, body):
    repo = report_repo()
    if not repo or not REPO_RX.match(repo):
        return dict(ok=False, error="This copy doesn't know where to send reports. Use Copy report instead.")
    q = urllib.parse.urlencode(dict(title=title[:200], body=body))
    url = f"https://github.com/{repo}/issues/new?{q}"
    short = False
    if len(url) > 7500:   # browsers and GitHub cut very long links: open with a short body, the full report is on the clipboard
        url = f"https://github.com/{repo}/issues/new?" + urllib.parse.urlencode(dict(
            title=title[:200], body="_The full report was copied to your clipboard: paste it here (Ctrl+V)._\n\n"))
        short = True
    webbrowser.open(url)
    return dict(ok=True, short=short)

# ---- friend side
def _gh_get(url, binary=False, limit=8_000_000):
    req = urllib.request.Request(url, headers={"User-Agent": "SammichTuner", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=15) as r:
        data = r.read(limit + 1)
    if len(data) > limit:
        raise ValueError("download too large")
    return data if binary else json.loads(data.decode("utf-8", "replace"))

def _src_repo():
    """Where this copy gets updates: the repo stamped in at publish time, or the publisher's own setup."""
    return UPDATE_REPO or load_json(publisher_path(), {}).get("repo") or ""

def _src_key():
    return UPDATE_KEY or load_json(publisher_path(), {}).get("pub") or ""

def update_check():
    if not _src_repo() or not _src_key():
        return dict(ok=True, configured=False)
    u = load_json(os.path.join(TUNER_DIR, "update.json"), {})
    try:
        rel = _gh_get(f"https://api.github.com/repos/{_src_repo()}/releases/latest")
        assets = {a.get("name"): a.get("browser_download_url") for a in rel.get("assets") or []}
        prefix = f"https://github.com/{_src_repo()}/releases/download/"
        if not all(str(assets.get(n, "")).startswith(prefix) for n in ("manifest.json", "sammich_tuner.py")):
            raise ValueError("the latest release is missing manifest.json or sammich_tuner.py")
        m = json.loads(_gh_get(assets["manifest.json"], binary=True, limit=200_000).decode("utf-8"))
        if not ed25519_verify(bytes.fromhex(_src_key()), _manifest_bytes(m), bytes.fromhex(m.get("sig", ""))):
            raise ValueError("the update isn't signed by the tuner's publisher, so it was ignored")
        u.update(checked=time.time(), error=None, latest=m.get("version"), notes=m.get("notes") or [],
                 url=assets["sammich_tuner.py"], manifest=m)
    except Exception as e:
        for k in ("latest", "notes", "url", "manifest"):
            u.pop(k, None)
        u.update(checked=time.time(), error=f"{type(e).__name__}: {str(e)[:160]}")
    save_json(os.path.join(TUNER_DIR, "update.json"), u)
    return update_view()

def update_view():
    u = load_json(os.path.join(TUNER_DIR, "update.json"), {})
    latest = u.get("latest")
    return dict(ok=True, configured=bool(_src_repo() and _src_key()), repo=_src_repo() or None, current=APP_VERSION,
                latest=latest, available=bool(latest and _vt3(latest) > _vt3(APP_VERSION)), notes=u.get("notes") or [],
                checked=u.get("checked"), error=u.get("error"), auto=prefs().get("auto_update_check", True))

def update_install():
    u = load_json(os.path.join(TUNER_DIR, "update.json"), {})
    m, url = u.get("manifest") or {}, u.get("url") or ""
    if not (_src_repo() and _src_key() and m and url.startswith(f"https://github.com/{_src_repo()}/releases/download/")):
        return dict(ok=False, error="Check for updates first.")
    if not ed25519_verify(bytes.fromhex(_src_key()), _manifest_bytes(m), bytes.fromhex(m.get("sig", ""))):
        return dict(ok=False, error="The update isn't signed by the tuner's publisher.")
    if _vt3(m.get("version")) <= _vt3(APP_VERSION):
        return dict(ok=False, error="You already have this version or newer.")
    try:
        data = _gh_get(url, binary=True, limit=12_000_000)
    except Exception as e:
        return dict(ok=False, error=f"Download failed: {e}")
    if hashlib.sha256(data).hexdigest() != m.get("sha256"):
        return dict(ok=False, error="The download doesn't match the signed update, so it wasn't installed.")
    try:
        compile(data.decode("utf-8"), "sammich_tuner.py", "exec")
    except Exception as e:
        return dict(ok=False, error=f"The new version doesn't load ({type(e).__name__}); nothing was changed.")
    me = own_source_path()
    keep = os.path.join(TUNER_DIR, "previous-version")
    os.makedirs(keep, exist_ok=True)
    try:
        shutil.copy2(me, os.path.join(keep, f"sammich_tuner-{APP_VERSION}.py"))
        tmp = me + ".new"
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, me)
    except Exception as e:
        return dict(ok=False, error=f"Couldn't replace the tuner file: {e}")
    def restart():
        time.sleep(0.8)
        try:
            os.remove(os.path.join(TUNER_DIR, "instance.json"))
        except Exception:
            pass
        exe = sys.executable
        if IS_WIN and os.path.basename(exe).lower() == "python.exe":
            w = os.path.join(os.path.dirname(exe), "pythonw.exe")
            exe = w if os.path.isfile(w) else exe
        flags = (0x00000008 | 0x00000200) if IS_WIN else 0
        subprocess.Popen([exe, me] + [a for a in sys.argv[1:] if a != "--no-browser"], cwd=os.path.dirname(me),
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         creationflags=flags, close_fds=True)
        os._exit(0)
    threading.Thread(target=restart, daemon=True).start()
    return dict(ok=True, version=m.get("version"))


# user name as "<user>", so screenshots or shared copies of the page don't carry them.
_USER = os.environ.get("USERNAME") or os.path.basename(HOME)
_MASKS = []
def _build_masks():
    if _MASKS:
        return _MASKS
    for real, shown in ((HOME, "~"), (HOME.replace("\\", "/"), "~")):
        if real and len(real) > 3:
            _MASKS.append((json.dumps(real)[1:-1], json.dumps(shown)[1:-1]))
    if _USER and len(_USER) >= 3:
        _MASKS.append((_USER, "<user>"))
    host = os.environ.get("COMPUTERNAME")
    if host and len(host) >= 3:
        _MASKS.append((host, "<pc>"))
    return _MASKS

def mask_json(text):
    for real, shown in _build_masks():
        if real == _USER or real == os.environ.get("COMPUTERNAME"):
            text = re.sub(r"(?i)(?<![A-Za-z0-9])" + re.escape(real) + r"(?![A-Za-z0-9])", shown, text)
        else:
            text = re.sub(re.escape(real), lambda m: shown, text, flags=re.I)
    return text

def unmask(p):
    if not isinstance(p, str):
        return p
    if p.startswith("~"):
        p = HOME + p[1:]
    return p.replace("<user>", _USER).replace("<pc>", os.environ.get("COMPUTERNAME", "<pc>"))

# ---------------------------------------------------------------- http
TOKEN = secrets.token_urlsafe(18)
TUNER = None
AUTO = None
LIVE = None
LAST_PING = 0
BYE_AT = 0       # the window said it was closing (pagehide)

class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, body, ctype="application/json"):
        if ctype == "application/json" and isinstance(body, str):
            body = mask_json(body)
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        try:
            self.send_response(code)
            self.send_header("Content-Type", ctype + "; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)
        except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
            pass   # the window closed or reloaded mid-reply; nothing to do

    def authed(self):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        return secrets.compare_digest((q.get("t") or [""])[0], TOKEN) or \
            secrets.compare_digest(self.headers.get("X-Token", ""), TOKEN)

    def do_GET(self):
        p = urllib.parse.urlparse(self.path).path
        if p in ("/icon.png", "/favicon.ico"):
            import base64
            data = base64.b64decode(ICON_PNG if p == "/icon.png" else ICON_ICO)
            self.send_response(200)
            self.send_header("Content-Type", "image/png" if p == "/icon.png" else "image/x-icon")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "max-age=86400")
            self.end_headers()
            self.wfile.write(data)
            return
        if p == "/manifest.json":
            return self.send(200, json.dumps(dict(name=APP, short_name=APP, display="standalone",
                                                  background_color="#0e1014", theme_color="#0e1014",
                                                  icons=[dict(src="/icon.png", sizes="192x192", type="image/png")])),
                             "application/manifest+json")
        if not self.authed():
            return self.send(403, "Open the link printed in the console window (it carries a token).", "text/plain")
        if p == "/":
            return self.send(200, UI_HTML.replace("__TOKEN__", TOKEN), "text/html")
        if p == "/api/bye":
            global BYE_AT
            BYE_AT = time.time()
            return self.send(200, '{"ok":true}')
        if p == "/api/ping":
            global LAST_PING
            LAST_PING = time.time()
            return self.send(200, json.dumps(dict(ok=True, version=APP_VERSION, pid=os.getpid())))
        if p == "/api/live":
            return self.send(200, json.dumps(LIVE.snapshot()))
        if p == "/api/state":
            try:
                return self.send(200, json.dumps(TUNER.state()))
            except Exception as e:  # keep the page alive and say why
                import traceback
                return self.send(500, json.dumps(dict(error=str(e), trace=traceback.format_exc())))
        self.send(404, "{}")

    def do_POST(self):
        try:
            return self._post()
        except Exception as e:
            import traceback
            return self.send(200, json.dumps(dict(ok=False, error=f"{type(e).__name__}: {e}",
                                                  trace=traceback.format_exc())))

    def _post(self):
        if not self.authed() or self.headers.get("X-Token") != TOKEN:
            return self.send(403, "{}")
        n = int(self.headers.get("Content-Length") or 0)
        try:
            body = json.loads(self.rfile.read(n) or b"{}")
        except ValueError:
            return self.send(400, "{}")
        p = urllib.parse.urlparse(self.path).path
        for k in ("path", "target"):
            if k in body:
                body[k] = unmask(body[k])
        st_path = body.get("path")
        if p == "/api/save":
            return self.send(200, json.dumps(TUNER.save(st_path, body.get("changes") or {}, body.get("mtime"))))
        if p == "/api/restore":
            return self.send(200, json.dumps(TUNER.restore(st_path, body.get("name", ""))))
        if p == "/api/notes":
            save_json(os.path.join(TUNER_DIR, "notes.json"), body.get("notes") or {})
            return self.send(200, '{"ok":true}')
        if p == "/api/profile":
            name = re.sub(r"[^\w \-]", "", body.get("name", "")).strip()[:60]
            if not name:
                return self.send(200, '{"ok":false,"error":"name the profile"}')
            f = rfile("profiles/" + name + ".json")
            if body.get("delete"):
                if os.path.isfile(f):
                    os.remove(f)
            else:
                save_json(f, body.get("values") or {})
            return self.send(200, '{"ok":true}')
        if p == "/api/lmb/nr/install":
            r_ = CURRENT.get("r")
            st_ = TUNER.state()
            return self.send(200, json.dumps(nr_install(r_, st_.get("gpu"), "vodka" if body.get("source") == "vodka" else "download")))
        if p == "/api/lmb/nr/remove":
            return self.send(200, json.dumps(nr_remove(CURRENT.get("r"))))
        if p == "/api/lmb/nr/status":
            r_ = CURRENT.get("r")
            return self.send(200, json.dumps(nr_status(r_, TUNER.state().get("gpu")) if r_ else None))
        if p == "/api/target":
            mem_ = load_json(rfile("auto.json"), {})
            v = body.get("fps")
            if v in (None, "", 0, "off"):
                mem_.pop("target_fps", None)
            else:
                try:
                    v = int(v)
                except (TypeError, ValueError):
                    return self.send(200, '{"ok":false,"error":"not a number"}')
                if not 20 <= v <= 240:
                    return self.send(200, '{"ok":false,"error":"out of range"}')
                mem_["target_fps"] = v
            save_json(rfile("auto.json"), mem_)
            return self.send(200, json.dumps(dict(ok=True, target=mem_.get("target_fps"))))
        if p == "/api/quality":
            tgt_ = load_json(rfile("auto.json"), {}).get("target_fps")
            tgt_ = tgt_ if isinstance(tgt_, int) else None
            if body.get("tier"):
                return self.send(200, json.dumps(quality_plan(body["tier"], tgt_, state_with(body.get("values")))))
            return self.send(200, json.dumps(quality_preview(tgt_, body.get("values"))))
        if p == "/api/quality/ignore":
            ig = fps_ignored()
            ig ^= {int(body.get("id") or 0)}
            save_json(rfile("fps_ignore.json"), dict(sessions=sorted(ig)[-200:]))
            return self.send(200, '{"ok":true}')
        if p == "/api/quality/picked":
            save_json(rfile("quality_pick.json"), dict(time=time.time(), tier=body.get("tier"), est_lo=body.get("est_lo"),
                                                       est_hi=body.get("est_hi"), values=body.get("values") or {}))
            return self.send(200, '{"ok":true}')
        if p == "/api/target/suggest":
            st_ = TUNER.state()
            if body.get("values") and isinstance(body["values"], dict):
                st_["values"] = dict(st_["values"], **{str(k): str(v) for k, v in list(body["values"].items())[:400]})
            return self.send(200, json.dumps(fps_suggestions(st_, body.get("fps") or None)))
        if p == "/api/auto/plan":
            pl = AUTO.plan(body.get("include_untested"), body.get("mode"), bool(body.get("remax")), body.get("ignore"),
                           body.get("reapply"), body.get("include_extra"))
            pl.pop("memory", None)
            return self.send(200, json.dumps(pl))
        if p == "/api/auto/apply":
            return self.send(200, json.dumps(AUTO.apply(body.get("include_untested"), body.get("mode"),
                                                        bool(body.get("remax")), body.get("ignore"),
                                                        body.get("reapply"), body.get("include_extra"))))
        if p == "/api/update/check":
            return self.send(200, json.dumps(update_check()))
        if p == "/api/update/install":
            return self.send(200, json.dumps(update_install()))
        if p == "/api/publish/setup":
            return self.send(200, json.dumps(publisher_setup((body.get("repo") or "").strip())))
        if p == "/api/publish/token":
            return self.send(200, json.dumps(publisher_token(body.get("token") or "")))
        if p == "/api/publish/github":
            return self.send(200, json.dumps(publish_to_github(body.get("notes") or [])))
        if p == "/api/publish/build":
            return self.send(200, json.dumps(publish_build(body.get("notes") or [])))
        if p == "/api/report/build":
            return self.send(200, json.dumps(build_report(body.get("note") or "", body.get("focus"))))
        if p == "/api/report/open":
            return self.send(200, json.dumps(open_issue(str(body.get("title") or "Report")[:200], str(body.get("body") or "")[:20000])))
        if p == "/api/never":
            k = body.get("key") or ""
            keys = [x for x in (body.get("keys") or [k]) if re.match(r"^\w+$", x or "")]
            if not keys:
                return self.send(200, '{"ok":false,"error":"no setting"}')
            mem = AUTO.load()
            mem["locked"] = sorted(set(mem.get("locked", [])) | set(keys))
            save_json(AUTO.path, mem)
            return self.send(200, json.dumps(dict(ok=True, locked=mem["locked"])))
        if p == "/api/auto/unlock":
            mem = AUTO.load()
            mem["locked"] = [k for k in mem.get("locked", []) if k != body.get("key")]
            save_json(AUTO.path, mem)
            return self.send(200, '{"ok":true}')
        if p == "/api/auto/forget":
            return self.send(200, json.dumps(AUTO.forget()))
        if p == "/api/bugs/plan":
            st = TUNER.state()
            locked = set(load_json(rfile("auto.json"), {}).get("locked", []))
            busy = bugs_testing_keys()
            out, taken = [], set()
            for sid in body.get("symptoms") or []:
                sym = SYM_BY_ID.get(sid)
                if not sym:
                    continue
                cands = bug_candidates(sym, st, busy | taken | set(body.get("exclude") or []), locked)
                first = cands[0] if cands else None
                if first:
                    taken |= set(fix_pairs(first))
                g = st.get("gpu") or {}
                note = None
                if g.get("vendor") == "amd" and sid == "glass" and g.get("rdna") == 2:
                    note = ("On RX 6000 cards VODKA skips the car glass shader on purpose to avoid a driver hang, "
                            "so dark or flickering windows are expected there and settings can't fully fix them.")
                elif g.get("vendor") == "amd" and sid == "crash":
                    note = ("Radeon support in VODKA is experimental. For device hangs, VODKA has an opt-in fix: "
                            "set the environment variable LARP_KILLS_GO_ON=rdna-exclusions, and keep your AMD driver up to date.")
                out.append(dict(symptom=sid, label=sym["label"], icon=sym["icon"], fix=first, more=max(0, len(cands) - 1),
                                note=note))
            return self.send(200, json.dumps(dict(ok=True, plan=out)))
        if p == "/api/bugs/apply":
            st = TUNER.state()
            fixes = [f for f in (body.get("fixes") or []) if f.get("key")]
            known = {x["key"]: x for x in st["schema"]}
            for f in fixes:
                pairs = {k: v[1] for k, v in f["group"].items()} if f.get("group") else {f["key"]: f.get("to")}
                for k, v in pairs.items():
                    if k not in known or v not in known[k]["values"]:
                        return self.send(200, json.dumps(dict(ok=False, error=f"Refused odd value {k} = {v!r}")))
            changes = {}
            for f in fixes:
                if f.get("group"):
                    changes.update({k: v[1] for k, v in f["group"].items()})
                else:
                    changes[f["key"]] = f["to"]
            res = TUNER.save(st["settings_path"], changes, st["settings_mtime"]) if changes else dict(ok=True)
            if not res.get("ok"):
                return self.send(200, json.dumps(res))
            items = bugs_load()
            for f in fixes:
                it_ = dict(id=f"{int(time.time()*1000)}-{f['key']}", symptom=f["symptom"], key=f["key"],
                           frm=st["values"].get(f["key"], "default"), to=f["to"], why=f.get("why", ""),
                           tried_at=time.time(), status="testing", tried=list(f.get("tried") or []) + [f["key"]])
                if f.get("group"):
                    it_["group"] = {k: [st["values"].get(k, "default"), v[1]] for k, v in f["group"].items()}
                    it_["frm"], it_["to"], it_["label"] = f.get("frm") or f"{len(f['group'])} settings", f["to"], f.get("label")
                    it_["tried"] = list(f.get("tried") or []) + sorted(f["group"])
                items.append(it_)
            bugs_save(items)
            return self.send(200, json.dumps(dict(ok=True, count=len(fixes))))
        if p == "/api/bugs/answer":
            items = bugs_load()
            it = next((x for x in items if x["id"] == body.get("id")), None)
            if not it:
                return self.send(200, '{"ok":false,"error":"not found"}')
            ans = body.get("answer")
            st = TUNER.state()
            if ans in ("worse", "same"):
                back = {k: f for k, (f, t) in fix_pairs(it).items() if st["values"].get(k, "default") == t}
                if back:
                    r2 = TUNER.save(st["settings_path"], back, st["settings_mtime"])
                    if not r2.get("ok"):
                        return self.send(200, json.dumps(r2))
                it["status"] = "reverted" if ans == "worse" else "no_effect"
            elif ans == "better":
                it["status"] = "helped"
            elif ans == "yes":
                it["status"] = "fixed"
                mine = set(fix_pairs(it))
                chain = set(it.get("tried") or []) - mine
                cleanup = [dict(id=b["id"], key=b["key"], frm=b["frm"], to=b["to"], why=b.get("why", ""), label=b.get("label"))
                           for b in items if b is not it and b.get("symptom") == it["symptom"] and b.get("status") == "helped"
                           and set(fix_pairs(b)) <= chain and not (set(fix_pairs(b)) & mine)
                           and all(st["values"].get(k, "default") == t for k, (f, t) in fix_pairs(b).items())]
            else:
                it["status"] = "closed"
            it["answered_at"] = time.time()
            bugs_save(items)
            nxt = None
            if ans in ("better", "worse", "same"):
                st = TUNER.state()
                locked = set(load_json(rfile("auto.json"), {}).get("locked", []))
                cands = bug_candidates(SYM_BY_ID[it["symptom"]], st, set(it.get("tried") or []) | bugs_testing_keys(), locked)
                nxt = cands[0] if cands else None
            return self.send(200, json.dumps(dict(ok=True, item=it, next=nxt, tried=it.get("tried"),
                                                  cleanup=cleanup if ans == "yes" else [])))
        if p == "/api/bugs/cleanup":
            items = bugs_load()
            st = TUNER.state()
            pick = [b for b in items if b["id"] in set(body.get("ids") or []) and b.get("status") == "helped"]
            ch = {}
            for b in pick:
                ch.update({k: f for k, (f, t) in fix_pairs(b).items() if st["values"].get(k, "default") == t})
            res = TUNER.save(st["settings_path"], ch, st["settings_mtime"]) if ch else dict(ok=True)
            if not res.get("ok"):
                return self.send(200, json.dumps(res))
            for b in pick:
                b["status"], b["answered_at"] = "undone_after_fix", time.time()
            for b in items:
                if b["id"] in set(body.get("keep") or []) and b.get("status") == "helped":
                    b["cleanup_kept"] = True
            bugs_save(items)
            return self.send(200, json.dumps(dict(ok=True, count=len(ch))))
        if p == "/api/updates/fetch":
            err = updates_fetch()
            return self.send(200, json.dumps(dict(ok=not err, error=err)))
        if p == "/api/updates/read":
            u = load_json(rfile("updates.json"), {})
            u["read"] = True
            save_json(rfile("updates.json"), u)
            return self.send(200, '{"ok":true}')
        if p in ("/api/updates/apply", "/api/updates/dismiss"):
            st = TUNER.state()
            tip = next((t for t in ((st.get("updates") or {}).get("tips") or []) if t["id"] == body.get("id")), None)
            if not tip:
                return self.send(200, '{"ok":false,"error":"tip not found"}')
            res = updates_apply_tip(tip) if p.endswith("apply") else dict(ok=True)
            if res.get("ok"):
                u = load_json(rfile("updates.json"), {})
                u["dismissed"] = list(set(u.get("dismissed") or []) | {tip["id"]})
                save_json(rfile("updates.json"), u)
            return self.send(200, json.dumps(res))
        if p == "/api/open_notes":
            url = body.get("url") or RELEASES_PAGE
            if not url.startswith("https://github.com/skuza-oss/vodka/"):
                url = RELEASES_PAGE
            webbrowser.open(url)
            return self.send(200, '{"ok":true}')
        if p == "/api/preset/export":
            return self.send(200, json.dumps(preset_export()))
        if p == "/api/fit":
            inp = getattr(TUNER, "_fit_inputs", None)
            vals = body.get("values") if isinstance(body.get("values"), dict) else {}
            if not inp:
                return self.send(200, json.dumps(None))
            model, g_, launch, saved, disp, obs = inp
            merged = dict(saved)
            merged.update({str(k): str(v) for k, v in list(vals.items())[:400]})
            fit = vram_fit(model, g_, launch, merged, disp, obs)
            ms = getattr(TUNER, "_fit_measured", None)
            if fit and ms:
                fit["measured"] = dict(ms, same=same_settings(ms, merged))
            return self.send(200, json.dumps(fit))
        if p == "/api/preset/import":
            return self.send(200, json.dumps(preset_import(body.get("code"))))
        if p == "/api/compare":
            return self.send(200, json.dumps(compare_sessions(body.get("a"), body.get("b"))))
        if p == "/api/compat/seen":
            c = load_json(rfile(COMPAT_FILE), {})
            c["seen"] = time.time()
            save_json(rfile(COMPAT_FILE), c)
            return self.send(200, '{"ok":true}')
        if p == "/api/compat/recheck":
            r = CURRENT.get("r") or {}
            v = vodka_version(vodka_dir(read_launcher_config()[1]))
            return self.send(200, json.dumps(vodka_compat_check(v, force=True) or dict(status="unchecked", why="VODKA not found")))
        if p == "/api/drv":
            return self.send(200, json.dumps(drv_save(CURRENT["r"], body)))
        if p == "/api/drv/restore":
            return self.send(200, json.dumps(drv_restore("you pressed Put my settings back now")))
        if p == "/api/drv/refresh":
            return self.send(200, json.dumps(drv_state(CURRENT["r"], fresh=True)))
        if p == "/api/drv/notice_seen":
            d = drv_data()
            d.pop("notice", None)
            save_json(rfile(DRV_FILE), d)
            return self.send(200, '{"ok":true}')
        if p == "/api/nvidia":
            return self.send(200, json.dumps(nv_save(CURRENT["r"], body.get("values") or {})))
        if p == "/api/prefs":
            pr = prefs()
            for k in ("tutorial_seen", "online_notes", "launch_prompt", "close_prompt", "auto_update_check"):
                if k in body:
                    pr[k] = bool(body[k])
            if re.match(r"^\d+(\.\d+){1,3}$", str(body.get("last_seen_version", ""))):
                pr["last_seen_version"] = body["last_seen_version"]
            if body.get("tab_seen") in ("tune", "live", "problems", "logs", "launcher", "nvidia", "driver", "stable", "backups"):
                pr["tabs_seen"] = sorted(set(pr.get("tabs_seen") or []) | {body["tab_seen"]})
            if body.get("tabs_reset"):
                pr["tabs_seen"] = []
            if body.get("clear_whatsnew_test"):
                pr.pop("whatsnew_test", None)
            save_prefs(pr)
            return self.send(200, '{"ok":true}')
        if p == "/api/hardsave":
            st = TUNER.state()
            data = load_json(stable_path(), dict(snapshots=[], seen=[]))
            vals = {x["key"]: st["values"].get(x["key"], "default") for x in st["schema"]}
            sid = int(time.time())
            data["snapshots"].insert(0, dict(id=sid, time=time.time(), values=vals, good_sessions=0, pinned=True,
                                             label=(body.get("label") or "Hard save")[:80], metrics={}))
            save_json(stable_path(), data)
            if os.path.isfile(st["settings_path"]):
                shutil.copy2(st["settings_path"], rfile(f"backups/settings-{now_stamp()}-hard-save"
                                                        f"{os.path.splitext(st['settings_path'])[1] or '.ini'}"))
            return self.send(200, json.dumps(dict(ok=True, id=sid)))
        if p in ("/api/stable/restore", "/api/stable/pin"):
            data = load_json(stable_path(), dict(snapshots=[], seen=[]))
            snap = next((x for x in data["snapshots"] if x["id"] == body.get("id")), None)
            if not snap:
                return self.send(200, '{"ok":false,"error":"snapshot not found"}')
            if p.endswith("pin"):
                snap["pinned"] = bool(body.get("pinned"))
                save_json(stable_path(), data)
                return self.send(200, '{"ok":true}')
            st = TUNER.state()
            ch = {k: v for k, v in snap["values"].items() if st["values"].get(k, "default") != v}
            res = TUNER.save(st["settings_path"], ch, st["settings_mtime"]) if ch else dict(ok=True, diff={})
            if res.get("ok"):  # so Auto doesn't judge older sessions against these settings
                mem = AUTO.load()
                mem["steps"].append(dict(time=time.time(), verdict="rollback", mode=mem.get("mode", "climb"),
                                         changes={k: [st["values"].get(k, "default"), v, "rollback"] for k, v in ch.items()}))
                save_json(AUTO.path, mem)
            res["count"] = len(ch)
            return self.send(200, json.dumps(res))
        if p == "/api/quit":
            threading.Timer(0.3, lambda: os._exit(0)).start()
            return self.send(200, '{"ok":true}')
        if p == "/api/runner/launch":
            return self.send(200, json.dumps(launch_runner()))
        if p == "/api/runner/close":
            return self.send(200, json.dumps(close_launcher()))
        if p == "/api/vodka/unlocker":
            return self.send(200, json.dumps(vodka_unlocker(body.get("on", True))))
        if p == "/api/processes":
            return self.send(200, json.dumps(running_processes()))
        if p == "/api/shortcut":
            return self.send(200, json.dumps(make_shortcuts()))
        if p == "/api/runner":
            TUNER.forced = None
            r = rescan_runners(body.get("id"))
            return self.send(200, json.dumps(dict(ok=bool(r), runner=r)))
        if p == "/api/runner/scan":
            r = rescan_runners((CURRENT["r"] or {}).get("id"))
            return self.send(200, json.dumps(dict(ok=True, runners=DISCOVERED["list"], runner=r)))
        if p == "/api/runner/add":
            d = (body.get("path") or "").strip().strip('"')
            cand = [d, os.path.join(d, "Larp")]
            root = next((c for c in cand if os.path.isdir(c) and is_larp_package(c)), None)
            if not root:
                return self.send(200, json.dumps(dict(ok=False, error="No runner there: expected bin\\larp.exe with "
                                                                    "options.ini or series-x.cmd beside it.")))
            pr = prefs()
            if root not in pr.setdefault("extra_roots", []):
                pr["extra_roots"].append(root)
                save_prefs(pr)
            TUNER.forced = None
            r = rescan_runners(runner_id("larp", root))
            return self.send(200, json.dumps(dict(ok=True, runner=r)))
        if p == "/api/use-settings":
            TUNER.forced = body.get("path") or None
            return self.send(200, '{"ok":true}')
        if p == "/api/saves":
            return self.send(200, json.dumps(save_locations()))
        if p in ("/api/saves/preview", "/api/saves/migrate", "/api/saves/restore", "/api/saves/backups"):
            try:
                if p.endswith("preview"):
                    res = saves_preview(body.get("from"), body.get("to"))
                elif p.endswith("migrate"):
                    res = saves_migrate(body.get("from"), body.get("to"))
                elif p.endswith("restore"):
                    res = saves_restore(body.get("id"), body.get("side"))
                else:
                    if body.get("open") and IS_WIN and os.path.isdir(save_backup_root()):
                        os.startfile(save_backup_root())  # noqa
                    res = dict(ok=True, list=save_backups())
            except SaveError as e:
                res = dict(ok=False, error=str(e))
            except OSError as e:
                res = dict(ok=False, error=f"Nothing was swapped: Windows said \"{e.strerror or e}\".")
            return self.send(200, json.dumps(res))
        if p == "/api/saves/open":
            loc = next((x for x in save_locations() if x["id"] == body.get("id")), None)
            if not loc or not os.path.isdir(loc["folder"]):
                return self.send(200, json.dumps(dict(ok=False, error="That save folder doesn't exist yet. Play once and save in game.")))
            target = os.path.join(loc["folder"], "saves") if body.get("inner") and loc["saves"] else loc["folder"]
            if IS_WIN:
                os.startfile(target)  # noqa
            return self.send(200, json.dumps(dict(ok=True, folder=target)))
        if p == "/api/open":
            target = body.get("target")
            allowed = {TUNER_DIR, rdir(), os.path.dirname(st_path or "") or TUNER_DIR, launcher_dir()}
            if IS_WIN and target in allowed and os.path.isdir(target):
                os.startfile(target)  # noqa
            return self.send(200, '{"ok":true}')
        self.send(404, "{}")

class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True

def icon_file():
    import base64
    path = os.path.join(TUNER_DIR, "sandwich.ico")
    if not os.path.isfile(path):
        with open(path, "wb") as f:
            f.write(base64.b64decode(ICON_ICO))
    return path

def shortcut_paths():
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as k:
            desktop = os.path.expandvars(winreg.QueryValueEx(k, "Desktop")[0])
    except Exception:
        desktop = os.path.join(HOME, "Desktop")
    start = os.path.join(ROAMING, "Microsoft", "Windows", "Start Menu", "Programs")
    return dict(desktop=os.path.join(desktop, APP + ".lnk"), start=os.path.join(start, APP + ".lnk"))

def shortcut_state():
    if not IS_WIN:
        return dict(desktop=False, start=False)
    p = shortcut_paths()
    return {k: os.path.isfile(v) for k, v in p.items()}

def vodka_launcher_exe():
    _cfgp, cfg = read_launcher_config()
    d = vodka_dir(cfg)
    exe = os.path.join(d, "vodka-launcher.exe") if d else None
    return exe if exe and os.path.isfile(exe) else None

MFG_CONTROL, MFG_UI = "RTXMFG-Universal.json", "RTXMFG-UI.ini"      # MFG-Unlocker's own files, next to vodka.exe

def mfg_lock(vdir):
    """The multiplier MFG-Unlocker is locked to, or None when it follows the game's setting (or never ran here).
    Its own "fixed" mode silently wins over what VODKA asks for."""
    c = load_json(os.path.join(vdir or "", MFG_CONTROL), None)
    if not isinstance(c, dict) or c.get("followGame") is not False:
        return None
    return c.get("multiplier") if c.get("mode") == "fixed" else "dynamic"

def mfg_follow_game(vdir):
    """Turn on MFG-Unlocker's "Follow game" option, keeping everything else it saved."""
    jp, ip = os.path.join(vdir, MFG_CONTROL), os.path.join(vdir, MFG_UI)
    for p in (jp, ip):
        if os.path.isfile(p):
            shutil.copyfile(p, os.path.join(rdir(), "backups", time.strftime("%Y%m%d-%H%M%S-") + os.path.basename(p)))
    c = load_json(jp, None)
    if not isinstance(c, dict):
        c = dict(mode="fixed", multiplier=2, dynamicTargetFrameRate=0, dlssgPreset=0, dlssgDefaults=1, vsyncMode=0,
                 reflexFrameLimitFps=0, generatedOnlyDebug=False, intervalLogging=True, version=13)
    c = dict(dict(followGame=True), **c)
    c["followGame"] = True
    atomic_write(jp, json.dumps(c, separators=(",", ":")) + "\n")
    t = read_text(ip) or ""
    if re.search(r"(?m)^FollowGameMode=.*$", t):
        t = re.sub(r"(?m)^FollowGameMode=[^\r\n]*", "FollowGameMode=1", t)
    elif re.search(r"(?m)^\[RTXMFG\]", t):
        t = re.sub(r"(?m)^\[RTXMFG\][^\r\n]*", "[RTXMFG]\nFollowGameMode=1", t, count=1)
    else:
        t = "[RTXMFG]\nFollowGameMode=1\n" + t
    atomic_write(ip, t)

def vodka_unlocker(on=True):
    """Turn VODKA's own "Unlock frame generation" switch on or off: RTX 20/30/40 cards need it for 3x and 4x."""
    if (CURRENT.get("r") or {}).get("kind", "vodka") != "vodka":
        return dict(ok=False, error="Pick VODKA first.")
    pr = running_processes()
    if pr.get("vodka.exe"):
        return dict(ok=False, error="The game is running. Quit it first.")
    if pr.get("vodka-launcher.exe"):
        return dict(ok=False, error="VODKA's launcher is open and would undo this. Close it first.")
    path, cfg = read_launcher_config()
    if not path or not isinstance(cfg.get("launch"), dict):
        return dict(ok=False, error="Couldn't find VODKA's launcher settings. Open its launcher once, then try again.")
    own = cfg["launch"].get("mfgUnlocker") or ""
    dll = own or os.path.join(vodka_dir(cfg) or "", "mfg", "MFGUnlocker.dll")
    if on and not os.path.isfile(dll):
        return dict(ok=False, error="MFG-Unlocker isn't installed. In VODKA's launcher, open System, then Get Runtimes, and "
                                    "install it. Then try again.")
    try:
        shutil.copyfile(path, os.path.join(rdir(), "backups", time.strftime("launcher-config-%Y%m%d-%H%M%S.json")))
        cfg["launch"]["useMfgUnlocker"] = bool(on)
        atomic_write(path, json.dumps(cfg, indent=2, ensure_ascii=False))
        if on:
            mfg_follow_game(vodka_dir(cfg))
    except OSError as e:
        return dict(ok=False, error=f"Couldn't write the frame generation settings: {e.strerror or e}")
    return dict(ok=True, on=bool(on))

def launch_runner():
    r = CURRENT.get("r") or {}
    if r.get("kind") == "lmb":
        exe = os.path.join(r["root"], "larp-launcher.exe")
        if not os.path.isfile(exe):
            return dict(ok=False, error="Couldn't find larp-launcher.exe in the Larp More Better folder.")
    elif r.get("kind", "vodka") != "vodka":
        return dict(ok=False, error="Opening the runner from here works for VODKA and Larp More Better only for now.")
    else:
        exe = vodka_launcher_exe()
    if not exe:
        return dict(ok=False, error="Couldn't find vodka-launcher.exe next to vodka.exe.")
    try:
        flags = (0x00000008 | 0x00000200) if IS_WIN else 0     # detached, own process group
        subprocess.Popen([exe], cwd=os.path.dirname(exe), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, creationflags=flags, close_fds=True)
    except Exception as e:
        return dict(ok=False, error=f"Windows wouldn't start the launcher: {e}")
    return dict(ok=True)

def close_launcher():
    pr = running_processes()
    if (CURRENT.get("r") or {}).get("kind") == "lmb":
        if pr.get("larp.exe"):
            return dict(ok=False, error="The game is running. Quit it first.")
        if not pr.get("larp-launcher.exe"):
            return dict(ok=True, closed=False)
        run_quiet(["taskkill", "/IM", "larp-launcher.exe"], timeout=8)
        for _ in range(8):
            time.sleep(0.5)
            if not running_processes().get("larp-launcher.exe"):
                return dict(ok=True, closed=True)
        return dict(ok=False, error="The launcher didn't close. Close it from its window.")
    if pr.get("vodka.exe"):
        return dict(ok=False, error="The game is running. The launcher records the session log while you play, so it stays "
                                    "open until you quit the game.")
    if not pr.get("vodka-launcher.exe"):
        return dict(ok=True, closed=False)
    run_quiet(["taskkill", "/IM", "vodka-launcher.exe"], timeout=8)      # ask it to close, like clicking X
    for _ in range(8):
        time.sleep(0.5)
        if not running_processes().get("vodka-launcher.exe"):
            return dict(ok=True, closed=True)
    run_quiet(["taskkill", "/F", "/IM", "vodka-launcher.exe"], timeout=8)
    time.sleep(0.5)
    if running_processes().get("vodka-launcher.exe"):
        return dict(ok=False, error="The launcher didn't close. Close it from its window or the tray.")
    return dict(ok=True, closed=True, forced=True)

def make_shortcuts():
    """Desktop + Start menu shortcuts with the sandwich icon (pin one to the taskbar)."""
    if not IS_WIN:
        return dict(ok=False, error="Shortcuts can only be made on Windows.")
    script = os.path.abspath(sys.argv[0])
    exe = shutil.which("pyw") or shutil.which("pythonw")
    args = f'"{script}"'
    if not exe:
        cand = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
        exe = cand if os.path.isfile(cand) else sys.executable
    if os.path.basename(exe).lower() == "pyw.exe":
        args = f'-3 "{script}"'
    ico = icon_file()
    made = []
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as k:
            desktop = os.path.expandvars(winreg.QueryValueEx(k, "Desktop")[0])
    except Exception:
        desktop = os.path.join(HOME, "Desktop")
    start = os.path.join(ROAMING, "Microsoft", "Windows", "Start Menu", "Programs")
    for folder in (desktop, start):
        if not os.path.isdir(folder):
            continue
        lnk = os.path.join(folder, APP + ".lnk")
        q = lambda x: x.replace("'", "''")
        ps = (f"$s=(New-Object -ComObject WScript.Shell).CreateShortcut('{q(lnk)}');"
              f"$s.TargetPath='{q(exe)}';$s.Arguments='{q(args)}';"
              f"$s.WorkingDirectory='{q(os.path.dirname(script))}';$s.IconLocation='{q(ico)},0';"
              f"$s.Description='{APP}';$s.Save()")
        run_quiet(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], timeout=20)
        if os.path.isfile(lnk):
            made.append(lnk)
    return dict(ok=bool(made), made=made, desktop=any(m == shortcut_paths()["desktop"] for m in made),
                start=any(m == shortcut_paths()["start"] for m in made),
                error=None if made else "Windows didn't create the shortcut. PowerShell may be blocked on this PC.")

def find_app_browser():
    """Edge (on every Windows 10/11 PC) or Chrome, used in 'app' mode: its own window, no tabs or address bar."""
    cands = []
    for base in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles"), LOCAL):
        if base:
            cands += [os.path.join(base, "Microsoft", "Edge", "Application", "msedge.exe"),
                      os.path.join(base, "Google", "Chrome", "Application", "chrome.exe")]
    return next((c for c in cands if os.path.isfile(c)), None)

def open_window(url):
    exe = find_app_browser()
    if not exe:
        webbrowser.open(url)
        return None
    prof = os.path.join(TUNER_DIR, "window")
    os.makedirs(prof, exist_ok=True)
    return subprocess.Popen([exe, f"--app={url}", f"--user-data-dir={prof}", "--window-size=1440,960",
                             "--no-first-run", "--no-default-browser-check", "--disable-features=Translate",
                             "--disable-extensions"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL)

def existing_instance():
    """A copy already running? Reuse it only if it's this version; an older copy is closed so the new code runs."""
    path = os.path.join(TUNER_DIR, "instance.json")
    info = load_json(path, None)
    if not info:
        return None
    import urllib.request
    base = f"http://127.0.0.1:{info['port']}"
    try:
        with urllib.request.urlopen(f"{base}/api/ping?t={info['token']}", timeout=1.5) as r:
            body = r.read().decode("utf-8", errors="replace")
    except Exception:
        return None
    try:
        ver = json.loads(body).get("version")
    except ValueError:
        ver = None   # versions before 1.5.2 answered without a version
    if ver == APP_VERSION:
        return f"{base}/?t={info['token']}"
    try:   # ask the old copy to quit, then make sure it's gone
        req = urllib.request.Request(f"{base}/api/quit?t={info['token']}", data=b"{}", method="POST",
                                     headers={"X-Token": info["token"], "Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=1.5).read()
    except Exception:
        pass
    time.sleep(0.8)
    try:
        if info.get("pid") and info["pid"] != os.getpid():
            import signal
            os.kill(int(info["pid"]), signal.SIGTERM)
    except Exception:
        pass
    try:
        os.remove(path)
    except OSError:
        pass
    time.sleep(0.5)
    return None

def main():
    global TUNER, AUTO, LIVE, TOKEN, LAST_PING
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--settings", help="use this settings.ini instead of the one the launcher uses")
    ap.add_argument("--port", type=int, default=0)
    ap.add_argument("--browser", action="store_true", help="open in your normal browser instead of an app window")
    ap.add_argument("--no-browser", action="store_true", help="don't open anything (server only)")
    a = ap.parse_args()
    os.makedirs(TUNER_DIR, exist_ok=True)
    if sys.stderr is None or sys.stdout is None:  # started with pythonw: keep a log for troubleshooting
        f = open(os.path.join(TUNER_DIR, "tuner.log"), "a", encoding="utf-8", buffering=1)
        sys.stdout = sys.stderr = f
    if not a.no_browser and not a.port:
        url = existing_instance()
        if url:  # already running: just bring up a window for it
            (webbrowser.open(url) if a.browser else open_window(url))
            return
    migrate_single_runner_data()
    TUNER = Tuner(a.settings)
    AUTO = Auto(TUNER)
    LIVE = LiveWatcher()
    rescan_runners()
    threading.Thread(target=lambda: hardware_scan(vodka_dir(read_launcher_config()[1])), daemon=True).start()
    threading.Thread(target=drv_startup_check, daemon=True).start()
    srv = Server(("127.0.0.1", a.port), Handler)
    port = srv.server_address[1]
    url = f"http://127.0.0.1:{port}/?t={TOKEN}"
    save_json(os.path.join(TUNER_DIR, "instance.json"), dict(port=port, token=TOKEN, pid=os.getpid()))
    print(f"{APP} {APP_VERSION}\nOpen: {url}", flush=True)
    win = None
    if a.browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    elif not a.no_browser:
        win = open_window(url)
    if not a.no_browser:
        # Quit when the window is closed. The page says so when it closes (/api/bye); a reload pings again right away,
        # so a "bye" followed by silence means closed. Silence alone isn't trusted: browsers slow down or freeze
        # background windows (e.g. while a fullscreen game runs), and the window engine's process can restart on its
        # own. So silence only counts after a long time, and never while VODKA is open.
        def watchdog():
            started = time.time()
            while True:
                time.sleep(3)
                now = time.time()
                quiet = now - (LAST_PING or started)
                playing = bool(LIVE and (LIVE.running or LIVE.vodka_open))
                said_bye = BYE_AT and (LAST_PING or 0) <= BYE_AT and now - BYE_AT > 6
                window_gone = win is not None and win.poll() is not None
                if said_bye or (not playing and ((window_gone and quiet > 180) or quiet > 15 * 60)):
                    try:
                        os.remove(os.path.join(TUNER_DIR, "instance.json"))
                    except OSError:
                        pass
                    os._exit(0)
        threading.Thread(target=watchdog, daemon=True).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass

if __name__ == "__main__":
    main()
