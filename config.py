import os
from dotenv import load_dotenv

load_dotenv()

# Point gRPC/SSL to the Zscaler corporate cert so Gemini API calls work behind the proxy
os.environ["GRPC_DEFAULT_SSL_ROOTS_FILE_PATH"] = r"C:\certs\zscaler.pem"
os.environ["SSL_CERT_FILE"] = r"C:\certs\zscaler.pem"
os.environ["REQUESTS_CA_BUNDLE"] = r"C:\certs\zscaler.pem"

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY")