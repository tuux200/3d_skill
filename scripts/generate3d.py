#!/usr/bin/env python3
"""
Text/Image -> 3D mesh generator (no local GPU required).

Pipeline:
  text prompt --(TRELLIS.2 Space text2img)--> image
              --(TRELLIS.2 Space image2mesh)--> GLB
  GLB --(trimesh)--> scaled GLB / STL / OBJ / PLY
  STL --(OCP, optional)--> STEP (importable by KOMPAS-3D)

Fallback text-to-3D backend: hysts/Shap-E.

The STL output is directly importable by KOMPAS-3D ("Файл > Открыть" or
"Вставка > Импорт"). Native .m3d/.c3d can only be written by a full
KOMPAS-3D installation (the installed KOMPAS-3D Viewer cannot save .m3d).
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys
import time
from pathlib import Path

DEFAULT_TRELLIS_SPACE = "prithivMLmods/TRELLIS.2-Text-to-3D"
DEFAULT_SHAPE_SPACE = "hysts/Shap-E"


def log(msg: str) -> None:
    print(f"[3d-gen] {msg}", flush=True)


def get_token() -> str | None:
    tok = os.environ.get("HF_TOKEN") or os.environ.get("HUGGING_FACE_HUB_TOKEN")
    if tok:
        return tok.strip()
    p = Path.home() / ".cache" / "huggingface" / "token"
    if p.is_file():
        return p.read_text().strip() or None
    return None


def make_client(space: str, token: str | None):
    from gradio_client import Client

    log(f"connecting to Space: {space}")
    return Client(space, token=token, verbose=False)


def _pick_glb(result) -> str | None:
    """Extract a .glb/.ply/.obj path from a nested gradio result."""
    candidates: list[str] = []

    def walk(x):
        if isinstance(x, str):
            candidates.append(x)
        elif isinstance(x, dict):
            for v in x.values():
                walk(v)
        elif isinstance(x, (list, tuple)):
            for v in x:
                walk(v)

    walk(result)
    for ext in (".glb", ".ply", ".obj"):
        for c in candidates:
            if c.lower().endswith(ext) and os.path.isfile(c):
                return c
    for c in candidates:
        if os.path.isfile(c):
            return c
    return None


def trellis_text_to_glb(prompt: str, token: str | None, seed: int,
                        resolution: str, decimation: int) -> str:
    from gradio_client import handle_file

    c = make_client(DEFAULT_TRELLIS_SPACE, token)
    log("generating reference image from prompt ...")
    image = c.predict(prompt, api_name="/generate_txt2img")
    log(f"reference image: {image}")
    log("reconstructing 3D (TRELLIS.2) ... this can take 1-3 min")
    result = c.predict(
        handle_file(image), seed, resolution, decimation, 1024,
        7.5, 0.7, 12, 5.0,        # sparse-structure guidance
        7.5, 0.5, 12, 3.0,        # shape
        1.0, 0.0, 12, 3.0,        # texture
        api_name="/generate_3d",
    )
    glb = _pick_glb(result)
    if not glb:
        raise RuntimeError(f"no mesh file in TRELLIS result: {result!r}")
    return glb


def trellis_image_to_glb(image: str, token: str | None, seed: int,
                         resolution: str, decimation: int) -> str:
    from gradio_client import handle_file

    c = make_client(DEFAULT_TRELLIS_SPACE, token)
    log("reconstructing 3D from image (TRELLIS.2) ...")
    result = c.predict(
        handle_file(image), seed, resolution, decimation, 1024,
        7.5, 0.7, 12, 5.0,
        7.5, 0.5, 12, 3.0,
        1.0, 0.0, 12, 3.0,
        api_name="/generate_3d",
    )
    glb = _pick_glb(result)
    if not glb:
        raise RuntimeError(f"no mesh file in TRELLIS result: {result!r}")
    return glb


def shape_e_text_to_glb(prompt: str, token: str | None, seed: int) -> str:
    c = make_client(DEFAULT_SHAPE_SPACE, token)
    log("reconstructing 3D (Shap-E fallback) ...")
    result = c.predict(prompt, seed, 15.0, 64, api_name="/text-to-3d")
    glb = _pick_glb(result)
    if not glb:
        raise RuntimeError(f"no mesh file in Shap-E result: {result!r}")
    return glb


def load_mesh(path: str):
    import trimesh

    log(f"loading mesh: {path}")
    obj = trimesh.load(path, force="scene")
    if isinstance(obj, trimesh.Scene):
        if len(obj.geometry) == 0:
            raise RuntimeError("scene has no geometry")
        mesh = obj.to_geometry() if hasattr(obj, "to_geometry") else obj.dump(concatenate=True)
    else:
        mesh = obj
    if not isinstance(mesh, trimesh.Trimesh):
        raise RuntimeError(f"unsupported mesh object: {type(mesh)}")
    log(f"mesh: {len(mesh.vertices)} verts, {len(mesh.faces)} faces")
    return mesh


def scale_to_mm(mesh, size_mm: float):
    if size_mm and size_mm > 0:
        ext = float(mesh.extents.max())
        if ext > 0:
            f = size_mm / ext
            mesh.apply_scale(f)
            log(f"scaled by {f:.4f} (longest side = {size_mm:g} mm)")
    return mesh


def export_mesh(mesh, out_dir: Path, name: str) -> dict[str, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs: dict[str, Path] = {}
    for ext in ("glb", "stl", "obj", "ply"):
        p = out_dir / f"{name}.{ext}"
        mesh.export(p)
        outputs[ext] = p
        log(f"wrote {p} ({p.stat().st_size/1e6:.2f} MB)")
    return outputs


def export_step_from_stl(stl_path: Path, step_path: Path, faces: int) -> Path:
    """Convert a mesh STL to a tessellated STEP shell using OpenCascade (OCP)."""
    import trimesh

    tmp_stl = stl_path
    if faces and faces > 0:
        m = trimesh.load(str(stl_path), force="mesh")
        if len(m.faces) > faces:
            log(f"decimating to {faces} faces for STEP ...")
            m = m.simplify_quadric_decimation(face_count=faces)
            tmp_stl = stl_path.with_name(stl_path.stem + f"_{faces}.stl")
            m.export(tmp_stl)

    from OCP.StlAPI import StlAPI_Reader
    from OCP.TopoDS import TopoDS_Shape
    from OCP.STEPControl import STEPControl_Writer, STEPControl_AsIs
    from OCP.IFSelect import IFSelect_RetDone

    log("converting mesh -> STEP (OpenCascade) ...")
    reader = StlAPI_Reader()
    shape = TopoDS_Shape()
    if not reader.Read(shape, str(tmp_stl)):
        raise RuntimeError("failed to read STL for STEP conversion")
    writer = STEPControl_Writer()
    if writer.Transfer(shape, STEPControl_AsIs) != IFSelect_RetDone:
        raise RuntimeError("failed to transfer shape to STEP writer")
    if writer.Write(str(step_path)) != IFSelect_RetDone:
        raise RuntimeError("failed to write STEP file")
    log(f"wrote {step_path} ({step_path.stat().st_size/1e6:.2f} MB)")
    if tmp_stl != stl_path and tmp_stl.exists():
        tmp_stl.unlink()
    return step_path


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate a 3D model from a text prompt or image.")
    ap.add_argument("prompt", nargs="?", help="text description of the model")
    ap.add_argument("--image", help="use an existing image instead of a text prompt")
    ap.add_argument("--out", default="output", help="output directory (default: output)")
    ap.add_argument("--name", default="model", help="output base name (default: model)")
    ap.add_argument("--seed", type=int, default=0, help="random seed (0 = random)")
    ap.add_argument("--resolution", choices=["512", "1024", "1536"], default="1024")
    ap.add_argument("--decimation", type=int, default=150000,
                    help="triangle target for the generated GLB (default 150000)")
    ap.add_argument("--size-mm", type=float, default=100.0,
                    help="scale longest side to this many mm (0 = no scaling, default 100)")
    ap.add_argument("--faces", type=int, default=0,
                    help="decimate STL/OBJ/PLY/GLB to this many faces (0 = keep)")
    ap.add_argument("--step", action="store_true", help="also export STEP (KOMPAS-3D import)")
    ap.add_argument("--step-faces", type=int, default=5000,
                    help="face count for STEP export (default 5000)")
    ap.add_argument("--backend", choices=["auto", "trellis", "shap-e"], default="auto")
    ap.add_argument("--keep-glb-source", action="store_true")
    args = ap.parse_args()

    if not args.prompt and not args.image:
        ap.error("provide a prompt or --image")
    if args.image and not os.path.isfile(args.image):
        ap.error(f"image not found: {args.image}")

    token = get_token()
    if token:
        log("Hugging Face token found")
    else:
        log("warning: no HF token; ZeroGPU Spaces may reject the request")

    t0 = time.time()
    glb_src = None
    try:
        if args.image:
            glb_src = trellis_image_to_glb(args.image, token, args.seed,
                                           args.resolution, args.decimation)
        elif args.backend in ("auto", "trellis"):
            try:
                glb_src = trellis_text_to_glb(args.prompt, token, args.seed,
                                              args.resolution, args.decimation)
            except Exception as e:
                if args.backend == "trellis":
                    raise
                log(f"TRELLIS failed ({e}); falling back to Shap-E")
                glb_src = shape_e_text_to_glb(args.prompt, token, args.seed)
        else:
            glb_src = shape_e_text_to_glb(args.prompt, token, args.seed)
    except Exception as e:
        log(f"ERROR during generation: {e}")
        return 1

    log(f"mesh generated in {time.time()-t0:.1f}s: {glb_src}")

    out_dir = Path(args.out).expanduser().resolve()
    mesh = load_mesh(glb_src)

    if args.faces and args.faces > 0 and len(mesh.faces) > args.faces:
        log(f"decimating to {args.faces} faces ...")
        mesh = mesh.simplify_quadric_decimation(face_count=args.faces)

    mesh = scale_to_mm(mesh, args.size_mm)
    outputs = export_mesh(mesh, out_dir, args.name)

    if args.step:
        try:
            step = export_step_from_stl(outputs["stl"], out_dir / f"{args.name}.step",
                                        args.step_faces)
            outputs["step"] = step
        except Exception as e:
            log(f"STEP export failed: {e}")

    if not args.keep_glb_source:
        try:
            if os.path.dirname(glb_src).startswith("/tmp/gradio"):
                pass  # gradio cache cleans itself
        except Exception:
            pass

    print()
    log("DONE. Files:")
    for ext, p in outputs.items():
        log(f"  {ext.upper():4s} {p}")
    print()
    print("KOMPAS-3D: Файл > Открыть (или Вставка > Импорт) -> выберите .stl")
    print("           (STEP/IGES/OBJ тоже поддерживаются; .m3d сохраняется только")
    print("            полной версией КОМПАС-3D, не Viewer'ом).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
