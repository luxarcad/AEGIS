import json
import httpx

from backend.app.core.oracle_config import oracle_settings
from backend.app.schemas.diagnosis import Diagnosis

from intelligence.prompts.oracle import SYSTEM_PROMPT


class OllamaClient:

    def __init__(self, client: httpx.Client):

        self.client = client

        self.url = oracle_settings.ollama_url

        self.model = oracle_settings.ollama_model


    def available(self) -> bool:

        try:

            response = self.client.get(
                f"{self.url}/api/tags",
                timeout=5
            )

            response.raise_for_status()

            models = response.json()["models"]

            names = {
                item.get("name") or item.get("model")
                for item in models
            }

            expected = self.model

            if ":" not in expected:
                expected += ":latest"

            return (
                self.model in names
                or expected in names
            )

        except (
            httpx.HTTPError,
            ValueError,
            KeyError,
            TypeError
        ):
            return False


    def diagnose(self, context: dict) -> Diagnosis:

        payload = {
            "model": self.model,

            "stream": False,

            "format": Diagnosis.model_json_schema(),

            "messages": [
                {
                    "role": "system",
                    "content": SYSTEM_PROMPT
                },
                {
                    "role": "user",
                    "content": json.dumps(
                        context,
                        ensure_ascii=False
                    )
                }
            ],

            "options": {
                "temperature": 0.1,
                "num_ctx": 4096,
                "num_predict": 1024
            }
        }

        response = self.client.post(
            f"{self.url}/api/chat",
            json=payload
        )

        response.raise_for_status()

        data = response.json()

        if data.get("done") is not True:
            raise ValueError(
                "Incomplete model response"
            )

        content = data["message"]["content"]

        return Diagnosis.model_validate_json(
            content
        )
