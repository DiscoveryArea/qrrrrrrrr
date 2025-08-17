# File: casting.py
# To run: python casting.py

from flask import Flask, render_template_string, request, url_for, send_file
import qrcode
import io

app = Flask(__name__)

HTML_VIEWER = """
<!doctype html>
<title>Viewer</title>
<h2>Waiting for sender to connect...</h2>
<video id="remoteVideo" autoplay playsinline width="480"></video>
<script src="https://cdn.jsdelivr.net/npm/simple-peer@9.11.1/simplepeer.min.js"></script>
<script>
let peer = new SimplePeer({ initiator: false, trickle: false });
peer.on('signal', data => {
    fetch('/signal', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({role: 'viewer', signal: data})
    });
});
fetch('/get_signal?role=sender').then(r => r.json()).then(data => {
    if (data.signal) peer.signal(data.signal);
});
peer.on('stream', stream => {
    document.getElementById('remoteVideo').srcObject = stream;
});
window.peer = peer;
</script>
"""

HTML_SENDER = """
<!doctype html>
<title>Sender</title>
<h2>Sharing your camera to the viewer...</h2>
<video id="localVideo" autoplay playsinline muted width="480"></video>
<script src="https://cdn.jsdelivr.net/npm/simple-peer@9.11.1/simplepeer.min.js"></script>
<script>
navigator.mediaDevices.getUserMedia({video:true,audio:true}).then(stream => {
    document.getElementById('localVideo').srcObject = stream;
    let peer = new SimplePeer({ initiator: true, trickle: false, stream: stream });
    peer.on('signal', data => {
        fetch('/signal', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({role: 'sender', signal: data})
        });
    });
    fetch('/get_signal?role=viewer').then r => r.json()).then(data => {
        if (data.signal) peer.signal(data.signal);
    });
    window.peer = peer;
});
</script>
"""

SIGNALS = {'sender': None, 'viewer': None}

@app.route('/')
def index():
    # Generate QR code for the sender page
    sender_url = request.url_root.rstrip('/') + url_for('sender')
    qr = qrcode.make(sender_url)
    buf = io.BytesIO()
    qr.save(buf, format='PNG')
    buf.seek(0)
    qr_url = url_for('qr_code')
    return render_template_string("""
    <h2>Scan this QR code with the device you want to share its camera:</h2>
    <img src="{{ qr_url }}" width="200"><br>
    <a href="{{ sender_url }}">Or click here on the sender device</a>
    <h2>Viewer (this device will see the stream):</h2>
    <a href="{{ url_for('viewer') }}">Go to Viewer Page</a>
    """, qr_url=qr_url, sender_url=sender_url)

@app.route('/qr')
def qr_code():
    sender_url = request.url_root.rstrip('/') + url_for('sender')
    qr = qrcode.make(sender_url)
    buf = io.BytesIO()
    qr.save(buf, format='PNG')
    buf.seek(0)
    return send_file(buf, mimetype='image/png')

@app.route('/viewer')
def viewer():
    return render_template_string(HTML_VIEWER)

@app.route('/sender')
def sender():
    return render_template_string(HTML_SENDER)

@app.route('/signal', methods=['POST'])
def signal():
    data = request.get_json()
    role = data['role']
    SIGNALS[role] = data['signal']
    return '', 204

@app.route('/get_signal')
def get_signal():
    role = request.args.get('role')
    return {'signal': SIGNALS.get(role)}

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
