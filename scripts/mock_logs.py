import os, json, time, random, datetime
from pathlib import Path

# Base paths - simulating user's environment structure inside our project for testing
PROJECT_ROOT = Path(__file__).resolve().parent.parent
MOCK_BASE = PROJECT_ROOT / "mock_logs"

AUDIT_LOG_FILE = MOCK_BASE / "config-audit.jsonl"
SYSTEM_LOG_FILE = MOCK_BASE / f"openclaw-{datetime.datetime.now().strftime('%Y-%m-%d')}.log"

def ensure_dirs():
    AUDIT_LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    SYSTEM_LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

def mock_audit():
    ensure_dirs()
    ts = datetime.datetime.now().isoformat() + "Z"
    events = ["config.write", "config.read", "hooks.enable", "hooks.disable"]
    event = random.choice(events)
    
    # Varied config paths
    paths = [
        "/home/malek/.openclaw/openclaw.json",
        "/home/malek/.openclaw/config/remote.json",
        "/home/malek/.openclaw/hooks/manifest.json"
    ]
    
    log = {
        "ts": ts,
        "source": "config-io",
        "event": event,
        "configPath": random.choice(paths),
        "pid": random.randint(20000, 60000),
        "cwd": "/home/malek",
        "result": "rename" if "write" in event else "success"
    }
    
    with open(AUDIT_LOG_FILE, "a") as f:
        f.write(json.dumps(log) + "\n")
    print(f"Added audit log: {log['event']}")

def mock_system():
    ensure_dirs()
    ts = datetime.datetime.now().isoformat() + "Z"
    level = random.choice(["INFO", "ERROR", "WARN", "DEBUG"])
    
    messages = [
        "Gateway service appears enabled. Stop it first.",
        "Tip: openclaw gateway stop",
        "Connection refused on port 8080",
        "Loading module 'network-layer'",
        "Sync completed successfully"
    ]
    
    # Varied source files
    files = [
        {"name": "subsystem.js", "path": "src/core/subsystem.js"},
        {"name": "gateway.js", "path": "src/net/gateway.js"},
        {"name": "auth.ts", "path": "src/security/auth.ts"},
        {"name": "main.go", "path": "src/backend/main.go"}
    ]
    finfo = random.choice(files)
    
    log = {
        "0": random.choice(messages),
        "_meta": {
            "runtime": "node",
            "logLevelName": level,
            "path": {
                "fileName": finfo["name"],
                "filePath": finfo["path"],
                "method": "console.error"
            }
        },
        "time": ts
    }
    
    with open(SYSTEM_LOG_FILE, "a") as f:
        f.write(json.dumps(log) + "\n")
    print(f"Added system log: {log['_meta']['logLevelName']}")

if __name__ == "__main__":
    print(f"Mocking logs at:\n{AUDIT_LOG_FILE}\n{SYSTEM_LOG_FILE}")
    try:
        while True:
            if random.random() < 0.4: mock_audit()
            if random.random() < 0.6: mock_system()
            time.sleep(random.uniform(0.5, 2.0))
    except KeyboardInterrupt:
        print("Stopped.")
