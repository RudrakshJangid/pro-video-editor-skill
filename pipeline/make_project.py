"""Build pipeline/projects/stocks_reel/project.json from the hand-authored plan."""
import json, os, sys, importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
spec = importlib.util.spec_from_file_location("plan", os.path.join(HERE, "plan_v1.py"))
plan = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plan)

TR = json.load(open(os.path.join(HERE, "transcript_raw.json")))
words = [{"text": w["w"].strip(), "s": w["s"], "e": w["e"]}
         for s in TR["segments"] for w in s["words"]]

proj = {
    "name": "2 STOCKS SOLD — kinetic reel",
    "version": 1,
    "w": 1080, "h": 1920, "fps": 30,
    "preroll": plan.PREROLL, "endcard": plan.ENDCARD,
    "media": {"video": "lv_0_20231223114159.mp4"},
    "fonts": {"display": "Anton-Regular.ttf", "cond": "BebasNeue-Regular.ttf",
              "script": "Caveat-VF.ttf", "mono": "SpaceMono-Regular.ttf",
              "monob": "SpaceMono-Bold.ttf", "heavy": "ArchivoBlack-Regular.ttf"},
    "style": {"condense": 0.86, "tracking": 0.05, "word_gap": 34,
              "caption_size": 196, "caption_offset": [0, 0]},
    "grade": {"contrast": 1.20, "brightness": -0.038, "saturation": 1.00, "gamma": 1.00,
              "temp": 1.0, "crush": 1.0, "grain": 4, "vignette": 4.7, "sharpen": 0.55},
    "audio": {"music": "Cutting It Close - DJ Freedem.mp3", "music_start": 12.0,
              "music_gain_db": -13.5, "use_drop": True, "drop_at": 43.30, "drop_src": 86.0,
              "duck_db": 13.0, "vo_gain_db": 0.0, "presence": 2.8, "comp": 3.2,
              "sfx_gain_db": 0.0, "pops": True, "master_gain_db": 4.2},
    "brand": {"handle": "", "position": "tr", "opacity": 0.75, "cta": "FOLLOW FOR MORE"},
    "output": {"crf": 19, "preset": "veryfast", "abitrate": "192k", "size": [1080, 1920]},
    "words": words,
    "segments": plan.SEGMENTS,
    "screens": plan.SCREENS,
    "cards": plan.CARDS,
    "graphics": plan.GRAPHICS,
    "flashes": [{"t": f["t"], "dur": f["dur"], "color": list(f["color"]), "a": f["a"]}
                for f in plan.FLASHES],
    "sfx": plan.SFX,
    "pop_files": plan.POP_FILES,
}

out_dir = os.path.join(HERE, "projects", "stocks_reel")
os.makedirs(out_dir, exist_ok=True)
json.dump(proj, open(os.path.join(out_dir, "project.json"), "w"), indent=1)
print("wrote", os.path.join(out_dir, "project.json"),
      "segments", len(proj["segments"]), "screens", len(proj["screens"]),
      "cards", len(proj["cards"]), "words", len(words))
