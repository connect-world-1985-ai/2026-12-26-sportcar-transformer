# Delivery Report: Sports car to giant robot, one continuous shot

**Date**: 2026-12-27 08:18
**Checkout / branch**: /workspace/2026-12-26-sportcar-transformer / not a git repository
**Confirmed understanding**: A 15-20 second film in a single take (no cuts, fades or hidden swaps), 1080p or better, 24 fps, with sound. An original deep red sports car drives down a rainy neon street at night, visibly unfolds part by part and ends as a giant robot with glowing blue eyes in a hero pose. Everything is built by script in Blender and rendered on LAPTOP002. No copied franchise character, logo or car brand; no installs; nothing published or committed.

## 1. Outcome
A finished 20-second film: 2560x1440, 24 fps, 480 frames, H.264 with stereo sound, 67 MB. One camera move from start to end. The Blender scene file and all scripts are included.

## 2. Files changed
All files are new.
- `renders/sportscar_transformer_1440p.mp4` -- the film
- `renders/sportscar_transformer.blend` -- the complete scene (86 MB, Blender 5.2)
- `renders/sportscar_transformer_1080p_small.mp4` -- smaller 1080p copy for phone and web
- `renders/poster.jpg` -- still from the final pose
- `renders/preview_lowres_with_sound.mp4`, `renders/final_frame_0005.jpg` -- early previews, replaced by the film
- `src/` -- scripts: modelling (`geo`, `car`, `robot`, `skel`, `city`, `materials`), movement and camera (`rig`, `build`), effects (`fx`), scene, render, encode and save (`shot`, `common`, `render`, `encode`, `save_blend`), sound (`events`, `sound`), tests (`t_*`)
- `docs/memory/` -- project notes and this report

## 3. Decisions made on your behalf
| # | Decision point | Choice | Why | Rejected options |
|---|---|---|---|---|
| 1 | How to build the models | All geometry by Python script, every car panel a separate solid part with its own place on the robot | Needed for a real part-by-part change with no swap | Downloaded models; blending one shape into another |
| 2 | Robot head | Race-helmet shape with a wraparound visor | The first version looked too much like a famous franchise robot | Keeping the first head |
| 3 | Resolution | 2560x1440 | 4K appeared to overflow the video memory: noise removal dropped out and frames took 50-105 s | 4K; 1080p |
| 4 | Length and timing | 20 s: fist lands at 8.2 s, stomp at 14.1 s, fist clench at 16.6 s | Uses the full agreed length and gives the change enough time to read | A shorter 15 s cut |
| 5 | Flying panels | Carried by telescopic arms | Otherwise panels looked disconnected in the air | Free-floating panels |
| 6 | Haze | Separate fog layer added in compositing | The first method gave hard edges around smoke and outlines against the sky | Mist pass |
| 7 | Light on robot, smoke and rain | Extra lights that affect only those | Lights strong enough for the robot blew out the wet road | Lights that affect everything |
| 8 | Final look | Slightly darker exposure and weaker film lights than the preview | Reds were washed out and smoke turned white | Preview lighting |
| 9 | Render setup | Two processes at once, 72 samples per pixel | Fit in memory (6.9 of 12.3 GB) | One process |
| 10 | Faulty frames | Re-rendered 13 frames and replaced them; originals kept on LAPTOP002 | The rain vanished in 11 of them | Delivering with the fault; rendering all 480 again |
| 11 | Sound level | Lowered by 1.5 dB | Compressed sound peaked at exactly 0 dB | Leaving it |

## 4. Surprises and how they were read
- **Rain vanished in single frames** (171, 181, 187, 198, 199, 267, 307, 339, 345, 375, 420). Two of them were compared pixel by pixel with a new render: only the rain was missing. It did not come back with Blender's "persistent data" setting off, so that setting is the likely cause, not a proven one. It is now off by default in `src/render.py`.
- **The app stopped twice during the work.** The preview render on LAPTOP002 had finished anyway and was used.
- **A relative path made Blender write to `C:\out`** early on. Only my own 4 images were in it; I removed them and the then-empty folder. All later output went to the job folder on E:.

## 5. Verification
- `ffprobe` / full decode of the MP4 -- 2560x1440, 24 fps, 480 frames, 20.00 s, stereo sound, no errors
- `src/t_pops.py` -- 0 suspicious parts of 406; largest camera step 0.26 m per frame, so no cut
- Picture-change scan of all frames (before the 13 frames were replaced) -- one sudden change, the stomp at frame 339, looked at and intended
- `src/t_rain_check.py` on the final MP4 -- the 11 faulty frames now have rain. It still lists frame 340 and some frames before 90. Frame 340 visibly has full rain, and a second scan that works differently does not list it
- Replaced frame 198 scored lower than its neighbours in the raindrop test; looked at side by side, its rain is normal
- Still images every half second plus close-ups of key moments -- looked at. I cannot watch the film in motion
- `.blend` opened without the scripts on LAPTOP002 -- 3046 objects, no missing files, frame 240 renders correctly
- LAPTOP002 -- render ran on the RTX 4080, session 1, not as administrator

## 6. Risks, weak spots, and what was not done
- **Sound was only measured, not heard.** It is fully synthetic.
- **Rain in roughly the first 90 frames could not be tested.** The fast camera blurs it until it is barely visible, so a missing frame there should not be noticeable either.
- Frame 1 has slightly sharper rain than the frames after it.
- During the change some parts pass close to or through each other inside the body. No clear case stood out in the stills, but there was no automatic test for it.
- No code review was done; the scripts are dense and written for this one film.

## 7. Things invented
- `src/t_pops.py` -- finds parts that jump between frames -- keep
- `src/t_rain_dump.py` + `src/t_rain_check.py` -- work out where each raindrop should be and check it is there -- keep
- Small helper scripts in the temporary session folder -- discard, not needed again

## 8. Ideas to fix or improve later
- 4K version, by upscaling or by a scene that needs less memory
- Recorded sound effects in place of the synthetic ones
- Vertical version for phones (needs its own camera framing and a new render)

## 9. Where to start your review
1. `renders/sportscar_transformer_1440p.mp4` with sound -- the result, and the sound needs a human ear
2. Seconds 5 to 12 at slow speed -- the change itself
3. `src/rig.py` -- timing and camera, if you want something moved

## 10. Waiting for your yes
- Nothing. This is not a git repository, so there is nothing to commit, and nothing needs deleting.
- Left on LAPTOP002: `E:\Work\2026-12-26-sportcar-transformer` (about 2.8 GB, all frames as PNG).
