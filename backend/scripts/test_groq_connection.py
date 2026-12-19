"""
Standalone Groq API diagnostic script.
Bypasses FastAPI, ChromaDB, RAG, and application caches.
Never prints API keys or authorization headers.
"""
import os
from pathlib import Path

from dotenv import dotenv_values
from groq import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    Groq,
    PermissionDeniedError,
    RateLimitError,
)


def main() -> None:
    backend_dir = Path(__file__).resolve().parents[1]
    env_path = backend_dir / ".env"

    print(f"Backend .env path: {env_path}")
    print(f"Backend .env file found: {'YES' if env_path.exists() else 'NO'}")

    env_vals = dotenv_values(env_path) if env_path.exists() else {}
    file_key = (env_vals.get("GROQ_API_KEY") or "").strip()
    shell_key = (os.getenv("GROQ_API_KEY") or "").strip()
    model = (env_vals.get("GROQ_MODEL") or "llama-3.3-70b-versatile").strip()

    print(f"API key configured in file: {'YES' if bool(file_key) else 'NO'}")
    print(f"Shell API key configured: {'YES' if bool(shell_key) else 'NO'}")
    if shell_key and file_key:
        print(f"Shell key matches file key: {'YES' if shell_key == file_key else 'NO'}")

    if not file_key:
        print("RESULT: FAIL (No GROQ_API_KEY found in backend/.env)")
        return

    client = Groq(api_key=file_key, timeout=20.0)

    # 1. Test /openai/v1/models
    try:
        models_page = client.models.list()
        model_ids = [m.id for m in (models_page.data or [])]
        print("Models endpoint HTTP status: 200 (Authentication succeeded)")
        print(f"Configured model ({model}) available: {'YES' if model in model_ids else 'NO'}")
    except AuthenticationError:
        print("Models endpoint HTTP status: 401 (Authentication failed — provider rejected key)")
        return
    except PermissionDeniedError:
        print("Models endpoint HTTP status: 403 (Permission denied)")
        return
    except RateLimitError:
        print("Models endpoint HTTP status: 429 (Rate limit exceeded)")
        return
    except (APITimeoutError, APIConnectionError) as exc:
        print(f"Models endpoint network error: {type(exc).__name__}")
        return
    except APIStatusError as exc:
        print(f"Models endpoint HTTP status: {exc.status_code}")
        return

    # 2. Test minimal chat completion
    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": "Reply with the single word: OK"}],
            temperature=0.0,
            max_tokens=10,
        )
        content = (resp.choices[0].message.content or "").strip()
        print(f"Chat completion HTTP status: 200 (Success, reply={content!r})")
    except AuthenticationError:
        print("Chat completion HTTP status: 401 (Authentication failed)")
    except RateLimitError:
        print("Chat completion HTTP status: 429 (Rate limit exceeded)")
    except APIStatusError as exc:
        print(f"Chat completion HTTP status: {exc.status_code}")
    except Exception as exc:
        print(f"Chat completion error: {type(exc).__name__}")


if __name__ == "__main__":
    main()
