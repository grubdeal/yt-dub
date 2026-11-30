"""Offline machine translation via argostranslate.

argostranslate needs language packages installed once, e.g.:
    python -m pipeline.translate --install en ru

Swap this module out for any MT API if you want better quality and have
network access to spare (DeepL, Google Translate, etc.) — the rest of the
pipeline only depends on `translate(text, src, tgt) -> str`.
"""
import argostranslate.package
import argostranslate.translate


def ensure_language_pair(src: str, tgt: str):
    installed = argostranslate.translate.get_installed_languages()
    have = any(
        l.code == src and any(t.code == tgt for t in l.translations_to)
        for l in installed
    )
    if have:
        return
    argostranslate.package.update_package_index()
    available = argostranslate.package.get_available_packages()
    match = next(
        (p for p in available if p.from_code == src and p.to_code == tgt), None
    )
    if match is None:
        raise RuntimeError(f"No argostranslate package for {src} -> {tgt}")
    path = match.download()
    argostranslate.package.install_from_path(path)


def translate(text: str, src: str, tgt: str) -> str:
    if not text.strip() or src == tgt:
        return text
    ensure_language_pair(src, tgt)
    return argostranslate.translate.translate(text, src, tgt)


if __name__ == "__main__":
    import sys

    if len(sys.argv) == 3 and sys.argv[1] == "--install":
        pass  # placeholder for a future standalone installer CLI
    else:
        print(__doc__)
