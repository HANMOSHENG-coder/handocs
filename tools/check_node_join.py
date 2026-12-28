"""Run the installed node against an ephemeral loopback coordinator on clean CI workers."""
from http.server import HTTPServer, BaseHTTPRequestHandler
import datetime
import ipaddress
import json
import os
from pathlib import Path
import secrets
import ssl
import subprocess
import sys
import tempfile
import threading
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

if os.getenv('GITHUB_ACTIONS') != 'true':
    raise SystemExit('Run only on fresh CI workers.')
root = Path(sys.argv[1]).resolve()
machine = 'CI-node'
join, device = secrets.token_urlsafe(), secrets.token_urlsafe()
claimed = threading.Event()
approved = threading.Event()


class Coordinator(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        record = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        token = self.headers['Authorization']
        if record.get('engine') != '4.5.6':
            return self.send_error(412)
        if self.path == '/p6/node/join' and token == 'Bearer '+join and record.get('name') == machine:
            response = dict(id='node001', token=device)
        elif self.path == '/p6/node/claim' and token == 'Bearer '+device and type(record.get('available')) is bool:
            if claimed.is_set():
                approved.set()
                return self.send_error(403)
            claimed.set()
            response = dict(status='pending', retry=1)
        else:
            return self.send_error(400)
        data = json.dumps(response).encode()
        self.send_response(200)
        self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)


with tempfile.TemporaryDirectory() as td, HTTPServer(('127.0.0.1',0), Coordinator) as http:
    key = ec.generate_private_key(ec.SECP256R1())
    now = datetime.datetime.now(datetime.timezone.utc)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,'HanDocs local CI')])
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
            .serial_number(x509.random_serial_number()).not_valid_before(now-datetime.timedelta(minutes=1))
            .not_valid_after(now+datetime.timedelta(hours=1)).add_extension(x509.SubjectAlternativeName(
                [x509.IPAddress(ipaddress.ip_address('127.0.0.1'))]),critical=False).sign(key,hashes.SHA256()))
    pem = cert.public_bytes(serialization.Encoding.PEM)
    path = Path(td)/'test.pem'
    path.write_bytes(pem+key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(str(path))
    http.socket=context.wrap_socket(http.socket,server_side=True)
    thread=threading.Thread(target=http.serve_forever,daemon=True)
    thread.start()
    invite = root/'设备邀请.json'
    with invite.open('x',encoding='utf-8') as f:
        json.dump(dict(schema='handocs.p6/1',origin=f'https://127.0.0.1:{http.server_port}',ca=pem.decode(),group='CI',token=join),f)
    if sys.platform=='win32':
        ready=Path(sys.argv[2]).resolve()
        path=Path(os.environ['LOCALAPPDATA'])/'HanDocs-P6/node/device.json'
        cmd=[sys.executable,'-IBS','-X','utf8','-u',str(root/'app/p6_worker.py'),'--windows-start','--models',str(ready/'models-data')]
    else:
        path=Path.home()/'.handocs-linux/device/device.json'
        cmd=[str(root/'handocs'),'join','--dedicated',str(invite),machine]
    assert not path.exists()
    done=subprocess.run(cmd,input=(machine+'\n').encode(),cwd=root,timeout=120)
    http.shutdown()
    if not (claimed.is_set() and approved.is_set() and done.returncode!=0 and json.loads(path.read_bytes())['token']==device):
        raise RuntimeError('Installation could not pair, claim and detect rejection')
    print('One-time invitation, device token, TLS, claim and revocation passed on '+sys.platform)
