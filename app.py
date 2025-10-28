import os
import io
import base64
import hashlib
from pathlib import Path
from flask import Flask, request, jsonify, render_template, url_for
from flask_cors import CORS
import requests
from PIL import Image, ImageDraw, ImageFont

app = Flask(__name__, template_folder='templates', static_folder='static')
CORS(app)

HF_MODEL = os.environ.get('HF_MODEL', 'stabilityai/stable-diffusion-2-1')
HF_TOKEN = os.environ.get('HF_TOKEN')

# Directory to store generated images
BASE_DIR = Path(__file__).resolve().parent
GENERATED_DIR = BASE_DIR / 'static' / 'generated'
GENERATED_DIR.mkdir(parents=True, exist_ok=True)


# ----------------- UTIL FUNCTIONS -----------------

def generate_placeholder(prompt, size=(512, 512)):
    """Create a simple placeholder image with prompt text."""
    img = Image.new('RGB', size, color=(240, 240, 240))
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype('arial.ttf', 16)
    except Exception:
        font = ImageFont.load_default()

    draw.text((20, 8), 'Placeholder — HF token not provided', fill=(10, 10, 10), font=font)

    # Wrap text
    words = prompt.split()
    lines, line = [], ''
    for w in words:
        if len(line + ' ' + w) > 30:
            lines.append(line)
            line = w
        else:
            line = (line + ' ' + w).strip()
    if line:
        lines.append(line)

    y = 40
    for ln in lines[:20]:
        draw.text((20, y), ln, fill=(30, 30, 30), font=font)
        y += 18

    bio = io.BytesIO()
    img.save(bio, format='PNG')
    bio.seek(0)
    return bio.read()


def call_hf_inference(prompt):
    """Send a text prompt to the Hugging Face Inference API."""
    if not HF_TOKEN:
        return None, 'No HF token configured'

    url = f'https://api-inference.huggingface.co/models/{HF_MODEL}'
    headers = {'Authorization': f'Bearer {HF_TOKEN}'}
    payload = {'inputs': prompt}

    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=120)
    except Exception as e:
        return None, f'Network error: {e}'

    if resp.status_code == 200:
        content_type = resp.headers.get('content-type', '')
        if content_type.startswith('image/') or content_type == 'application/octet-stream':
            return resp.content, None
        try:
            j = resp.json()
            if isinstance(j, dict) and j.get('error'):
                return None, j.get('error')
        except Exception:
            pass
        return None, 'Unknown response format from HF API'
    else:
        try:
            err = resp.json()
            return None, err
        except Exception:
            return None, f'HF API returned status {resp.status_code}'


def _save_image_bytes(img_bytes, key: str):
    """Save bytes as an image in static/generated."""
    filename = f'{key}.png'
    path = GENERATED_DIR / filename
    with open(path, 'wb') as f:
        f.write(img_bytes)
    return url_for('static', filename=f'generated/{filename}', _external=False), filename


def _params_key(prompt, model, width, height):
    """Generate a hash key for caching based on prompt + params."""
    s = f'prompt={prompt}|model={model}|w={width}|h={height}'
    return hashlib.sha256(s.encode('utf-8')).hexdigest()


# ----------------- ROUTES -----------------

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/generate', methods=['POST'])
def generate():
    """Main route: generate image via Hugging Face or placeholder."""
    data = request.get_json(force=True)
    prompt = data.get('prompt', '')
    model = data.get('model', HF_MODEL)
    width = int(data.get('width', 512) or 512)
    height = int(data.get('height', 512) or 512)

    if not prompt:
        return jsonify({'error': 'prompt required'}), 400

    # Cache key
    key = _params_key(prompt, model, width, height)
    existing = GENERATED_DIR / f'{key}.png'
    if existing.exists():
        with open(existing, 'rb') as f:
            img_bytes = f.read()
        b64 = base64.b64encode(img_bytes).decode('utf-8')
        return jsonify({
            'image': b64,
            'url': f'/static/generated/{key}.png',
            'filename': f'{key}.png',
            'cached': True
        })

    # Generate new
    if HF_TOKEN:
        img_bytes, err = call_hf_inference(prompt)
        if img_bytes:
            url, filename = _save_image_bytes(img_bytes, key)
            b64 = base64.b64encode(img_bytes).decode('utf-8')
            return jsonify({'image': b64, 'url': url, 'filename': filename})
        else:
            placeholder = generate_placeholder(f'Error: {err}\nPrompt: {prompt}', (width, height))
            url, filename = _save_image_bytes(placeholder, key)
            b64 = base64.b64encode(placeholder).decode('utf-8')
            return jsonify({'image': b64, 'url': url, 'filename': filename, 'warning': str(err)})
    else:
        placeholder = generate_placeholder(prompt, (width, height))
        url, filename = _save_image_bytes(placeholder, key)
        b64 = base64.b64encode(placeholder).decode('utf-8')
        return jsonify({
            'image': b64,
            'url': url,
            'filename': filename,
            'warning': 'HF_TOKEN not set — placeholder image returned'
        })


@app.route('/images', methods=['GET'])
def list_images():
    """List all generated images."""
    items = [
        {'filename': p.name, 'url': f'/static/generated/{p.name}', 'mtime': p.stat().st_mtime}
        for p in GENERATED_DIR.glob('*.png')
    ]
    items.sort(key=lambda x: x['mtime'], reverse=True)
    return jsonify({'images': items})


# ----------------- ENTRY POINT -----------------

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=7860, debug=True)
