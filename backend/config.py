import os
from dotenv import load_dotenv

load_dotenv()

# Corporate proxy SSL certs (only set if the cert file exists locally)
_cert_path = os.getenv("SSL_CERT_FILE", r"C:\certs\zscaler.pem")
if os.path.exists(_cert_path):
    os.environ["GRPC_DEFAULT_SSL_ROOTS_FILE_PATH"] = _cert_path
    os.environ["SSL_CERT_FILE"] = _cert_path
    os.environ["REQUESTS_CA_BUNDLE"] = _cert_path

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
