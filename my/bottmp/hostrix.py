#!/usr/bin/env python

import os
import re
import shutil
import ctypes
from ctypes import c_int, c_char_p
from http.server import HTTPServer, BaseHTTPRequestHandler
import threading
import signal
import requests
from datetime import datetime
import json
import base64
import secrets
import asyncio

FILE_PATH = os.environ.get('FILE_PATH', './.cache')
INTERVAL_SECONDS = int(os.environ.get('TIME', 100))
ENABLE_HTTPSERVER = os.environ.get('ENABLE_HTTPSERVER', 'true').lower() == 'true'
DEBUG = os.environ.get('DEBUG', 'false').lower() == 'true'
KEEPALIVE = os.environ.get('KEEPALIVE', 'false').lower() == 'true'
ENABLE_ARGO = os.environ.get('ENABLE_ARGO', 'true').lower() == 'true'

VLPATH = os.environ.get('VLPATH', 'startvl')
XHPPATH = os.environ.get('XHPPATH', '')
SNI = os.environ.get('SNI', 'www.yahoo.com')
SHORTID = os.environ.get('SHORTID', '')
REAL_PORT = os.environ.get('REAL_PORT', '')
SOCKS_PORT = os.environ.get('SOCKS_PORT', '')
SOCKS_USER = os.environ.get('SOCKS_USER', '')
SOCKS_PASS = os.environ.get('SOCKS_PASS', '')
LOCAL_DOMAIN = os.environ.get('LOCAL_DOMAIN', '')

PORT = int(os.environ.get('PORT') or os.environ.get('SERVER_PORT') or 3000)
V_PORT = os.environ.get('V_PORT', '8080')
CFIP = os.environ.get('CFIP', 'ip.sb')
CFPORT = os.environ.get('CFPORT', '443')
MYIP_URL = os.environ.get('MYIP_URL', '')

UUID = os.environ.get('UUID', '0405de91-1be7-440e-93ee-906c17a07112')
NEZHA_SERVER = os.environ.get('NEZHA_SERVER', 'my.tcguangda.eu.org')
NEZHA_KEY = os.environ.get('NEZHA_KEY', 'ilovehesufeng520')
NEZHA_PORT = os.environ.get('NEZHA_PORT', '443')
SUB_NAME = os.environ.get('SUB_NAME', 'hostrix')
SUB_URL = os.environ.get('SUB_URL', 'https://jy.tcgd.nyc.mn/upload-aac316c5-a112-40e1-9319-10d25e4e8d44')

ARGO_DOMAIN = os.environ.get('ARGO_DOMAIN', 'hx.kahu.nyc.mn')
ARGO_AUTH = os.environ.get('ARGO_AUTH', 'eyJhIjoiZDllZTU2YjkyYTAyMTFhODc2OGZkMzlkZjcwZjJlOGYiLCJ0IjoiNWY1YTBkMWYtYTQ5My00Mjg4LTgzNWYtM2RmNTlkOGY4ZWNjIiwicyI6IlpqSTVaVGcwTjJZdE1qUXpaQzAwT0RabExUazROamN0TTJFek1XRTRNV1UyTWpSbSJ9')
MY_DOMAIN = os.environ.get('MY_DOMAIN', '')

xray_lib = None
cloudflared_lib = None
agent_lib = None
xray_running = False
cloudflared_running = False
agent_running = False
REALITY_PBK = ''

def log(level, msg):
    if not DEBUG and level == "DEBUG":
        return
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    try:
        print(f"[{timestamp}] [{level}] {msg}", flush=True)
    except (BrokenPipeError, OSError):
        pass
def info(msg):
    log("INFO", msg)
def debug(msg):
    if DEBUG:
        log("DEBUG", msg)
def warn(msg):
    log("WARN", msg)

def createFolder(folderPath):
    if not os.path.exists(folderPath):
        os.makedirs(folderPath)
        debug(f"{folderPath} is created")
    else:
        debug(f"{folderPath} already exists")

def clean_string(s):
    if isinstance(s, str):
        result = re.sub(r'[\s,.]', '_', s)
        result = re.sub(r'_+', '_', result)
        return result.strip('_')
    return s

pathsToDelete = ['bot.so', 'web.so', 'npm.so', 'boot.log', 'tunnel.json', 'tunnel.yml', 'xconf', 'config.yml']

def cleanupOldFiles():
    for file in pathsToDelete:
        filePath = os.path.join(FILE_PATH, file)
        try:
            if os.path.exists(filePath):
                if os.path.isdir(filePath):
                    shutil.rmtree(filePath)
                    debug(f"{filePath} deleted (directory)")
                else:
                    os.remove(filePath)
                    debug(f"{filePath} deleted (file)")
        except Exception as err:
            debug(f"Failed to delete {filePath}: {err}")

class MyHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def do_GET(self):
        if self.path == '/':
            try:
                with open(os.path.join('index.html'), 'rb') as file:
                    content = file.read()
                self.send_response(200)
                self.send_header('Content-Type', 'text/html; charset=utf-8')
                self.end_headers()
                self.wfile.write(content)
            except FileNotFoundError:
                self.send_response(200)
                self.send_header('Content-Type', 'text/plain; charset=utf-8')
                self.end_headers()
                self.wfile.write(b'Hello, world')
            except Exception as e:
                self.send_response(500)
                self.end_headers()
                self.wfile.write(f'Server error: {str(e)}'.encode())
        else:
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b'Not found')

def start_http_server():
    try:
        server = HTTPServer(('0.0.0.0', PORT), MyHandler)
        info(f"✅ server is running on port {PORT}")
        server.serve_forever()
    except Exception as e:
        print(f"HTTP server stopped: {e}")

def generate_keys():
    from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
    from cryptography.hazmat.primitives import serialization

    private_key = X25519PrivateKey.generate()
    priv_der = private_key.private_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption()
    )
    pub_der = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    )
    PublicKey = base64.urlsafe_b64encode(pub_der[12:44]).decode().rstrip('=')
    PrivateKey = base64.urlsafe_b64encode(priv_der[16:48]).decode().rstrip('=')
    return PublicKey, PrivateKey

def get_files_for_architecture():
    arch = os.uname().machine
    is_arm = arch in ['arm', 'arm64', 'aarch64']
    suffix = '_arm' if is_arm else ''

    base_files = [
        {'file_name': 'web.so', 'file_url': f'https://github.com/kahunama/myfile/releases/download/native/web{suffix}.so'},
    ]
    if ENABLE_ARGO and V_PORT:
        base_files.append({
            'file_name': 'bot.so',
            'file_url': f'https://github.com/kahunama/myfile/releases/download/native/bot{suffix}.so'
        })
    if NEZHA_SERVER and NEZHA_PORT and NEZHA_KEY:
        base_files.append({
            'file_name': 'npm.so',
            'file_url': f'https://github.com/kahunama/myfile/releases/download/native/agent{suffix}.so'
        })
    return base_files

def authorize_files(file_paths):
    for f in file_paths:
        absolute = os.path.join(FILE_PATH, f)
        try:
            os.chmod(absolute, 0o755)
            debug(f"Empowerment success for {absolute}")
        except Exception as e:
            debug(f"Empowerment failed for {absolute}: {e}")

async def download_function(file_name, file_url):
    file_path = os.path.join(FILE_PATH, file_name)
    if os.path.exists(file_path):
        debug(f"{file_name} already exists, skip download")
        return True, True

    retries = 5
    for i in range(retries):
        try:
            def _sync_download():
                temp_path = f'{file_path}.part'
                with requests.get(file_url, stream=True, timeout=(10, 60)) as response:
                    response.raise_for_status()
                    with open(temp_path, 'wb') as f:
                        for chunk in response.iter_content(chunk_size=8192):
                            if chunk:
                                f.write(chunk)
                os.replace(temp_path, file_path)
            await asyncio.to_thread(_sync_download)
            return True, False
        except Exception as e:
            debug(f"Download {file_name} failed (Attempt {i+1}/{retries}): {e}")
            for candidate in (file_path, f'{file_path}.part'):
                if os.path.exists(candidate):
                    try:
                        os.remove(candidate)
                    except OSError as cleanup_error:
                        debug(f"Failed to remove incomplete download {candidate}: {cleanup_error}")
            if i < retries - 1:
                await asyncio.sleep(3)
            else:
                return False, False

async def download_files():
    files_to_download = get_files_for_architecture()
    if not files_to_download:
        debug("Can't find a file for the current architecture")
        return

    async def download_wrapper(f_name, f_url):
        success, existed = await download_function(f_name, f_url)
        if success:
            if not existed:
                debug(f"Downloaded {f_name} successfully")
            return f_name
        return None

    tasks = [download_wrapper(fi['file_name'], fi['file_url']) for fi in files_to_download]
    results = await asyncio.gather(*tasks)
    files_to_authorize = [f for f in results if f]
    authorize_files(files_to_authorize)

def argoType():
    if not ARGO_AUTH or not ARGO_DOMAIN:
        debug("ARGO_DOMAIN or ARGO_AUTH is empty, use quick tunnels")
        return

    if 'TunnelSecret' in ARGO_AUTH:
        with open(os.path.join(FILE_PATH, 'tunnel.json'), 'w') as f:
            f.write(ARGO_AUTH)
        tunnel_yaml = f"""tunnel: {ARGO_AUTH.split('"')[11]}
credentials-file: {os.path.join(FILE_PATH, 'tunnel.json')}
protocol: http2

ingress:
  - hostname: {ARGO_DOMAIN}
    service: http://localhost:{V_PORT}
    originRequest:
      noTLSVerify: true
  - service: http_status:404
"""
        with open(os.path.join(FILE_PATH, 'tunnel.yml'), 'w') as f:
            f.write(tunnel_yaml)
    else:
        debug("Use token connect to tunnel")

def get_cloudflared_config():
    config = {
        "Protocol": "http2",
        "LogLevel": "info" if DEBUG else "error",
        "Quiet": not DEBUG
    }

    if re.match(r'^[A-Z0-9a-z=]{120,250}$', ARGO_AUTH):
        config["Token"] = ARGO_AUTH
        config["Args"] = []
    elif 'TunnelSecret' in ARGO_AUTH:
        config["Args"] = ["--edge-ip-version", "auto", "--config",
                          os.path.join(FILE_PATH, 'tunnel.yml'), "run"]
    else:
        config["LogLevel"] = "info"
        config["Url"] = f"http://localhost:{V_PORT}"
        config["Args"] = ["--edge-ip-version", "auto", "--no-autoupdate",
                          "--logfile", os.path.join(FILE_PATH, 'boot.log')]

    return config

def get_agent_config():
    NEZHA_TLS_PORTS = {'443', '8443', '2096', '2087', '2083', '2053'}
    use_tls = NEZHA_PORT in NEZHA_TLS_PORTS
    return {
        "Debug": False,
        "Server": f"{NEZHA_SERVER}:{NEZHA_PORT}",
        "ClientSecret": NEZHA_KEY,
        "UUID": UUID,
        "DisableAutoUpdate": True,
        "DisableForceUpdate": True,
        "DisableCommandExecute": False,
        "GPU": False,
        "Temperature": False,
        "TLS": use_tls,
        "InsecureTLS": False,
        "ReportDelay": 4,
        "SkipConnectionCount": True,
        "SkipProcsCount": True,
        "DisableNat": False,
        "DisableSendQuery": False,
        "IPReportPeriod": 1800,
        "UseGiteeToUpgrade": False,
        "UseIPv6CountryCode": False,
        "Quiet": not DEBUG
    }

def load_so(name, so_path):
    try:
        lib = ctypes.CDLL(so_path)
        debug(f"Loaded {name}: {so_path}")
        return lib
    except Exception as e:
        debug(f"Failed to load {name}: {e}")
        return None

def _ffi_thread(name, start_fn, config_json, on_exit):
    try:
        code = start_fn(config_json.encode('utf-8'))
        debug(f"{name} exited with code: {code}")
    except Exception as e:
        debug(f"{name} FFI error: {e}")
    finally:
        on_exit()

def generate_config():
    global SHORTID, REALITY_PBK
    vlpath = '/' + str(VLPATH)
    xhppath = '/' + str(XHPPATH)

    PublicKey = None
    PrivateKey = None
    if REAL_PORT:
        PublicKey, PrivateKey = generate_keys()
        REALITY_PBK = PublicKey
        if not SHORTID:
            SHORTID = secrets.token_hex(8)

    config = {
        "log": {
            "access": "/dev/null",
            "error": "/dev/null",
            "loglevel": "none"
        },
        "dns": {
            "servers": [
                "https+local://8.8.8.8/dns-query"
            ]
        },
        "inbounds": [],
        "outbounds": [
            {
                "tag": "direct",
                "protocol": "freedom"
            },
            {
                "tag": "block",
                "protocol": "blackhole"
            }
        ]
    }

    if V_PORT:
        v_port = int(V_PORT)
        if VLPATH:
            config["inbounds"].append({
                "port": v_port,
                "listen": "::",
                "protocol": "vless",
                "settings": {
                    "clients": [
                        {
                            "id": UUID,
                            "level": 0
                        }
                    ],
                    "decryption": "none"
                },
                "streamSettings": {
                    "network": "ws",
                    "security": "none",
                    "wsSettings": {
                        "path": vlpath
                    }
                },
                "sniffing": {
                    "enabled": True,
                    "destOverride": [
                        "http",
                        "tls",
                        "quic"
                    ],
                    "metadataOnly": False
                }
            })
        elif XHPPATH:
            config["inbounds"].append({
                "port": v_port,
                "listen": "::",
                "protocol": "vless",
                "settings": {
                    "clients": [
                        {
                            "id": UUID
                        }
                    ],
                    "decryption": "none"
                },
                "streamSettings": {
                    "network": "xhttp",
                    "security": "none",
                    "xhttpSettings": {
                        "mode": "packet-up",
                        "path": xhppath
                    }
                },
                "sniffing": {
                    "enabled": True,
                    "destOverride": [
                        "http",
                        "tls",
                        "quic"
                    ],
                    "metadataOnly": False
                }
            })

    if REAL_PORT:
        real_port = int(REAL_PORT)
        config["inbounds"].append({
            "tag": "reality",
            "port": real_port,
            "listen": "::",
            "protocol": "vless",
            "settings": {
                "clients": [
                    {
                        "id": UUID,
                        "flow": "xtls-rprx-vision"
                    }
                ],
                "decryption": "none"
            },
            "streamSettings": {
                "network": "tcp",
                "security": "reality",
                "realitySettings": {
                    "show": False,
                    "dest": f"{SNI}:443",
                    "xver": 0,
                    "serverNames": [
                        SNI
                    ],
                    "privateKey": PrivateKey,
                    "shortIds": [
                        SHORTID
                    ]
                }
            },
            "sniffing": {
                "enabled": True,
                "destOverride": [
                    "http",
                    "tls"
                ],
                "metadataOnly": False
            }
        })

    if SOCKS_PORT:
        socks_port = int(SOCKS_PORT)
        config["inbounds"].append({
            "port": socks_port,
            "listen": "0.0.0.0",
            "protocol": "socks",
            "settings": {
                "auth": "password",
                "accounts": [
                    {
                        "user": SOCKS_USER,
                        "pass": SOCKS_PASS
                    }
                ],
                "udp": True,
                "ip": "::"
            }
        })

    return config

async def runweb():
    global xray_lib, xray_running

    so_path = os.path.join(FILE_PATH, 'web.so')
    if not os.path.exists(so_path):
        debug('web.so file not found, skip running')
        return
    if xray_running:
        debug('xray is already running, skip')
        return

    try:
        xray_lib = load_so('xray', so_path)
        if not xray_lib:
            return

        xray_lib.StartXray.argtypes = [c_char_p]
        xray_lib.StartXray.restype = c_int
        xray_lib.StopXray.argtypes = []
        xray_lib.StopXray.restype = c_int
        xray_lib.XrayVersion.argtypes = []
        xray_lib.XrayVersion.restype = c_char_p

        try:
            ver = xray_lib.XrayVersion()
            if ver:
                debug(f"xray version: {ver.decode()}")
        except Exception:
            pass

        config = generate_config()
        config_json = json.dumps(config)

        def on_exit():
            global xray_running
            xray_running = False

        xray_running = True
        t = threading.Thread(target=_ffi_thread,
                             args=('xray', xray_lib.StartXray, config_json, on_exit),
                             daemon=True)
        t.start()
        debug('xray started via FFI')
    except Exception as e:
        debug(f"xray FFI error: {e}")
        xray_running = False

def stopweb():
    global xray_lib, xray_running
    if not xray_lib or not xray_running:
        debug('xray not running, skip stop')
        return
    try:
        xray_lib.StopXray()
        debug('xray stop signal sent')
    except Exception as e:
        debug(f"xray stop error: {e}")

def runbot():
    global cloudflared_lib, cloudflared_running

    so_path = os.path.join(FILE_PATH, 'bot.so')
    if not os.path.exists(so_path):
        debug('bot.so file not found, skip running')
        return
    if cloudflared_running:
        debug('cloudflared is already running, skip')
        return

    try:
        cloudflared_lib = load_so('cloudflared', so_path)
        if not cloudflared_lib:
            return

        cloudflared_lib.StartCloudflared.argtypes = [c_char_p]
        cloudflared_lib.StartCloudflared.restype = c_int
        cloudflared_lib.StopCloudflared.argtypes = []
        cloudflared_lib.StopCloudflared.restype = c_int

        config = get_cloudflared_config()
        config_json = json.dumps(config)
        debug(f"cloudflared config: {config_json}")

        def on_exit():
            global cloudflared_running
            cloudflared_running = False

        cloudflared_running = True
        t = threading.Thread(target=_ffi_thread,
                             args=('cloudflared', cloudflared_lib.StartCloudflared, config_json, on_exit),
                             daemon=True)
        t.start()
        debug('cloudflared started via FFI')
    except Exception as e:
        debug(f"cloudflared FFI error: {e}")
        cloudflared_running = False

def stopbot():
    global cloudflared_lib, cloudflared_running
    if not cloudflared_lib or not cloudflared_running:
        debug('cloudflared not running, skip stop')
        return
    try:
        cloudflared_lib.StopCloudflared()
        debug('cloudflared stop signal sent')
    except Exception as e:
        debug(f"cloudflared stop error: {e}")

def runnpm():
    global agent_lib, agent_running

    so_path = os.path.join(FILE_PATH, 'npm.so')
    if not os.path.exists(so_path):
        debug('npm.so file not found, skip running')
        return
    if agent_running:
        debug('agent is already running, skip')
        return

    try:
        agent_lib = load_so('agent', so_path)
        if not agent_lib:
            return

        agent_lib.StartNezhaAgent.argtypes = [c_char_p]
        agent_lib.StartNezhaAgent.restype = c_int
        agent_lib.StopNezhaAgent.argtypes = []
        agent_lib.StopNezhaAgent.restype = c_int

        config = get_agent_config()
        config_json = json.dumps(config)
        debug(f"agent config: {config_json}")

        def on_exit():
            global agent_running
            agent_running = False

        agent_running = True
        t = threading.Thread(target=_ffi_thread,
                             args=('agent', agent_lib.StartNezhaAgent, config_json, on_exit),
                             daemon=True)
        t.start()
        debug('agent started via FFI')
    except Exception as e:
        debug(f"agent FFI error: {e}")
        agent_running = False

def stopnpm():
    global agent_lib, agent_running
    if not agent_lib or not agent_running:
        debug('agent not running, skip stop')
        return
    try:
        agent_lib.StopNezhaAgent()
        debug('agent stop signal sent')
    except Exception as e:
        debug(f"agent stop error: {e}")

async def runapp():
    if ENABLE_ARGO and V_PORT:
        argoType()
        runbot()
        await asyncio.sleep(5)
        debug('bot is running')
    else:
        debug('bot is not allowed, skip running')

    await runweb()
    await asyncio.sleep(1)
    debug('web is running')

    if NEZHA_SERVER and NEZHA_PORT and NEZHA_KEY:
        runnpm()
        await asyncio.sleep(1)
        debug('npm is running')
    else:
        debug('npm variable is empty, skip running')

async def keep_alive():
    if xray_running:
        debug("xray is already running")
    else:
        debug('xray runs again !')
        await runweb()

    await asyncio.sleep(5)

    if ENABLE_ARGO and V_PORT:
        if cloudflared_running:
            debug("cloudflared is already running")
        else:
            debug('cloudflared runs again !')
            runbot()

    await asyncio.sleep(5)

    if NEZHA_SERVER and NEZHA_PORT and NEZHA_KEY:
        if agent_running:
            debug("agent is already running")
        else:
            debug('agent runs again !')
            runnpm()

def getArgoDomainFromLog():
    bootfile_path = os.path.join(FILE_PATH, 'boot.log')
    if not os.path.exists(bootfile_path) or os.path.getsize(bootfile_path) == 0:
        return None
    with open(bootfile_path, 'r', encoding='utf-8') as f:
        content = f.read()
    matches = re.findall(r'info.*https://(.*trycloudflare\.com)', content)
    return matches[-1] if matches else None

def buildurl(argo_domain, MYIP, ISP):
    if LOCAL_DOMAIN:
        myaddress = LOCAL_DOMAIN
    else:
        myaddress = MYIP

    urls = []
    if V_PORT:
        if VLPATH:
            urls.append(f"vless://{UUID}@{CFIP}:{CFPORT}?encryption=none&security=tls&sni={argo_domain}"
                        f"&type=ws&host={argo_domain}&path=%2F{VLPATH}%3Fed%3D2560#{ISP}-{SUB_NAME}")
        elif XHPPATH:
            urls.append(f"vless://{UUID}@{CFIP}:{CFPORT}?encryption=none&security=tls&sni={argo_domain}"
                        f"&type=xhttp&host={argo_domain}&path=%2F{XHPPATH}%3Fed%3D2560&mode=packet-up#{ISP}-{SUB_NAME}")

    if REAL_PORT:
        urls.append(f"vless://{UUID}@{myaddress}:{REAL_PORT}?encryption=none&flow=xtls-rprx-vision"
                    f"&security=reality&sni={SNI}&fp=chrome&pbk={REALITY_PBK}&sid={SHORTID}"
                    f"&type=tcp&headerType=none#{ISP}-{SUB_NAME}-realtcp")

    if SOCKS_PORT:
        credentials = f"{SOCKS_USER}:{SOCKS_PASS}"
        b64 = base64.b64encode(credentials.encode()).decode()
        urls.append(f"socks://{b64}@{MYIP}:{SOCKS_PORT}#{ISP}-{SUB_NAME}")

    return "\n".join(urls)

async def extract_domains(MYIP, ISP):
    current_argo_domain = ''
    if ENABLE_ARGO and V_PORT:
        if ARGO_AUTH and ARGO_DOMAIN:
            current_argo_domain = ARGO_DOMAIN
        else:
            try:
                await asyncio.sleep(3)
                current_argo_domain = getArgoDomainFromLog()
                if not current_argo_domain:
                    debug('boot.log domain not found, retrying...')
                    await asyncio.sleep(10)
                    current_argo_domain = getArgoDomainFromLog()
                    if not current_argo_domain:
                        debug('Failed to obtain ArgoDomain.')
            except Exception as error:
                debug(f"Failed to get argo domain: {error}")

    if MY_DOMAIN:
        current_argo_domain = MY_DOMAIN
        debug(f'Overriding ArgoDomain with MY_DOMAIN: {current_argo_domain}')

    UPLOAD_DATA = buildurl(current_argo_domain, MYIP, ISP)
    debug(UPLOAD_DATA)
    return current_argo_domain, UPLOAD_DATA

def get_ip_and_isp():
    ipapiurl = ['https://api.ip.sb/geoip/', 'http://ip-api.com/json/']
    if MYIP_URL and MYIP_URL.strip():
        ipapiurl.append(MYIP_URL.strip())

    for url in ipapiurl:
        try:
            response = requests.get(url, timeout=3)
            data = response.json()
            raw_ip = data.get('ip') or data.get('query')
            if raw_ip:
                MYIP = f'[{raw_ip}]' if ':' in raw_ip and not raw_ip.startswith('[') else raw_ip
                country = data.get('country_code') or data.get('countryCode') or 'UN'
                isp_raw = data.get('isp', 'Unknown')
                ISP = f"{country}_{clean_string(isp_raw)}"
                return MYIP, ISP
        except requests.RequestException as error:
            debug(f"IP/ISP request failed for {url}: {error}")
            continue
        except (ValueError, TypeError, KeyError) as error:
            debug(f"Invalid IP/ISP response from {url}: {error}")
            continue

    return '1.1.1.1', 'UN'

async def cleanfiles():
    await asyncio.sleep(60)
    if KEEPALIVE:
        files_to_delete = []
    else:
        files_to_delete = [
            os.path.join(FILE_PATH, 'bot.so'),
            os.path.join(FILE_PATH, 'web.so'),
            os.path.join(FILE_PATH, 'npm.so'),
            os.path.join(FILE_PATH, 'tunnel.json'),
            os.path.join(FILE_PATH, 'tunnel.yml')
        ]
    for filePath in files_to_delete:
        try:
            if os.path.exists(filePath):
                if os.path.isdir(filePath):
                    shutil.rmtree(filePath)
                else:
                    os.remove(filePath)
                debug(f"{filePath} deleted")
        except Exception as error:
            debug(f"Failed to delete {filePath}: {error}")

async def upload_subscription(sub_name, upload_data, sub_url):
    timeout = (10, 30)
    data = json.dumps({"URL_NAME": sub_name, "URL": upload_data})
    headers = {'Content-Type': 'application/json', 'Content-Length': str(len(data))}

    def _sync_upload():
        response = requests.post(
            sub_url, data=data, headers=headers, verify=True, timeout=timeout
        )
        response.raise_for_status()
        return response.text

    try:
        result = await asyncio.to_thread(_sync_upload)
        debug("Subscription uploaded successfully")
        return True, result
    except requests.RequestException as error:
        debug(f"Subscription upload failed: {error}")
    except Exception as error:
        debug(f"Subscription upload failed: {error}")
    return False, None

async def subupload(initial_argo_domain, initial_upload_data, MYIP, ISP):
    previous_argo_domain = initial_argo_domain
    argo_domain = initial_argo_domain
    UPLOAD_DATA = initial_upload_data

    while True:
        if argo_domain != previous_argo_domain:
            uploaded, _ = await upload_subscription(SUB_NAME, UPLOAD_DATA, SUB_URL)
            if uploaded:
                previous_argo_domain = argo_domain
        else:
            debug("domain name has not been updated, no need to upload")

        await asyncio.sleep(INTERVAL_SECONDS)
        argo_domain, UPLOAD_DATA = await extract_domains(MYIP, ISP)

def gracefulExit(signum, frame):
    info(f'Shutting down ({signum})...')
    os.kill(os.getpid(), signal.SIGKILL)

signal.signal(signal.SIGINT, gracefulExit)
signal.signal(signal.SIGTERM, gracefulExit)

async def main():
    info("Starting Server...")
    createFolder(FILE_PATH)
    cleanupOldFiles()
    await download_files()
    await asyncio.sleep(5)

    MYIP, ISP = get_ip_and_isp()
    await runapp()

    argo_domain, UPLOAD_DATA = await extract_domains(MYIP, ISP)

    if ENABLE_HTTPSERVER:
        http_thread = threading.Thread(target=start_http_server, daemon=True)
        http_thread.start()
    else:
        debug('HTTP server disabled by ENABLE_HTTPSERVER=false')

    tasks = [asyncio.create_task(cleanfiles())]

    if SUB_URL and SUB_NAME:
        uploaded, _ = await upload_subscription(SUB_NAME, UPLOAD_DATA, SUB_URL)
        if not uploaded:
            debug('Initial subscription upload failed; services will continue running')
        if KEEPALIVE and ENABLE_ARGO and not ARGO_AUTH and not ARGO_DOMAIN:
            tasks.append(asyncio.create_task(subupload(argo_domain, UPLOAD_DATA, MYIP, ISP)))

    if KEEPALIVE:
        async def keep_alive_run():
            while True:
                await asyncio.sleep(INTERVAL_SECONDS)
                await keep_alive()
        tasks.append(asyncio.create_task(keep_alive_run()))

    try:
        await asyncio.gather(*tasks)
        while True:
            await asyncio.sleep(1)
    except (KeyboardInterrupt, SystemExit):
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nServer stopped by user")
    except Exception as error:
        debug(f"Fatal startup error: {error}")
