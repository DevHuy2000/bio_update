import os
import struct
import requests
from flask import Flask, request, jsonify, render_template_string
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad

app = Flask(__name__)

# ---------------------------------------------------------------------------
# Protobuf manual encoder — không dùng thư viện protobuf, tránh lỗi Python 3.11+
# ---------------------------------------------------------------------------
def proto_varint(value):
    """Encode một số nguyên dương thành varint bytes."""
    buf = []
    while True:
        towrite = value & 0x7F
        value >>= 7
        if value:
            buf.append(towrite | 0x80)
        else:
            buf.append(towrite)
            break
    return bytes(buf)

def proto_field(field_number, wire_type, payload):
    """Tạo một protobuf field: tag + payload."""
    tag = (field_number << 3) | wire_type
    return proto_varint(tag) + payload

def proto_int32(field_number, value):
    """Wire type 0 — varint."""
    return proto_field(field_number, 0, proto_varint(value))

def proto_string(field_number, text):
    """Wire type 2 — length-delimited (string/bytes)."""
    encoded = text.encode("utf-8")
    return proto_field(field_number, 2, proto_varint(len(encoded)) + encoded)

def proto_embedded(field_number, inner_bytes=b""):
    """Wire type 2 — embedded message (hoặc EmptyMessage = b'')."""
    return proto_field(field_number, 2, proto_varint(len(inner_bytes)) + inner_bytes)

# ---------------------------------------------------------------------------

class BioUpdater:
    def __init__(self):
        self.url = "https://clientbp.ggblueshark.com/UpdateSocialBasicInfo"
        self.key = bytes([89, 103, 38, 116, 99, 37, 68, 69, 117, 104, 54, 37, 90, 99, 94, 56])
        self.iv  = bytes([54, 111, 121, 90, 68, 114, 50, 50, 69, 51, 121, 99, 104, 106, 77, 37])

    def encrypt_data(self, data):
        cipher = AES.new(self.key, AES.MODE_CBC, self.iv)
        return cipher.encrypt(pad(data, AES.block_size))

    def build_payload(self, bio):
        """
        Tái tạo thủ công message Data:
          field_2  = 17          (int32,  field 2)
          field_5  = EmptyMsg()  (embedded, field 5)
          field_6  = EmptyMsg()  (embedded, field 6)
          field_8  = bio         (string,  field 8)
          field_9  = 1           (int32,  field 9)
          field_11 = EmptyMsg()  (embedded, field 11)
          field_12 = EmptyMsg()  (embedded, field 12)
        """
        payload  = proto_int32(2, 17)
        payload += proto_embedded(5)
        payload += proto_embedded(6)
        payload += proto_string(8, bio)
        payload += proto_int32(9, 1)
        payload += proto_embedded(11)
        payload += proto_embedded(12)
        return payload

    def update_bio(self, bio, token):
        headers = {
            "Authorization": f"Bearer {token}",
            "X-Unity-Version": "2018.4.11f1",
            "X-GA": "v1 1",
            "ReleaseVersion": "OB52",
            "Content-Type": "application/octet-stream"
        }
        try:
            raw_data = self.build_payload(bio)
            encrypted_data = self.encrypt_data(raw_data)
            r = requests.post(self.url, headers=headers, data=encrypted_data, timeout=15)
            return r.status_code == 200, r.text
        except Exception as e:
            return False, str(e)

updater = BioUpdater()

HTML_PAGE = '''<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Free Fire – Bio Updater</title>
<link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@400;700;900&family=Rajdhani:wght@300;400;600&display=swap" rel="stylesheet">
<style>
  *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

  :root {
    --neon: #00ffe7;
    --neon2: #ff007a;
    --dark: #050a0e;
    --panel: #0a1520;
    --border: rgba(0,255,231,0.2);
    --text: #c8e6f0;
  }

  body {
    background: var(--dark);
    color: var(--text);
    font-family: 'Rajdhani', sans-serif;
    min-height: 100vh;
    display: flex;
    align-items: center;
    justify-content: center;
    overflow: hidden;
    position: relative;
  }

  /* Animated grid background */
  body::before {
    content: '';
    position: fixed;
    inset: 0;
    background-image:
      linear-gradient(rgba(0,255,231,0.04) 1px, transparent 1px),
      linear-gradient(90deg, rgba(0,255,231,0.04) 1px, transparent 1px);
    background-size: 40px 40px;
    animation: gridMove 20s linear infinite;
    pointer-events: none;
  }

  @keyframes gridMove {
    0% { transform: translateY(0); }
    100% { transform: translateY(40px); }
  }

  /* Floating orbs */
  .orb {
    position: fixed;
    border-radius: 50%;
    filter: blur(80px);
    opacity: 0.15;
    animation: float 8s ease-in-out infinite;
    pointer-events: none;
  }
  .orb1 { width: 400px; height: 400px; background: var(--neon); top: -100px; left: -100px; animation-delay: 0s; }
  .orb2 { width: 300px; height: 300px; background: var(--neon2); bottom: -80px; right: -80px; animation-delay: -4s; }

  @keyframes float {
    0%, 100% { transform: translate(0, 0) scale(1); }
    50% { transform: translate(30px, 20px) scale(1.05); }
  }

  .card {
    position: relative;
    width: 100%;
    max-width: 480px;
    padding: 40px;
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 2px;
    backdrop-filter: blur(20px);
    box-shadow:
      0 0 40px rgba(0,255,231,0.05),
      inset 0 0 60px rgba(0,255,231,0.02);
    animation: cardIn 0.6s ease-out;
  }

  @keyframes cardIn {
    from { opacity: 0; transform: translateY(30px); }
    to   { opacity: 1; transform: translateY(0); }
  }

  /* Corner decorations */
  .card::before, .card::after {
    content: '';
    position: absolute;
    width: 20px; height: 20px;
    border-color: var(--neon);
    border-style: solid;
  }
  .card::before { top: -1px; left: -1px; border-width: 2px 0 0 2px; }
  .card::after  { bottom: -1px; right: -1px; border-width: 0 2px 2px 0; }

  .logo-row {
    display: flex;
    align-items: center;
    gap: 12px;
    margin-bottom: 32px;
  }

  .logo-icon {
    width: 42px; height: 42px;
    border: 1.5px solid var(--neon);
    display: flex; align-items: center; justify-content: center;
    position: relative;
    flex-shrink: 0;
  }
  .logo-icon svg { color: var(--neon); }
  .logo-icon::after {
    content: '';
    position: absolute;
    inset: 3px;
    background: rgba(0,255,231,0.08);
  }

  .logo-text h1 {
    font-family: 'Orbitron', monospace;
    font-size: 14px;
    font-weight: 900;
    letter-spacing: 3px;
    color: var(--neon);
    text-shadow: 0 0 15px rgba(0,255,231,0.5);
    line-height: 1;
  }
  .logo-text p {
    font-size: 11px;
    letter-spacing: 2px;
    color: rgba(200,230,240,0.4);
    margin-top: 3px;
    text-transform: uppercase;
  }

  .field-group { margin-bottom: 20px; }

  label {
    display: block;
    font-size: 11px;
    letter-spacing: 2px;
    color: rgba(200,230,240,0.5);
    text-transform: uppercase;
    margin-bottom: 8px;
  }

  .input-wrap {
    position: relative;
  }

  input, textarea {
    width: 100%;
    background: rgba(0,255,231,0.03);
    border: 1px solid rgba(0,255,231,0.15);
    color: var(--text);
    font-family: 'Rajdhani', sans-serif;
    font-size: 15px;
    padding: 12px 16px;
    outline: none;
    border-radius: 1px;
    transition: border-color 0.2s, box-shadow 0.2s;
    resize: none;
  }

  input:focus, textarea:focus {
    border-color: var(--neon);
    box-shadow: 0 0 20px rgba(0,255,231,0.1), inset 0 0 10px rgba(0,255,231,0.03);
  }

  .char-count {
    position: absolute;
    right: 12px; bottom: 10px;
    font-size: 11px;
    color: rgba(200,230,240,0.3);
    pointer-events: none;
    transition: color 0.2s;
  }
  .char-count.warn { color: var(--neon2); }

  .token-hint {
    font-size: 11px;
    color: rgba(200,230,240,0.3);
    margin-top: 6px;
    letter-spacing: 0.5px;
  }

  button {
    width: 100%;
    padding: 15px;
    margin-top: 8px;
    background: transparent;
    border: 1.5px solid var(--neon);
    color: var(--neon);
    font-family: 'Orbitron', monospace;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 4px;
    text-transform: uppercase;
    cursor: pointer;
    position: relative;
    overflow: hidden;
    transition: all 0.3s;
  }

  button::before {
    content: '';
    position: absolute;
    inset: 0;
    background: var(--neon);
    transform: translateX(-100%);
    transition: transform 0.3s ease;
    z-index: 0;
  }

  button:hover::before { transform: translateX(0); }
  button:hover { color: var(--dark); box-shadow: 0 0 30px rgba(0,255,231,0.3); }
  button span { position: relative; z-index: 1; }

  button.loading {
    pointer-events: none;
    opacity: 0.7;
  }

  .result {
    margin-top: 20px;
    padding: 14px 16px;
    border-radius: 1px;
    font-size: 13px;
    letter-spacing: 0.5px;
    display: none;
    animation: fadeIn 0.3s ease;
  }

  @keyframes fadeIn {
    from { opacity: 0; transform: translateY(-6px); }
    to   { opacity: 1; transform: translateY(0); }
  }

  .result.success {
    display: block;
    background: rgba(0,255,100,0.07);
    border: 1px solid rgba(0,255,100,0.3);
    color: #00ff88;
  }

  .result.error {
    display: block;
    background: rgba(255,0,122,0.07);
    border: 1px solid rgba(255,0,122,0.3);
    color: #ff6090;
  }

  .result-icon { font-size: 16px; margin-right: 8px; }

  .divider {
    height: 1px;
    background: linear-gradient(90deg, transparent, var(--border), transparent);
    margin: 24px 0;
  }

  /* Scan line effect */
  @keyframes scan {
    0% { top: -5%; }
    100% { top: 105%; }
  }

  .scanline {
    position: fixed;
    left: 0; right: 0;
    height: 2px;
    background: linear-gradient(90deg, transparent, rgba(0,255,231,0.06), transparent);
    animation: scan 6s linear infinite;
    pointer-events: none;
  }
</style>
</head>
<body>
  <div class="orb orb1"></div>
  <div class="orb orb2"></div>
  <div class="scanline"></div>

  <div class="card">
    <div class="logo-row">
      <div class="logo-icon">
        <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/>
          <circle cx="12" cy="7" r="4"/>
        </svg>
      </div>
      <div class="logo-text">
        <h1>Free Fire</h1>
        <p>Bio Updater V2</p>
      </div>
    </div>

    <div class="field-group">
      <label>Bio mới</label>
      <div class="input-wrap">
        <textarea id="bio" rows="3" placeholder="Nhập nội dung bio..." maxlength="178" oninput="countChars()"></textarea>
        <span class="char-count" id="charCount">0 / 178</span>
      </div>
    </div>

    <div class="field-group">
      <label>Token</label>
      <input type="password" id="token" placeholder="Access Token hoặc JWT..." autocomplete="off">
      <p class="token-hint">⟡ Hỗ trợ Access Token (64 ký tự) & JWT</p>
    </div>

    <div class="divider"></div>

    <button id="submitBtn" onclick="submitUpdate()">
      <span id="btnText">Cập nhật Bio</span>
    </button>

    <div class="result" id="result"></div>
  </div>

  <script>
    function countChars() {
      const bio = document.getElementById('bio').value;
      const count = document.getElementById('charCount');
      count.textContent = bio.length + ' / 178';
      count.classList.toggle('warn', bio.length > 150);
    }

    async function submitUpdate() {
      const bio = document.getElementById('bio').value.trim();
      const token = document.getElementById('token').value.trim();
      const btn = document.getElementById('submitBtn');
      const btnText = document.getElementById('btnText');
      const result = document.getElementById('result');

      result.className = 'result';
      result.style.display = 'none';

      if (!bio) { showResult('error', '✘ Vui lòng nhập Bio!'); return; }
      if (bio.length >= 179) { showResult('error', '✘ Bio quá dài (tối đa 178 ký tự)!'); return; }
      if (!token) { showResult('error', '✘ Vui lòng nhập Token!'); return; }

      btn.classList.add('loading');
      btnText.textContent = 'Đang gửi...';

      try {
        const res = await fetch('/update', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ bio, token })
        });
        const data = await res.json();

        if (data.success) {
          showResult('success', '🎉 THÀNH CÔNG: Bio đã được cập nhật!');
        } else {
          showResult('error', '✘ THẤT BẠI: ' + (data.message || 'Lỗi không xác định'));
        }
      } catch (e) {
        showResult('error', '✘ Lỗi kết nối server!');
      }

      btn.classList.remove('loading');
      btnText.textContent = 'Cập nhật Bio';
    }

    function showResult(type, msg) {
      const el = document.getElementById('result');
      el.className = 'result ' + type;
      el.innerHTML = msg;
      el.style.display = 'block';
    }
  </script>
</body>
</html>'''

@app.route('/')
def index():
    return render_template_string(HTML_PAGE)

@app.route('/update', methods=['POST'])
def update():
    data = request.get_json()
    bio = data.get('bio', '').strip()
    token = data.get('token', '').strip()

    if not bio or len(bio) >= 179:
        return jsonify({"success": False, "message": "Bio không hợp lệ"})
    if not token:
        return jsonify({"success": False, "message": "Token không hợp lệ"})

    success, msg = updater.update_bio(bio, token)
    return jsonify({"success": success, "message": msg[:200]})

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
