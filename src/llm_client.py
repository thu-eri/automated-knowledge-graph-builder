import json
from typing import TypeVar
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from pydantic import BaseModel, ConfigDict


OLLAMA_URL = "http://localhost:11434/api/chat"
DEFAULT_MODEL = "qwen3:8b"

T = TypeVar("T", bound=BaseModel)


def post_chat(payload: dict, timeout: int) -> dict:
    request = Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urlopen(request, timeout=timeout) as response:
            return json.loads(response.read())

    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Ollama returned HTTP {exc.code}: {detail}"
        ) from exc

    except (URLError, TimeoutError) as exc:
        raise RuntimeError(
            f"Ollama connection failed: {exc}"
        ) from exc


def generate_structured(
    prompt: str,
    response_model: type[T],
    model: str = DEFAULT_MODEL,
    timeout: int = 300,
    context_size: int = 4096,
    think: bool = False,
) -> T:
    schema = response_model.model_json_schema()

    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "Return only a JSON object matching "
                    "the provided schema.\n"
                    + json.dumps(schema)
                ),
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
        "format": schema,
        "stream": False,
        "think": think,
        "options": {
            "temperature": 0.0,
            "num_ctx": context_size,
        },
    }

    result = post_chat(payload, timeout)

    if not result.get("done") or result.get("done_reason") == "length":
        raise RuntimeError("Incomplete model response")

    content = result["message"]["content"]

    return response_model.model_validate_json(content)


def main() -> None:
    class Concept(BaseModel):
        model_config = ConfigDict(extra="forbid")

        name: str
        description: str
        attributes: list[str]

    result = generate_structured(
        prompt=(
            "Describe the concept of a book in a library ontology. "
            "Provide three relevant attributes."
        ),
        response_model=Concept,
    )

    print(result.model_dump_json(indent=2))


if __name__ == "__main__":
    main()