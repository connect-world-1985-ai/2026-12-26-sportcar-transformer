# Memory: Sports car to giant robot, one-shot film

**Generated**: 2026-12-27
**Last updated**: 2026-12-27 11:08
**Project**: /workspace/2026-12-26-sportcar-transformer
**Focus**: 15-20 s single-take CG film, built by script in Blender, rendered on LAPTOP002

## Autonomous mode

- **Mode**: on
- **Switched**: 2026-12-26 23:50

---

## Goal & Scope
- Original deep red sports car drives down a rainy neon street and unfolds part by part into a giant robot with blue eyes. One continuous shot, no cuts, fades or hidden swaps.
- Deliver: MP4 (1080p or better, 24 fps, sound), .blend, scripts, delivery report (companion folder).

## Key Decisions
1. **User confirmed**: full film quality, wet night city look, up to about 8 h of final GPU render.
2. **All geometry by Python script**: no downloaded models. Every car panel is a separate solid part that moves to a robot position.
3. **Rejected: copying a franchise character, installs, publishing, commits.**

4. **Head redesigned**: the first version resembled a famous franchise robot (tall ear fins, slotted mask). Now a race-helmet shape with a wraparound visor.
5. **2560x1440, 24 fps, 480 frames (20 s)**: 4K overflowed video memory, so the denoiser dropped out and frames took 50-105 s. 1440p takes 25-33 s at 72 samples.
6. **Haze from the Emission pass of a second view layer ('Fog')**: the mist pass gave hard edges around smoke and outlines against the sky.
7. **Telescopic linkage arms** carry the flying panels, so nothing looks disconnected.

8. **Persistent data off for rendering**: with it on, the rain object vanished in 11 single frames of the 480. Those (plus 67 and 87) were re-rendered and replaced; originals in `out/replaced` on LAPTOP002.
9. **Sound made and added locally**: ffmpeg is only here and nothing may be installed on LAPTOP002; the sound script needs no GPU. Blender on LAPTOP002 could also add the sound (send only the soundtrack, under 1 MB as AAC, and encode again from the PNG frames). Not done; the user was only asking (2026-12-27).

10. **Published on GitHub (user's choice, 2026-12-27)**: public repository, no task number in commit messages. This replaces the publishing and commit part of decision 3.
11. **Final files shared on Gofile (user's request, 2026-12-27)**: Blender scene, both film versions, poster, soundtrack, scripts.zip. Uploaded as a guest, so Gofile may delete them after a while; GitHub and the local folder are the lasting copies. The access key needed to manage or delete the upload is only in the local file `.gofile-guest-token`, which is kept out of git.

## Confirmed Assumptions
- Render on LAPTOP002 in `E:/Work/2026-12-26-sportcar-transformer`; masters stay in this folder.

## Key Discoveries
- LAPTOP002: Blender 5.2.3, OptiX works, no ffmpeg there (Blender itself can encode). Local Blender is 4.3.2 (smoke tests only), local ffmpeg exists.
- Blender on the laptop resolves relative output paths to `C:\`: always use absolute paths.

- Check rain with `src/t_rain_dump.py` + `src/t_rain_check.py`: frames before 90 and frame 340 are listed but are fine.
- A .blend saved on LAPTOP002 contains the Windows user folder path. It was blanked in the published file; do the same for any new .blend before pushing. The copy on LAPTOP002 still has it.

## Current State
- **Working**: film delivered 2026-12-27, all checks passed
- **Pending**: the user's opinion, especially on the sound (never heard, only measured)
- **Not on LAPTOP002**: the film with sound (only the silent version is there)
- **Blocked**: nothing

## Next Steps
1. [ ] Only on request: changes, 4K, vertical version, real sound effects

## References
- https://github.com/connect-world-1985-ai/2026-12-26-sportcar-transformer -- public repository, branch `main`
- https://gofile.io/d/sKYaNYwt -- Gofile download folder (6 files, checksums verified)
- `renders/sportscar_transformer_1440p.mp4` -- the film; `renders/sportscar_transformer.blend` -- the scene
- `src/` -- all scripts
- `./memory-20261227-sportscar-transformer-film/delivery-report-20261227-0818.md` -- delivery report
- `renders/sportscar_transformer_1080p_small.mp4` -- 25 MB copy for phone and web (files over 30 MB cannot be sent there)
- LAPTOP002 `E:/Work/2026-12-26-sportcar-transformer` (about 2.8 GB) -- `out/final` all PNG frames, `out/film_silent.mp4` the final picture WITHOUT sound, `out/preview.mp4` early low-resolution test. The film with sound is only in the local `renders/`
