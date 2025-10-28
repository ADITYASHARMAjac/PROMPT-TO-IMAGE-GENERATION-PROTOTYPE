const btn = document.getElementById('generate');
const promptEl = document.getElementById('prompt');
const statusEl = document.getElementById('status');
const downloadBtn = document.getElementById('download');
const galleryContainer = document.querySelector('.gallery-grid');

let lastDataUrl = null;

document.addEventListener('DOMContentLoaded', () => {
  loadGallery();
});

async function generate() {
  const prompt = promptEl.value.trim();
  if (!prompt) {
    statusEl.textContent = 'Please enter a prompt.';
    return;
  }

  statusEl.textContent = 'Generating...';
  btn.disabled = true;
  downloadBtn.style.display = 'none';

  try {
    const res = await fetch('/generate', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ prompt })
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({ error: 'unknown' }));
      statusEl.textContent = 'Error: ' + (err.error || JSON.stringify(err));
      btn.disabled = false;
      return;
    }

    const j = await res.json();
    statusEl.textContent = j.warning ? 'Warning: ' + j.warning : 'Done';

    const dataUrl = 'data:image/png;base64,' + j.image;
    lastDataUrl = dataUrl;

    // Open preview in new tab
    try {
      const w = window.open();
      if (w) {
        w.document.body.style.background = '#050510';
        const img = w.document.createElement('img');
        img.src = dataUrl;
        img.style.maxWidth = '100%';
        img.style.height = 'auto';
        w.document.body.appendChild(img);
      }
    } catch {}

    
    downloadBtn.style.display = 'inline-block';
    downloadBtn.onclick = () => {
      const a = document.createElement('a');
      a.href = lastDataUrl;
      a.download = j.filename || 'generated.png';
      document.body.appendChild(a);
      a.click();
      a.remove();
    };

    loadGallery();
  } catch (e) {
    statusEl.textContent = 'Network error: ' + e.message;
  } finally {
    btn.disabled = false;
  }
}

btn.addEventListener('click', generate);
promptEl.addEventListener('keydown', e => {
  if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) generate();
});

async function loadGallery() {
  try {
    if (!galleryContainer) return;
    galleryContainer.innerHTML = '';
    const res = await fetch('/images');
    if (!res.ok) {
      galleryContainer.textContent = 'Unable to load gallery';
      return;
    }
    const j = await res.json();
    const arr = j.images || [];
    if (arr.length === 0) {
      galleryContainer.textContent = 'No images yet';
      return;
    }
    for (const it of arr) {
      const div = document.createElement('div');
      div.className = 'grid-item';
      const img = document.createElement('img');
      img.src = it.url;
      img.alt = it.filename;
      img.addEventListener('click', () => window.open(it.url, '_blank'));
      div.appendChild(img);
      galleryContainer.appendChild(div);
    }
  } catch {
    if (galleryContainer)
      galleryContainer.textContent = 'Error loading gallery';
  }
}
