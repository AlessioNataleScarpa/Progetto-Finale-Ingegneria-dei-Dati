"""Accesso al modello locale (Ollama), con registro di ogni chiamata.

Il registro dati/llm/chiamate.jsonl contiene prompt, risposta, token e tempi: serve a
dichiarare il costo e fa da cache, così chi rilancia una fase non ha bisogno del modello.
"""
import hashlib
import json
from pathlib import Path

import requests

URL = "http://127.0.0.1:11434"  # con "localhost" Windows perde un secondo o due per chiamata
MODELLO = "qwen3.5:4b"
MODELLO_VETTORI = "embeddinggemma"
REGISTRO = Path(__file__).resolve().parents[1] / "dati" / "llm" / "chiamate.jsonl"

_cache = None


def _registrate():
    global _cache
    if _cache is None:
        righe = REGISTRO.read_text(encoding="utf-8").splitlines() if REGISTRO.exists() else []
        _cache = {r["id"]: r for r in map(json.loads, righe)}
    return _cache


def _chiama(fase, percorso, corpo, leggi):
    chiave = hashlib.sha256(json.dumps(corpo, sort_keys=True).encode()).hexdigest()[:16]
    if chiave not in _registrate():
        risposta = requests.post(URL + percorso, json=corpo, timeout=300)
        risposta.raise_for_status()
        dati = risposta.json()
        riga = {
            "id": chiave, "fase": fase, "modello": corpo["model"],
            "input": corpo.get("prompt", corpo.get("input")), "risposta": leggi(dati),
            "token_input": dati.get("prompt_eval_count", 0), "token_output": dati.get("eval_count", 0),
            "secondi": round(dati.get("total_duration", 0) / 1e9, 2),
        }
        REGISTRO.parent.mkdir(parents=True, exist_ok=True)
        with REGISTRO.open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(riga, ensure_ascii=False) + "\n")
        _cache[chiave] = riga
    return _cache[chiave]["risposta"]


def chiedi(fase, prompt, schema):
    """Risposta del modello come dizionario conforme allo schema JSON."""
    corpo = {"model": MODELLO, "prompt": prompt, "format": schema, "stream": False, "think": False,
             "options": {"temperature": 0, "seed": 42, "num_ctx": 4096, "num_predict": 400}}
    return json.loads(_chiama(fase, "/api/generate", corpo, lambda d: d["response"]))


def vettori(fase, testi):
    """Un vettore (di lunghezza 1) per ogni testo."""
    corpo = {"model": MODELLO_VETTORI, "input": testi}
    return _chiama(fase, "/api/embed", corpo, lambda d: [[round(x, 5) for x in v] for v in d["embeddings"]])
