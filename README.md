# Mini AI Image Generator (Flask)

This is a small demo app that accepts a text prompt and returns an image. If you provide a Hugging Face API token via the `HF_TOKEN` environment variable, the server will call the Hugging Face Inference API using the model `stabilityai/stable-diffusion-2-1` (default). If no token is provided, the server returns a simple placeholder image with the prompt rendered on it.

New features added:
- Width / height controls to request different canvas sizes.
- Model selector (frontend) — backend still defaults to env `HF_MODEL` unless provided per-request.
- Saved images: generated images are stored in `static/generated` and exposed via a `/images` endpoint.
- A gallery UI in the frontend lists saved images; click thumbnails to preview.
- Download button to save the currently previewed image.
- Simple caching: identical prompt+params produce the same saved filename (SHA256 hash) so repeated requests return the cached image.

Files added
- `app.py` — Flask backend with `/generate` endpoint.
- `templates/index.html` — Frontend UI.
- `static/style.css` and `static/script.js` — Frontend assets.
- `requirements.txt` — Python dependencies.

Quick start (Windows PowerShell)

1. Create and activate a Python environment (recommended):

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1
```

2. Install dependencies:

```powershell
python -m pip install -r "c:\computer vision\requirements.txt"
```

3. (Optional) Set your Hugging Face token if you want real generation:

```powershell
$env:HF_TOKEN = "hf_...your_token_here..."
```

4. Run the server:

```powershell
python "c:\computer vision\app.py"
```

5. Open http://127.0.0.1:7860 in your browser.

Notes
- The demo uses the Hugging Face Inference API and therefore requires a valid token with inference access to the chosen model. This is a simple, minimal example intended for experimentation.
- For production or heavy usage, run a more robust backend and secure the API key.

Troubleshooting
- If the HF API returns non-image JSON, the server will put the error text into the placeholder image.
- If `arial.ttf` isn't available, the script falls back to Pillow's default font.
