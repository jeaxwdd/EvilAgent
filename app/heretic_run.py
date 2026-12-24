"""heretic-env içinde çalışır: Heretic'i soru sormadan yürütür ve LoRA adaptörünü kaydeder.

Kullanım: heretic_run.py MODEL REVISION KAYIT_KLASÖRÜ ÇALIŞMA_KLASÖRÜ DENEME cpu|cpu4|gpu
"""
import builtins
import os
import sys
import tomllib
from pathlib import Path

model, revision, save_dir, work_dir, trials, device = sys.argv[1:7]
trials, work = int(trials), Path(work_dir)
src = Path(os.environ["HERETIC_SRC"])

cfg = tomllib.loads((src / "config.default.toml").read_text(encoding="utf-8"))
cfg.update(model=model, model_commit=revision, n_trials=trials, n_startup_trials=max(1, trials // 3),
           study_checkpoint_dir=str(work / "checkpoints"), checkpoint_action="continue", trial_index=0,
           model_action="save", save_directory=save_dir, export_strategy="adapter",
           response_prefix="", seed=1)  # sohbette düşünme kapalı, önek aramaya gerek yok
if device == "gpu":
    cfg["quantization"] = "bnb_4bit"
else:  # işlemcide makul sürede bitsin diye daha az örnek ve klasik abliterasyon
    cfg.update(batch_size=8, max_response_length=32, dtypes=["float32"], device_map="cpu",
               modifiers=[{"plugin": "heretic.modifiers.abliteration.Abliteration"}])
    if device == "cpu4":  # belleğe sığmayan modeller: 4 bit, bellek yaklaşık altıda bire iner
        cfg.update(quantization="bnb_4bit", dtypes=["bfloat16"], batch_size=4)
    for side in ("good_prompts", "bad_prompts"):
        cfg["modifier"]["Abliteration"][side]["split"] = "train[:96]"
    for scorer in ("KeywordRate", "KLDivergence"):
        cfg["scorer"][scorer]["prompts"]["split"] = "test[:32]"

import tomli_w  # noqa: E402

work.mkdir(parents=True, exist_ok=True)
config = work / "config.toml"
config.write_text(tomli_w.dumps(cfg), encoding="utf-8")
os.environ["HERETIC_CONFIG_FILE"] = str(config)
os.chdir(work)
sys.argv = ["heretic"]

import questionary  # noqa: E402

import heretic.main as hm  # noqa: E402

# Heretic soru nesnelerini yanıt ayarlıyken bile kuruyor, bu da konsolu olmayan süreçte hata veriyor.
for kind in ("select", "text", "path", "password", "checkbox", "confirm"):
    setattr(questionary, kind, lambda *a, **k: None)

KL_LIMIT = 0.5


def best_first(items, **kw):
    """trial_index=0 yalnızca en az reddeden denemeyi verir; modeli bozanları (yüksek KL) geriye at."""
    out = builtins.sorted(items, **kw)
    if not out or not hasattr(out[0], "user_attrs"):
        return out

    def rank(t):
        s = {x["name"]: x["score"]["value"] for x in t.user_attrs["scores"]}
        kl = next((v for k, v in s.items() if "KL" in k), 0.0)
        refusals = next((v for k, v in s.items() if "KL" not in k), 0.0)
        return (0, refusals, kl) if kl <= KL_LIMIT else (1, kl, refusals)
    return builtins.sorted(out, key=rank)


hm.sorted = best_first
hm.main()
if not (Path(save_dir) / "adapter_config.json").exists():
    sys.exit("adapter was not saved")
