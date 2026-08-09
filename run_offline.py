#!/usr/bin/env python3
import os
import sys
import subprocess
import webbrowser
import time
import socket
from pathlib import Path

# Root directory of the project
ROOT_DIR = Path(__file__).resolve().parent

def print_header():
    print("=" * 60)
    print("      HANDWRITTEN NOTES GENERATOR - OFFLINE LAUNCHER")
    print("=" * 60)

def check_python_dependencies():
    print("[*] Checking Python dependencies...")
    required = {
        "fastapi": "fastapi",
        "uvicorn": "uvicorn",
        "multipart": "python-multipart",
        "pydantic": "pydantic",
        "numpy": "numpy",
        "cv2": "opencv-python",
        "PIL": "pillow"
    }
    missing = []
    for module, package in required.items():
        try:
            if module == "multipart":
                import multipart
            elif module == "cv2":
                import cv2
            elif module == "PIL":
                import PIL
            else:
                __import__(module)
        except ImportError:
            missing.append(package)
    
    if missing:
        print(f"[!] Missing Python dependencies: {', '.join(missing)}")
        print("[*] Attempting to install missing packages...")
        try:
            # We use requirements-production.txt as reference
            req_file = ROOT_DIR / "projects" / "requirements-production.txt"
            if req_file.exists():
                subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", str(req_file)])
            else:
                subprocess.check_call([sys.executable, "-m", "pip", "install"] + missing)
            print("[+] Dependencies installed successfully!")
        except Exception as e:
            print(f"[-] Failed to install dependencies automatically: {e}")
            print("[!] Please run: pip install -r projects/requirements-production.txt")
            sys.exit(1)
    else:
        print("[+] All Python dependencies are satisfied.")

def build_frontend():
    print("[*] Checking frontend build status...")
    frontend_dist = ROOT_DIR / "frontend" / "dist"
    frontend_dir = ROOT_DIR / "frontend"
    
    if frontend_dist.exists() and (frontend_dist / "index.html").exists():
        print("[+] Pre-built frontend assets found.")
        return

    print("[!] Frontend build not found. Building now...")
    if not (frontend_dir / "package.json").exists():
        print("[-] Error: frontend folder or package.json not found.")
        sys.exit(1)

    try:
        # Check if npm is installed
        subprocess.run(["npm", "--version"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    except (subprocess.SubprocessError, FileNotFoundError):
        print("[-] Error: Node.js/npm is not installed or not in PATH.")
        print("[-] To run offline, please install Node.js (https://nodejs.org) to build the frontend, or build it on an internet-connected machine.")
        sys.exit(1)

    print("[*] Installing frontend dependencies (npm install)...")
    try:
        subprocess.check_call(["npm", "install"], cwd=str(frontend_dir), shell=True)
        print("[*] Compiling frontend production bundle (npm run build)...")
        subprocess.check_call(["npm", "run", "build"], cwd=str(frontend_dir), shell=True)
        print("[+] Frontend build completed successfully!")
    except Exception as e:
        print(f"[-] Failed to build frontend: {e}")
        sys.exit(1)

def is_port_in_use(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(('127.0.0.1', port)) == 0

def start_server():
    port = 8000
    while is_port_in_use(port):
        print(f"[!] Port {port} is already in use. Trying next port...")
        port += 1
    
    url = f"http://127.0.0.1:{port}"
    print(f"\n[+] Starting local server at {url} ...")
    print("[*] Press Ctrl+C in this terminal window to stop the application.")
    
    # Run browser launcher in a daemon thread so it runs after uvicorn starts
    def open_browser():
        time.sleep(1.5)
        print(f"[+] Opening your web browser to: {url}")
        webbrowser.open(url)
    
    import threading
    threading.Thread(target=open_browser, daemon=True).start()

    # Add folders to path so FastAPI imports work correctly
    sys.path.insert(0, str(ROOT_DIR))
    sys.path.insert(0, str(ROOT_DIR / "projects"))

    # Force local/offline configuration overrides
    os.environ["HANDWRITING_AUTH_MODE"] = "none"
    os.environ["HANDWRITING_STORAGE_BACKEND"] = "local"
    os.environ["HANDWRITING_JOB_BACKEND"] = "local"
    
    import uvicorn
    uvicorn.run("projects.backend.main:app", host="127.0.0.1", port=port, reload=False)

if __name__ == "__main__":
    print_header()
    check_python_dependencies()
    build_frontend()
    start_server()
