# Memory: Sports car to giant robot, one-shot film

**Generated**: 2026-12-27
**Last updated**: 2027-01-02 00:05
**Project**: /workspace/2026-12-26-sportcar-transformer
**Focus**: 15-20 s single-take CG film, built by script in Blender, rendered on LAPTOP002

## Device mode

- **Mode**: mobile
- **Switched**: 2026-12-27 14:16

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

12. **Interactive making-of page "Redline" (user's request, 2026-12-27)**: one Three.js HTML file, ten chapters, big screen and phone, mixed audience with a Details button, credit "Directed by Raymond" and "Made with Blender and AI". Chapters 1 to 3 are recreated and must stay labeled as recreated.
13. **Rejected by the user: changing the LAPTOP002 skill** because of the C drive slip ("That is my call").
14. **Making-of page published on GitHub (user's yes, 2026-12-27)**: page, its sources and assets, this file and both reports go to the public repository. `src/__pycache__/` is left out.
15. **Making-of page added to the same Gofile folder (user's request, 2026-12-27)**: for the user's own review and for showing others. Only final results go there; page sources and reports are on GitHub.
16. **Movie published on the user's blog (user's request, 2027-01-01)**: the 1080p copy, unchanged, with the poster.
17. **Making-of page published on the blog (user's yes, 2027-01-01)**: a web version made by `making-of/tools/web.py`, with the film as its own file because the blog allows 25 MiB per file. The offline page is unchanged. To update: run the tool, then the blog skill's `update --slug redline-making-of --embed FOLDER`, then `publish`.

## Confirmed Assumptions
- Render on LAPTOP002 in `E:/Work/2026-12-26-sportcar-transformer`; masters stay in this folder.

## Key Discoveries
- LAPTOP002: Blender 5.2.3, OptiX works, no ffmpeg there (Blender itself can encode). Local Blender is 4.3.2 (smoke tests only), local ffmpeg exists.
- Blender on the laptop resolves relative output paths to `C:\`: always use absolute paths.

- Check rain with `src/t_rain_dump.py` + `src/t_rain_check.py`: frames before 90 and frame 340 are listed but are fine.
- A .blend saved on LAPTOP002 contains the Windows user folder path. It was blanked in the published file; do the same for any new .blend before pushing. The copy on LAPTOP002 still has it.

- Making-of page: the 3D parts, movement and sound layers are exported from the film scripts by `making-of/tools/`; the numbers in the page texts come from the film scripts and scene data. Rebuild steps are in `making-of/README.md`.
- Measuring page speed with the frame limit off gives false low numbers at 4K; force each frame to finish (readPixels) before timing.
- LAPTOP002 gets hot: 89 °C peak in short Cycles jobs, about 70 to 77 °C idle. One long render needs a temperature check inside it, not only between pictures.

- Inside a blog post the page sizes its own frame (phones, blog's Fullscreen button) and lets the wheel and finger scroll the blog. Software-drawn 3D in headless Chrome lags by about 10 s, so poll for results there instead of waiting a fixed time.

## Current State
- **Making-of page**: finished, tested in Chrome, committed and pushed to `main`; not tested on a real phone, in other browsers, or by ear
- **Working**: film delivered 2026-12-27, all checks passed
- **Pending**: the user's opinion, especially on the sound (never heard, only measured)
- **Not on LAPTOP002**: the film with sound (only the silent version is there)
- **Blocked**: nothing

## Next Steps
1. [ ] User: play the making-of page once with sound on the presentation computer before showing it
2. [ ] Only on request: changes, 4K, vertical version, real sound effects

## References
- https://blog.raymond-shen.fyi/posts/sports-car-becomes-giant-robot/ -- the movie on the blog
- https://blog.raymond-shen.fyi/posts/redline-making-of/ -- the making-of page on the blog
- https://github.com/connect-world-1985-ai/2026-12-26-sportcar-transformer -- public repository, branch `main`
- https://gofile.io/d/sKYaNYwt -- Gofile download folder (7 files incl. the making-of page, checksums verified)
- `renders/sportscar_transformer_1440p.mp4` -- the film; `renders/sportscar_transformer.blend` -- the scene
- `src/` -- all scripts
- `making-of/redline-making-of.html` -- the interactive page (29.6 MB); `making-of/README.md` -- keys and rebuild steps
- `./memory-20261227-sportscar-transformer-film/delivery-report-20261227-1630.md` -- delivery report of the page
- LAPTOP002 `E:/Work/2026-12-27-making-of-page` -- stage pictures and speed test
- `./memory-20261227-sportscar-transformer-film/delivery-report-20261227-0818.md` -- delivery report
- `renders/sportscar_transformer_1080p_small.mp4` -- 25 MB copy for phone and web (files over 30 MB cannot be sent there)
- LAPTOP002 `E:/Work/2026-12-26-sportcar-transformer` (about 2.8 GB) -- `out/final` all PNG frames, `out/film_silent.mp4` the final picture WITHOUT sound, `out/preview.mp4` early low-resolution test. The film with sound is only in the local `renders/`
