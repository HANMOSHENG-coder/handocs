"""Small HTTPS transport shared by the two portable clients. No redirects or proxies."""
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import secrets
import ssl
import stat
import time


class Error(Exception):
    def __init__(self, status, message='请求未完成'):
        super().__init__(message)
        self.status = status
        self.message = message


LABEL = r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?'
PUBLIC = rf'https://{LABEL}\.{LABEL}\.ts\.net:8443'
TOKEN = r'[A-Za-z0-9_-]{43}'


class Link:
    def __init__(self, path, role):
        path = Path(path)
        try:
            if path.is_symlink() or not path.is_file() or path.stat().st_size > 16384:
                raise ValueError
            data = json.loads(path.read_bytes())
            self.origin, self.session = data['origin'], data['session']
            self.expires, self.token = data['expires'], data['token']
            if (role not in ('customer', 'supplier') or data['role'] != role or
                    data['schema'] != 'handocs.edge/1' or type(self.expires) is not int or
                    not re.fullmatch('[0-9a-f]{32}', self.session) or
                    not re.fullmatch(TOKEN, self.token)):
                raise ValueError
            if re.fullmatch(PUBLIC, self.origin) and 'test_pem' not in data:
                self.context = ssl.create_default_context()
                if not self.context.get_ca_certs() and os.path.isfile('/etc/ssl/cert.pem'):
                    self.context.load_verify_locations('/etc/ssl/cert.pem')
            elif re.fullmatch(r'https://127\.0\.0\.1:[1-9][0-9]{3,4}', self.origin):
                self.context = ssl.create_default_context(cadata=data['test_pem'])
            else:
                raise ValueError
            self.host, port = self.origin[8:].split(':')
            self.port = int(port)
            if self.port > 65535:
                raise ValueError
        except (ValueError, TypeError, KeyError, OSError, OverflowError):
            raise Error(400, '请核对本轮邀请文件及身份') from None
        self.role = role
        identity = '|'.join((self.origin, self.session, role, self.token))
        name = hashlib.sha256(identity.encode()).hexdigest()
        self.path = Path.home() / '.handocs-edge' / (name+'.key')
        self.key = None

    def bind(self):
        if time.time() >= self.expires:
            raise Error(410, '本轮邀请已过期')
        if self.path.parent.is_symlink():
            raise Error(403, '本机绑定文件夹不能是链接')
        self.path.parent.mkdir(mode=0o700, exist_ok=True)
        try:
            fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            with os.fdopen(fd, 'w', encoding='ascii') as fp:
                fp.write(secrets.token_urlsafe(32))
        except FileExistsError:
            pass
        if self.path.is_symlink() or not stat.S_ISREG(self.path.stat().st_mode) or self.path.stat().st_size != 43:
            raise Error(403, '本机绑定记录异常')
        self.key = self.path.read_text(encoding='ascii')
        if not re.fullmatch(TOKEN, self.key):
            raise Error(403, '请核对本机绑定记录')
        self.call('bind', {'key': self.key})

    def call(self, route, data=None, *, binary=False):
        if time.time() >= self.expires:
            raise Error(410, '本轮邀请已过期，请联系运营重新开通')
        secret = self.token if route == 'bind' else self.key
        if not secret or not re.fullmatch(r'[a-zA-Z0-9/-]+', route):
            raise Error(403, '请先绑定本机')
        raw = isinstance(data, bytes)
        body = data if raw else json.dumps(data or {}, ensure_ascii=False).encode()
        conn = http.client.HTTPSConnection(self.host, self.port, context=self.context, timeout=75)
        try:
            conn.request('POST', f'/v1/{self.role}/{route}', body, headers={
                'Content-Type': 'application/octet-stream' if raw else 'application/json',
                'Authorization': 'Bearer ' + secret,
            })
            response = conn.getresponse()
            if response.status != 200:
                raise Error(response.status, {
                    403: '邀请、绑定或身份不符', 409: '设备或订单状态已变化，请核对后重试',
                    410: '本轮联测已结束', 413: '超过本轮容量', 422: '文件或结果核对失败',
                    429: '请求较多，请稍后重试',
                }.get(response.status, '本次请求未完成，请核对平台和网络'))
            limit = (128 if binary else 5) * 1024**2
            content = response.read(limit + 1)
            if len(content) > limit:
                raise Error(413, '响应过大')
            if binary:
                return content
            value = json.loads(content)
            if not isinstance(value, dict):
                raise ValueError
            return value
        except (OSError, http.client.HTTPException):
            raise Error(0, '无法建立或保持与联测平台的安全连接') from None
        except (ValueError, RecursionError):
            raise Error(502, '无法识别平台响应') from None
        finally:
            conn.close()

