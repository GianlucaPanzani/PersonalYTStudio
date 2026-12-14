"""Client Ollama sincrono per il worker locale."""
import httpx
from pydantic import ValidationError
from studio.core import ErrorCode, StudioError
from .prompts import messages


class Ollama:
    def __init__(self, settings, *, transport=None, timeout=180):
        self.model = settings.ollama_model
        if "cloud" in self.model.lower() or "/" in self.model:
            raise StudioError(ErrorCode.INVALID_INPUT, "Usare un modello locale.")
        self.http = httpx.Client(base_url=str(settings.ollama_url), transport=transport,
                                 timeout=httpx.Timeout(timeout, connect=4), trust_env=False,
                                 follow_redirects=False)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.http.close()

    def _request(self, endpoint, payload=None):
        try:
            response = (self.http.get(endpoint) if payload is None
                        else self.http.post(endpoint, json=payload))
            response.raise_for_status()
            body = response.json()
            if not isinstance(body, dict) or "error" in body:
                raise ValueError
            return body
        except (httpx.ConnectError, httpx.ConnectTimeout) as exc:
            raise StudioError(ErrorCode.MODEL_UNAVAILABLE,
                              "Ollama non raggiungibile. Verifica che sia in esecuzione.",
                              retryable=True) from exc
        except (httpx.HTTPError, ValueError) as exc:
            raise StudioError(ErrorCode.MODEL_UNAVAILABLE,
                              "Verifica Ollama e il modello installato.", retryable=True) from exc

    def check(self):
        models = self._request("/api/tags").get("models")
        if not isinstance(models, list):
            raise StudioError(ErrorCode.MODEL_UNAVAILABLE, "Elenco modelli Ollama non valido.")
        for model in models:
            if (isinstance(model, dict) and model.get("name") == self.model
                    and not model.get("remote_host") and model.get("size", 0) > 0):
                return model.get("digest")
        raise StudioError(ErrorCode.MODEL_UNAVAILABLE, "Modello locale assente. Verifica ollama list.")

    def unload(self):
        self._request("/api/generate", {"model": self.model, "keep_alive": 0, "stream": False})

    def generate(self, schema, data, *, language="it"):
        dialog = messages(schema, data, language)
        if len(dialog[1]["content"].encode()) > 5200:
            raise StudioError(ErrorCode.INVALID_INPUT, "Ridurre la dimensione del blocco.")
        ids = {x["segment_id"] for x in data.get("segments", [])}
        self.check()
        payload = dict(model=self.model, messages=dialog, stream=False, think=False,
                       format=schema.model_json_schema(), keep_alive="2m",
                       options={"num_ctx": 8192, "num_predict": 1800, "temperature": 0.25})
        for attempt in range(2):
            body = self._request("/api/chat", payload)
            try:
                if body.get("done") is not True or body.get("done_reason") == "length":
                    raise ValueError
                return schema.model_validate_json(body["message"]["content"], context={"ids": ids})
            except (KeyError, TypeError, ValueError) as exc:
                if attempt:
                    raise StudioError(ErrorCode.INVALID_INPUT,
                                      "Risposta del modello non valida dopo due tentativi.") from exc
                reason = "risposta incompleta"
                if isinstance(exc, ValidationError):
                    error = exc.errors(include_input=False)[0]
                    reason = f"{error['loc']}: {error['type']}"
                dialog[0]["content"] += (f" Risposta precedente non valida ({reason}). "
                                         "Restituisci JSON completo, conciso, solo con ID forniti.")
