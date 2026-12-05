"""Operator-only metadata check; lists models without generating content."""
import os
from google import genai
from google.genai import types

def main():
    key=os.getenv('GEMINI_API_KEY')
    if not key:raise SystemExit('Set GEMINI_API_KEY in the server environment; never paste it into logs.')
    try:
        with genai.Client(api_key=key,vertexai=False,enterprise=False,http_options=types.HttpOptions(base_url='https://generativelanguage.googleapis.com',timeout=15000,retry_options=types.HttpRetryOptions(attempts=1),client_args={'trust_env':False,'follow_redirects':False})) as client:
            for model in client.models.list():
                if 'generateContent' in (model.supported_actions or []):print(model.name)
    except Exception:raise SystemExit('Model listing failed. Check local credentials, access and quota; no fallback was used.') from None

if __name__=='__main__':main()
