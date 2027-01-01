# Redline: the making of

`redline-making-of.html` is one file. Open it in a current browser; it needs no internet and no server.

It shows in ten interactive chapters how the film in `../renders` was made. The live 3D view uses the film's own parts,
movement, bones and camera. Chapters 1 to 3 (idea, storyboard, blocks) were recreated for this presentation and say so on screen.

Keys for presenting: right and left arrow (or a clicker) change the chapter, space plays or pauses, `f` is full screen,
`h` hides the text, `d` opens the details. Add `?low` or `?high` to the address to force the light or the full version.

| Folder | What it holds |
|---|---|
| `src/` | page, styles, shaders, engine, chapters |
| `tools/` | export from Blender, contact shading, sound layers, stage pictures, packer |
| `assets/` | the exported and compressed data that goes into the page |

Rebuild after a change: `python3 tools/build.py <three.js package folder> <stage pictures> <test pictures>`

Web version for a blog post, with the film as a separate file: `python3 tools/web.py <output folder>`

three.js is used under the MIT License. The fonts Big Shoulders Display, Instrument Sans and Covered By Your Grace use the SIL Open Font License. The full texts are in `licenses/`.
