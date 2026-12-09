import hashlib
import json
import re
import urllib.error
import urllib.parse
import urllib.request


class AssistantClient:
    MAX_RESPONSE_BYTES = 2 * 1024 * 1024

    def __init__(self, base_url, api_key, model):
        self.base_url = base_url.strip().rstrip("/")
        self.api_key = api_key.strip()
        self.model = model.strip()

    def ask(self, messages, timeout=45):
        if not self.base_url or not self.model:
            raise ValueError("Set Base URL and Model in AI settings")
        if not self.api_key:
            raise ValueError("API Key is empty")

        parsed = urllib.parse.urlsplit(self.base_url)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError("Base URL must be a valid HTTPS URL; API keys are never sent over plain HTTP")
        if parsed.query or parsed.fragment:
            raise ValueError("Base URL must not contain a query string or fragment")

        payload = json.dumps({
            "model": self.model,
            "messages": messages,
            "temperature": 0.4,
        }).encode("utf-8")
        request = urllib.request.Request(
            self.base_url + "/chat/completions",
            data=payload,
            method="POST",
            headers={
                "Content-Type": "application/json",
                "Authorization": "Bearer " + self.api_key,
            },
        )

        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                raw = response.read(self.MAX_RESPONSE_BYTES + 1)
            if len(raw) > self.MAX_RESPONSE_BYTES:
                raise RuntimeError("AI response exceeded the 2 MB safety limit")
            data = json.loads(raw.decode("utf-8"))
            content = data["choices"][0]["message"]["content"]
            if not isinstance(content, str):
                raise RuntimeError("AI provider returned an unsupported response format")
            return content
        except urllib.error.HTTPError as exc:
            detail = exc.read(1200).decode("utf-8", "replace")
            raise RuntimeError("API HTTP " + str(exc.code) + ": " + detail) from None
        except urllib.error.URLError as exc:
            raise RuntimeError("Network error: " + str(exc.reason)) from None
        except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
            raise RuntimeError("AI provider returned an invalid response: " + str(exc)) from None

    @staticmethod
    def extract_code(answer):
        blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", answer, re.I | re.S)
        return "\n\n".join(blocks).strip()
