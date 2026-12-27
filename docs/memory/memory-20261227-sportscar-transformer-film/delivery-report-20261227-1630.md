# Delivery Report: Redline, the interactive making-of page

**Date**: 2026-12-27 16:30
**Checkout / branch**: /workspace/2026-12-26-sportcar-transformer / main
**Confirmed understanding**: One interactive HTML page (Three.js) that shows a mixed audience, step by step, how the sports-car-to-robot film was made, like a film studio's making-of. About ten chapters with the same robot in one continuous 3D scene, big screen first with a lighter phone mode, one file under 50 MB that runs without internet, the film embedded, short simple English plus a Details button, credit "Directed by Raymond" and "Made with Blender and AI", title "Redline". Recreated steps are labeled as recreated. LAPTOP002 for rendering only. No changes to the film, no installs, no publishing, commit or push without a yes.

## 1. Outcome
`making-of/redline-making-of.html` is finished: one file, 29.6 MB, ten chapters (Idea, Storyboard, Blocks, Clay, Bones, Movement, Paint, Light, Storm, The film). It uses the film's own 478 parts, 47 bones, movement, camera, street picture and five sound layers. Visitors can turn the model, slide between car and robot, pull it apart, tap a part, bend the skeleton, wave, change the paint, switch lights, stomp and stop time, mute sound tracks, compare real render stages, and watch the film.

## 2. Files changed
All new, uncommitted:
- `making-of/redline-making-of.html` -- the finished page
- `making-of/src/` -- page, styles, shaders, engine, chapters
- `making-of/tools/` -- Blender export, contact shading, sound layers, stage pictures, packer
- `making-of/assets/` -- exported and compressed data (21 MB)
- `making-of/licenses/`, `making-of/README.md` -- license texts, how to present and rebuild
- `docs/memory/memory-20261227-sportscar-transformer-film.md` -- memory file updated
- `docs/memory/memory-20261227-sportscar-transformer-film/` -- this report, and the earlier skill usage report

Not to be committed: `src/__pycache__/` (left by my script runs).

## 3. Decisions made on your behalf
| # | Decision point | Choice | Why | Rejected options |
|---|---|---|---|---|
| 1 | Route | Export the real scene, build a custom Three.js engine, test in Chrome, self-review | The real data makes the story believable | Pre-rendered videos only; a simple model viewer |
| 2 | Chapters | Ten, always the same robot, no page breaks | It feels like one continuous shot, like the film | Separate scenes per chapter |
| 3 | Honesty labels | Chapters 1 to 3 say "Recreated for this presentation", 4 to 10 say "From the real film files" | You confirmed recreated steps must not look like original pre-film work | One general note at the end |
| 4 | Sketches | The real 3D model is drawn as pencil, live | It can be turned, and it matches the film exactly | Drawn or generated still pictures |
| 5 | Look | Pencil paper for chapters 1 and 2, then dark studio, then the city; red accent, rev-counter chapter bar | "Redline" is the red zone of a rev counter | Standard slides or a scrolling page |
| 6 | Stage pictures | 13 pictures rendered on LAPTOP002 | Shows the real film renderer beside the live view | Only live 3D |
| 7 | City in the live view | One round picture of the real street around the robot | The full city has 4.2 million polygons, too heavy for a page | A simplified city |
| 8 | Embedded film | 1080p, 14 MB | Keeps the file under 50 MB | The 1440p master |
| 9 | Phone and slow devices | Lighter mode, and picture quality drops by itself when slow | One file for all devices | A separate phone page |
| 10 | No 3D support | Shows a message and the film | Nobody sees an empty page | Nothing |
| 11 | Speed test | 6.8 MB copy without film and sound on LAPTOP002 | The connection is slow; the 3D part is the same | Sending the full page; not measuring |
| 12 | Texts corrected after checking the scripts | Lens stays wide (21 to 32 mm); edges are cut, not round; the robot stands 6.7 m, not 6.9 m; paint has a metallic color and clear coat, no flakes; sparks follow parts that lock or grind | The first drafts were not exact | Leaving them |
| 13 | Licenses | Notices inside the page and full texts in a folder | three.js and the fonts require it when shared | Only a mention in the readme |

## 4. Surprises and how they were read
- Fast clicks on two light switches undid the first one. Fixed; all five now stay as set.
- A sound problem could have stopped the stomp animation. It now runs without sound too.
- The first speed test showed 6 pictures per second in chapter 7 at 4K. Measuring each frame to the end showed about 100, so the first number came from the test method.

## 5. Verification
- All ten chapters on the last full pass of the page: no console errors, no internet requests. It was run on the final file.
- Real mouse and keys: tapping a part, turning, dragging a joint, dragging the time line, arrow keys, page keys, Home, End, space, `h`.
- Controls: paint, material filter, wire mesh, pull apart, wave, light switches, stomp, play with sound, film window, details, real-render viewer, hide text.
- Sizes viewed: 1920x1080, 1440x810, 1366x700, 960x540, phone upright and on its side.
- Sound layers add up to the film sound (largest difference 1.1e-15). Play with sound ran at about film speed.
- Without WebGL 2: message and film appear.
- Speed on the RTX 4080 laptop, real graphics card: at 4K about 10 ms per frame (median, chapters 2, 7, 8 and 9); one-time pauses up to 0.24 s when a chapter first opens. At 1920x1080 the slowest chapter gave 103 pictures per second with the simpler counting method.
- LAPTOP002: file checksums matched, no process of mine left, connection closed.

## 6. Risks, weak spots, and what was not done
- **Heat**: LAPTOP002 peaked at 89 °C during the stage pictures, one degree under the agreed stop limit. The large street picture ran 72 s without a temperature check in between, so the agreed pause at 83 °C came late there. The speed test, which ran without a frame limit, ended at 85 °C.
- **Not tested on a real phone or tablet**, only at phone size in desktop Chrome. Not tested in Safari, Firefox or Edge.
- **The full 29.6 MB page was not run on a real graphics card**; the copy tested there had the same 3D but no film and no sound, and was slightly older.
- **I cannot hear.** The sound was measured only. Listen once before you present.
- Full screen, reduced motion and a real clicker were not tested; page up and page down keys, which many clickers send, were.
- Some messaging apps block HTML files or open them in a limited viewer. Presenting from a laptop is safest.
- The last picture resolution of the street background is limited, so a very close zoom looks soft.
- The hand-drawn look is a matter of taste and needs your eye.

## 7. Things invented
- `making-of/tools/*` -- keep, needed to rebuild the page
- `making-of/assets/ao_raw.bin.gz` -- unsmoothed contact shading -- keep, small, input of the smoothing script
- Chrome test driver and speed test scripts -- temp folder, and copies in the `web` folder on LAPTOP002 -- discard
- LAPTOP002 `E:\Work\2026-12-27-making-of-page` -- job folder with the stage pictures -- keep

## 8. Ideas to fix or improve later
- Spoken narration, or a mode that plays all chapters by itself
- A public web address for the page
- A German or Chinese version

## 9. Where to start your review
1. Open `making-of/redline-making-of.html` in Chrome, full screen, and step through with the right arrow key -- first impression
2. Chapters 1 to 3 -- the recreated part and the pencil look
3. Chapter 9 Stomp and chapter 10 Play with sound, with speakers on

## 10. Waiting for your yes
- Proposed commit message: `feat: add interactive making-of page for the film`
- Pending: commit and push to the public GitHub repository (about 50 MB, without `src/__pycache__/`)
