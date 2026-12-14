import json

import httpx


def output_text(data: dict[str, object]) -> str:
    return next(content["text"] for item in data.get("output", []) if item.get("type") == "message"
                for content in item.get("content", []) if content.get("type") == "output_text")


class MarketAIService:
    def __init__(self, api_key: str | None, model: str, timeout: float = 12) -> None:
        self.api_key, self.model, self.timeout = api_key, model, timeout

    def decision(self, context: dict[str, object]) -> dict[str, object]:
        signal = context.get("signal", "hold")
        if not self.api_key:
            return {"action": signal if signal in ("buy", "sell") else "hold",
                    "explanation": "Mocked decision follows the latest completed-candle SMA crossover; no live model key is configured.",
                    "confidence": 0.5, "source": "mocked"}
        schema = {"type": "object", "properties": {"action": {"type": "string", "enum": ["buy", "sell", "hold"]},
                  "explanation": {"type": "string"}, "confidence": {"type": "number", "minimum": 0, "maximum": 1}},
                  "required": ["action", "explanation", "confidence"], "additionalProperties": False}
        try:
            response = httpx.post("https://api.openai.com/v1/responses", headers={"Authorization": f"Bearer {self.api_key}"},
                json={"model": self.model, "store": False,
                      "input": "Return a cautious simulated-trading decision from this JSON. Never imply real trading: " + json.dumps(context),
                      "text": {"format": {"type": "json_schema", "name": "market_decision", "strict": True, "schema": schema}}}, timeout=self.timeout)
            response.raise_for_status(); result = json.loads(output_text(response.json())); result["source"] = "live"; return result
        except (httpx.HTTPError, KeyError, StopIteration, TypeError, ValueError, json.JSONDecodeError):
            return {"action": "hold", "explanation": "The model service was unavailable, so the application forced hold.", "confidence": 0, "source": "fallback"}

    def chat(self, message: str, context: dict[str, object]) -> dict[str, str]:
        if not self.api_key:
            return {"reply": f"Mocked workstation answer: the latest completed-candle signal is {context.get('signal', 'hold')}. All trades are simulated.", "source": "mocked"}
        try:
            response = httpx.post("https://api.openai.com/v1/responses", headers={"Authorization": f"Bearer {self.api_key}"},
                json={"model": self.model, "store": False, "input": "Answer briefly about this simulated workstation only. Context: " + json.dumps(context) + "\nQuestion: " + message}, timeout=self.timeout)
            response.raise_for_status(); return {"reply": output_text(response.json())[:600], "source": "live"}
        except (httpx.HTTPError, KeyError, StopIteration, TypeError, ValueError):
            return {"reply": "The model service is unavailable. The chart, indicators, and simulated account remain usable.", "source": "fallback"}

    def vision(self, image_data_url: str, context: dict[str, object]) -> dict[str, str]:
        if not self.api_key:
            return {"interpretation": "Mocked vision result: chart imagery was received, but no live model key is configured. Use the numeric SMA values as the source of truth.", "source": "mocked"}
        try:
            response = httpx.post("https://api.openai.com/v1/responses", headers={"Authorization": f"Bearer {self.api_key}"},
                json={"model": self.model, "store": False, "input": [{"role": "user", "content": [
                    {"type": "input_text", "text": "Describe this simulated trading chart and compare it with this context: " + json.dumps(context)},
                    {"type": "input_image", "image_url": image_data_url, "detail": "low"}]}]}, timeout=self.timeout)
            response.raise_for_status(); return {"interpretation": output_text(response.json())[:800], "source": "live"}
        except (httpx.HTTPError, KeyError, StopIteration, TypeError, ValueError):
            return {"interpretation": "Vision service unavailable; no trading action was taken.", "source": "fallback"}
