"""CLI per scaricare Cloudflare/clef-flash quantizzato (GGUF) e avviarlo con Ollama."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from record_linkage.models.clef_bootstrap import (  # noqa: E402
    DEFAULT_HF_FILENAME,
    DEFAULT_HF_REPO,
    DEFAULT_OLLAMA_BASE_URL,
    ClefFlashBootstrapper,
)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")
    base_dir = Path(__file__).resolve().parents[1]
    default_models_dir = base_dir / ".models" / "clef-flash"

    parser = argparse.ArgumentParser(
        description="Scarica Cloudflare/clef-flash GGUF in locale e inizializza Ollama."
    )
    parser.add_argument("--models-dir", type=Path, default=default_models_dir)
    parser.add_argument("--base-url", default=DEFAULT_OLLAMA_BASE_URL)
    parser.add_argument("--hf-repo", default=DEFAULT_HF_REPO)
    parser.add_argument("--hf-filename", default=DEFAULT_HF_FILENAME)
    parser.add_argument(
        "--force-local-gguf",
        action="store_true",
        help="Scarica sempre il GGUF locale anche se clef-flash nativo e' gia' presente su Ollama.",
    )
    args = parser.parse_args()

    bootstrapper = ClefFlashBootstrapper(
        models_dir=args.models_dir,
        base_url=args.base_url,
        hf_repo=args.hf_repo,
        hf_filename=args.hf_filename,
    )
    result = bootstrapper.ensure_ready(
        skip_download_if_native_ready=not args.force_local_gguf
    )
    print(
        f"clef-flash pronto!\n"
        f"  modello Ollama attivo: {result.active_model}\n"
        f"  file GGUF locale:      {result.gguf_path}\n"
        f"  fallback nativo:       {result.used_native_fallback}\n"
        f"  endpoint:              {result.ollama_base_url}/v1/systemone"
    )


if __name__ == "__main__":
    main()
