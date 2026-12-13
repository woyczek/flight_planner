"""Audit a VFR refresh without publishing or rewriting the product being compared.
READS: explicit source PDFs, interpretation parameters, data/vfr-compiled.json.
WRITES: data/local/vfr-refresh/ (audit reports only; never data/vfr-compiled.json).
Compilation/publication is the separate compile_vfr.py command.
"""
import argparse
import json
import stat
from pathlib import Path
from vfr_core import compile_corpus

def _audit_directory(out,requested):
    root=(out / "local" / "vfr-refresh").absolute()
    chosen=(requested or root).absolute()
    for node in (chosen,*chosen.parents):
        try:info=node.lstat()
        except FileNotFoundError:continue
        if stat.S_ISLNK(info.st_mode) or getattr(info,'st_file_attributes',0)&0x400:raise ValueError("VFR refresh report path contains a link or junction")
    if not chosen.resolve().is_relative_to(root.resolve()):raise ValueError("VFR refresh reports must stay under data/local/vfr-refresh")
    return chosen.resolve()


def run(config_file):
    config_file = Path(config_file).resolve()
    base = config_file.parent
    config = json.loads(config_file.read_text(encoding="utf-8"))
    def resolve(value):
        p = Path(value)
        return p if p.is_absolute() else base / p
    source = resolve(config["sourceDirectory"])
    out = resolve(config.get("outputDirectory", "data"))
    interpretations = resolve(config.get("interpretationsDirectory", "interpretations"))
    target = out / "vfr-compiled.json"
    previous = json.loads(target.read_text(encoding="utf-8")) if target.exists() else None
    # This audit never reuses or writes the product cache it could be comparing.
    # Its only output family is a distinct, confined audit directory.
    reports=_audit_directory(out,resolve(config["reportDirectory"]) if config.get("reportDirectory") else None)
    new = compile_corpus(source, None, interpretations, calculation_airac=config.get("calculationAirac"), source_airac=config.get("sourceAirac"))
    reports.mkdir(parents=True, exist_ok=True)
    if new["errors"]:
        failure = reports / "refresh-errors.json"
        failure.write_text(json.dumps(new["errors"], ensure_ascii=False, indent=2), encoding="utf-8")
        raise RuntimeError(f"{len(new['errors'])} erreurs : JSON précédent conservé ; voir {failure}")
    old = {a["icao"]: a for a in previous["aerodromes"]} if previous else {}
    current = {a["icao"]: a for a in new["aerodromes"]}
    delta = {"generatedAt": new["generatedAt"], "calculationAirac": new["calculationAirac"],
             "sourceAirac": new["sourceAirac"],
             "added": sorted(current.keys() - old.keys()),
             "missingFromLocalCorpus": sorted(old.keys() - current.keys()),
             "sourceChanged": sorted(k for k in current.keys() & old.keys() if current[k]["fingerprint"] != (old[k]["fingerprint"] if "fingerprint" in old[k] else old[k]["source"]["sha256"])),
             "obsoleteInterpretations": sorted(k for k, a in current.items() if a["status"] == "obsolète"),
             "summary": new["summary"]}
    if previous and delta["missingFromLocalCorpus"] and not config.get("allowMissingAerodromes", False):
        (reports / "refresh-blocked.json").write_text(json.dumps(delta, ensure_ascii=False, indent=2), encoding="utf-8")
        raise RuntimeError("Des AD manquent au nouveau corpus ; publication refusée. Vérifier le téléchargement et refresh-blocked.json.")
    # No compiled product, history copy or geometry is written by the audit.
    dest=reports / "refresh-report.json"
    tmp=reports / "refresh-report.json.tmp"
    tmp.write_text(json.dumps(delta,ensure_ascii=False,indent=2),encoding="utf-8")
    tmp.replace(dest)
    print(json.dumps(delta, ensure_ascii=False, indent=2))
    return delta

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config", type=Path, default=Path(__file__).parent / "config.json")
    run(p.parse_args().config)
