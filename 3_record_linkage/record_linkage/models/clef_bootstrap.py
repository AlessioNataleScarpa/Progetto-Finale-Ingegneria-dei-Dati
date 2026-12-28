"""Bootstrap automatico e idempotente di Cloudflare/clef-flash quantizzato su Ollama."""

from __future__ import annotations

import logging
import shutil
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import httpx

from record_linkage.domain.errors import OllamaBootstrapError

logger = logging.getLogger(__name__)

DEFAULT_HF_REPO = "bartowski/Cloudflare_clef-flash-GGUF"
DEFAULT_HF_FILENAME = "Cloudflare_clef-flash-Q4_K_M.gguf"
DEFAULT_OLLAMA_LOCAL_MODEL = "clef-flash-local"
DEFAULT_OLLAMA_NATIVE_MODEL = "clef-flash"
DEFAULT_OLLAMA_BASE_URL = "http://localhost:11434"


@dataclass(frozen=True)
class ClefBootstrapResult:
    """Risultato dell'inizializzazione locale di Cloudflare/clef-flash."""

    active_model: str
    gguf_path: Path | None
    used_native_fallback: bool
    ollama_base_url: str


class ClefFlashBootstrapper:
    """Scarica la versione GGUF quantizzata in locale e la avvia tramite Ollama.

    Passi idempotenti:
    1. Verifica la presenza del binario `ollama`.
    2. Verifica se il server Ollama risponde; se spento lo avvia in background.
    3. Scarica il file GGUF `Q4_K_M` da Hugging Face in `.models/clef-flash/` (ignorato da Git).
    4. Genera il `Modelfile` locale e registra il modello con `ollama create`.
    5. Esegue un health check reale su `/v1/systemone`. Se il GGUF custom non espone
       la testina joint-schema di System One, esegue fallback automatico a `ollama pull clef-flash`.
    """

    def __init__(
        self,
        models_dir: str | Path,
        *,
        base_url: str = DEFAULT_OLLAMA_BASE_URL,
        hf_repo: str = DEFAULT_HF_REPO,
        hf_filename: str = DEFAULT_HF_FILENAME,
        local_model_name: str = DEFAULT_OLLAMA_LOCAL_MODEL,
        native_model_name: str = DEFAULT_OLLAMA_NATIVE_MODEL,
        startup_timeout_s: float = 25.0,
        downloader: Callable[[str, str, Path], Path] | None = None,
        runner: Callable[..., subprocess.CompletedProcess[str]] | None = None,
        which_fn: Callable[[str], str | None] = shutil.which,
        transport: httpx.BaseTransport | None = None,
        popen_fn: Callable[..., object] = subprocess.Popen,
    ) -> None:
        self.models_dir = Path(models_dir)
        self.base_url = base_url.rstrip("/")
        self.hf_repo = hf_repo
        self.hf_filename = hf_filename
        self.local_model_name = local_model_name
        self.native_model_name = native_model_name
        self.startup_timeout_s = startup_timeout_s
        self._downloader = downloader or self._default_hf_download
        self._runner = runner or self._default_run
        self._which = which_fn
        self._transport = transport
        self._popen = popen_fn

    @staticmethod
    def _default_run(
        cmd: list[str], *, check: bool = True, timeout: float | None = None
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=check,
            timeout=timeout,
        )

    @staticmethod
    def _default_hf_download(repo_id: str, filename: str, local_dir: Path) -> Path:
        try:
            from huggingface_hub import hf_hub_download
        except ImportError as exc:
            raise OllamaBootstrapError(
                "Pacchetto 'huggingface_hub' mancante. Esegui 'uv sync' in 3_record_linkage."
            ) from exc

        local_dir.mkdir(parents=True, exist_ok=True)
        logger.info("Download di %s/%s in %s ...", repo_id, filename, local_dir)
        downloaded = hf_hub_download(
            repo_id=repo_id,
            filename=filename,
            local_dir=str(local_dir),
        )
        return Path(downloaded)

    def check_ollama_binary(self) -> str:
        ollama_bin = self._which("ollama")
        if not ollama_bin:
            raise OllamaBootstrapError(
                "Ollama non e' installato o non e' nel PATH. "
                "Installa Ollama da https://ollama.com/download e riprova."
            )
        return ollama_bin

    def is_server_running(self) -> bool:
        try:
            with httpx.Client(timeout=3.0, transport=self._transport) as client:
                resp = client.get(f"{self.base_url}/api/tags")
                return resp.status_code == 200
        except httpx.HTTPError:
            return False

    def ensure_server_running(self) -> None:
        if self.is_server_running():
            return
        ollama_bin = self.check_ollama_binary()
        logger.info("Avvio daemon Ollama (%s serve)...", ollama_bin)
        try:
            self._popen(
                [ollama_bin, "serve"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                stdin=subprocess.DEVNULL,
            )
        except OSError as exc:
            raise OllamaBootstrapError(f"Impossibile avviare 'ollama serve': {exc}") from exc

        deadline = time.monotonic() + self.startup_timeout_s
        while time.monotonic() < deadline:
            if self.is_server_running():
                return
            time.sleep(0.5)
        raise OllamaBootstrapError(
            f"Ollama non ha risposto su {self.base_url} entro {self.startup_timeout_s}s."
        )

    def list_installed_models(self) -> set[str]:
        try:
            with httpx.Client(timeout=5.0, transport=self._transport) as client:
                resp = client.get(f"{self.base_url}/api/tags")
                if resp.status_code != 200:
                    return set()
                data = resp.json()
                models = data.get("models") or []
                names: set[str] = set()
                for entry in models:
                    name = str(entry.get("name") or "")
                    if name:
                        names.add(name)
                        names.add(name.split(":", 1)[0])
                return names
        except (httpx.HTTPError, ValueError):
            return set()

    def ensure_gguf_downloaded(self) -> Path:
        self.models_dir.mkdir(parents=True, exist_ok=True)
        expected = self.models_dir / self.hf_filename
        if expected.exists() and expected.stat().st_size > 0:
            logger.info("GGUF gia' presente localmente: %s", expected)
            return expected
        try:
            path = self._downloader(self.hf_repo, self.hf_filename, self.models_dir)
        except OllamaBootstrapError:
            raise
        except Exception as exc:
            raise OllamaBootstrapError(
                f"Download di {self.hf_repo}/{self.hf_filename} fallito: {exc}"
            ) from exc
        if not path.exists():
            raise OllamaBootstrapError(f"File GGUF atteso non trovato dopo il download: {path}")
        return path

    def write_modelfile(self, gguf_path: Path) -> Path:
        modelfile_path = self.models_dir / "Modelfile"
        content = "\n".join(
            [
                f"FROM {gguf_path.resolve()}",
                "PARAMETER temperature 0",
                "PARAMETER num_ctx 8192",
                "",
            ]
        )
        modelfile_path.write_text(content, encoding="utf-8")
        return modelfile_path

    def probe_systemone(self, model_name: str, *, timeout: float = 60.0) -> bool:
        """Verifica che il modello risponda davvero su /v1/systemone."""
        payload = {
            "model": model_name,
            "state": "Movie A: Inception (2010) | Movie B: Inception (2010)",
            "questions": {
                "same": {
                    "type": "noul",
                    "instructions": "Do Movie A and Movie B refer to the same film?",
                }
            },
        }
        try:
            with httpx.Client(timeout=timeout, transport=self._transport) as client:
                resp = client.post(f"{self.base_url}/v1/systemone", json=payload)
                if resp.status_code != 200:
                    logger.warning(
                        "Health check /v1/systemone fallito per '%s' (HTTP %d): %s",
                        model_name,
                        resp.status_code,
                        resp.text[:250],
                    )
                    return False
                data = resp.json()
                answers = data.get("answers")
                return isinstance(answers, dict) and "same" in answers
        except (httpx.HTTPError, ValueError) as exc:
            logger.warning("Health check /v1/systemone errore per '%s': %s", model_name, exc)
            return False

    def ensure_ready(
        self,
        *,
        skip_download_if_native_ready: bool = True,
        allow_native_fallback: bool = True,
    ) -> ClefBootstrapResult:
        """Assicura che clef-flash sia scaricato, registrato e attivo su /v1/systemone."""
        ollama_bin = self.check_ollama_binary()
        self.ensure_server_running()

        installed = self.list_installed_models()
        expected_gguf = self.models_dir / self.hf_filename
        gguf_path: Path | None = expected_gguf if expected_gguf.exists() else None

        # Fast-path if already created locally and responds on /v1/systemone
        if self.local_model_name in installed and self.probe_systemone(self.local_model_name):
            return ClefBootstrapResult(
                active_model=self.local_model_name,
                gguf_path=gguf_path,
                used_native_fallback=False,
                ollama_base_url=self.base_url,
            )

        if (
            skip_download_if_native_ready
            and self.native_model_name in installed
            and self.probe_systemone(self.native_model_name)
        ):
            return ClefBootstrapResult(
                active_model=self.native_model_name,
                gguf_path=gguf_path,
                used_native_fallback=True,
                ollama_base_url=self.base_url,
            )

        # Download quantized GGUF to local gitignored folder & create Ollama model
        gguf_path = self.ensure_gguf_downloaded()
        modelfile_path = self.write_modelfile(gguf_path)

        create_proc = self._runner(
            [ollama_bin, "create", self.local_model_name, "-f", str(modelfile_path)],
            check=False,
        )
        if create_proc.returncode == 0 and self.probe_systemone(self.local_model_name):
            return ClefBootstrapResult(
                active_model=self.local_model_name,
                gguf_path=gguf_path,
                used_native_fallback=False,
                ollama_base_url=self.base_url,
            )

        if create_proc.returncode != 0:
            logger.warning(
                "ollama create '%s' fallito (rc=%d): %s",
                self.local_model_name,
                create_proc.returncode,
                (create_proc.stderr or "")[:300],
            )

        # Controlled fallback: native Ollama manifest (supports joint-schema /v1/systemone head)
        if allow_native_fallback:
            logger.info(
                "Fallback controllato: eseguo 'ollama pull %s' per supporto nativo /v1/systemone...",
                self.native_model_name,
            )
            pull_proc = self._runner([ollama_bin, "pull", self.native_model_name], check=False)
            if pull_proc.returncode == 0 and self.probe_systemone(self.native_model_name):
                return ClefBootstrapResult(
                    active_model=self.native_model_name,
                    gguf_path=gguf_path,
                    used_native_fallback=True,
                    ollama_base_url=self.base_url,
                )
            raise OllamaBootstrapError(
                f"Ne' '{self.local_model_name}' (da {gguf_path}) ne' il fallback "
                f"'{self.native_model_name}' rispondono correttamente su /v1/systemone. "
                f"stderr pull: {(pull_proc.stderr or '')[:300]}"
            )

        raise OllamaBootstrapError(
            f"Il modello '{self.local_model_name}' creato da {gguf_path} non risponde su /v1/systemone."
        )
