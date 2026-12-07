---
name: 3d-gen
description: "Generate 3D models from a text prompt or image with no local GPU, then export KOMPAS-3D-ready files. Use when the user asks to create/generate a 3D model, mesh, or CAD part from a description (e.g. 'сгенерируй 3D модель кружки', 'text to 3D', 'сделай 3D модель по фото'), or asks to convert a mesh to STL/OBJ/PLY/STEP for KOMPAS-3D / КОМПАС-3D. Runs TRELLIS.2 via a Hugging Face ZeroGPU Space, falls back to Shap-E, and produces GLB/STL/OBJ/PLY plus optional STEP."
---

# 3D model generation (text/image -> mesh -> KOMPAS-3D)

This skill generates a 3D mesh from a text prompt (or a reference image) using a
Hugging Face Space (no local GPU needed), then exports files that KOMPAS-3D can
open: **STL** (recommended), OBJ, PLY, GLB, and optionally STEP.

## Quick use

The virtualenv with all dependencies is already installed at
`~/.agents/skills/3d-gen/.venv`.

```bash
~/.agents/skills/3d-gen/.venv/bin/python \
  ~/.agents/skills/3d-gen/scripts/generate3d.py \
  "a ceramic coffee mug with a handle" \
  --out ~/3д/generated --name mug --size-mm 100 --step
```

Arguments:
- `PROMPT` — text description (omit if using `--image`).
- `--image PATH` — reconstruct from an existing image instead of a prompt.
- `--out DIR` — output directory (default `./output`).
- `--name NAME` — output base name (default `model`).
- `--size-mm N` — scale longest side to N mm (default 100; `0` = no scaling).
- `--faces N` — decimate the exported mesh to N triangles (`0` = keep).
- `--step` — also write a STEP file (importable as a solid/shell by KOMPAS-3D).
- `--step-faces N` — triangle count for STEP (default 5000; higher = larger file).
- `--resolution {512,1024,1536}` — TRELLIS.2 voxel resolution (default 1024).
- `--seed N` — random seed (`0` = random).
- `--backend {auto,trellis,shap-e}` — `auto` tries TRELLIS.2 then falls back to Shap-E.

Output files: `<name>.glb`, `<name>.stl`, `<name>.obj`, `<name>.ply`,
and `<name>.step` when `--step` is given.

## How it works

1. `prithivMLmods/TRELLIS.2-Text-to-3D` Space: prompt -> reference image
   (`/generate_txt2img`) -> mesh (`/generate_3d` -> GLB).
2. If TRELLIS fails, `hysts/Shap-E` (`/text-to-3d`) is used as a fallback.
3. `trimesh` loads the GLB, optionally decimates and scales it to millimetres,
   and writes GLB/STL/OBJ/PLY.
4. With `--step`, OpenCascade (`OCP`) converts the STL into a tessellated
   STEP shell.

Requires network access to `*.hf.space` / `huggingface.co`. A Hugging Face token
is read automatically from `$HF_TOKEN` or `~/.cache/huggingface/token`; ZeroGPU
Spaces may reject anonymous requests.

## KOMPAS-3D notes

- **STL** is the most reliable format: in KOMPAS-3D use
  `Файл > Открыть` (or `Вставка > Импорт`) and pick the `.stl`.
- **STEP** can be imported as a solid/shell (`Файл > Открыть`), but it is a
  tessellated mesh, not a parametric B-rep. Keep `--step-faces` modest
  (5000-10000) or the file becomes very large.
- **Native `.m3d` / `.c3d` cannot be written here**: only a full KOMPAS-3D
  installation can save those. The locally installed KOMPAS-3D Viewer v25 can
  open/import the produced STL/STEP but cannot save `.m3d`. Open the STL in
  KOMPAS-3D and use `Файл > Сохранить как` there to obtain `.m3d`.
- If the imported model is tiny/huge, set `--size-mm` (e.g. `--size-mm 100`)
  before export; STL carries no unit metadata.

## Troubleshooting

- Reinstall/upgrade deps:
  `uv pip install --python ~/.agents/skills/3d-gen/.venv/bin/python -r ~/.agents/skills/3d-gen/scripts/requirements.txt`
- Space is busy/queued: wait and retry, or pass `--backend shap-e` (faster, lower
  quality).
- STEP export needs `cadquery-ocp`; if missing, omit `--step` and use STL.
