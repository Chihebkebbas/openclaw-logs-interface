import os
import glob
import json
import asyncio
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from sse_starlette.sse import EventSourceResponse
from pydantic import BaseModel
from dateutil.parser import parse as parse_date

app = FastAPI(title="OpenClaw LogViewer")

# Configuration for paths
# Prioritize env vars, then user default paths
USER_HOME = Path.home()
MOCK_DIR = Path("mock_logs").resolve()

# Default as per user request (User: "~/.openclaw/logs/config-audit.jsonl")
AUDIT_LOG_DEFAULT = USER_HOME / ".openclaw" / "logs" / "config-audit.jsonl"

SYSTEM_LOG_DIR_DEFAULT = Path("/tmp/openclaw") # User: "/tmp/openclaw/openclaw-YYYY-MM-DD.log"

# Helper to find the active log file
def get_log_paths():
    # Audit Log
    env_audit = os.getenv("AUDIT_LOG_PATH")
    if env_audit:
        audit_path = Path(env_audit)
    else:
        audit_path = AUDIT_LOG_DEFAULT
        if not audit_path.exists():
             # Fallback to local mock if testing
             mock_audit = MOCK_DIR / "config-audit.jsonl"
             if mock_audit.exists():
                 audit_path = mock_audit

    # System Log - Find latest by date pattern or fallback
    env_sys_dir = os.getenv("SYSTEM_LOG_DIR")
    if env_sys_dir:
        system_dir = Path(env_sys_dir)
    else:
        system_dir = SYSTEM_LOG_DIR_DEFAULT

    system_path = None
    
    # Try to find today's log or latest matching pattern in the target dir
    if system_dir.exists():
         try:
            today_str = datetime.now().strftime("%Y-%m-%d")
            # Try specific today file first
            expected_sys_log = system_dir / f"openclaw-{today_str}.log"
            if expected_sys_log.exists():
                system_path = expected_sys_log
            else:
                 # Check for any log in that dir
                logs = list(system_dir.glob("openclaw-*.log"))
                if logs:
                    system_path = sorted(logs)[-1] # Last one alphabetically
         except Exception:
             pass
    
    # Fallback to mock if nothing found
    if not system_path or not system_path.exists():
        mock_sys = list(MOCK_DIR.glob("openclaw-*.log"))
        if mock_sys:
             system_path = sorted(mock_sys)[-1]
                
    return audit_path, system_path

# Models
class LogEntry(BaseModel):
    raw: Dict[str, Any]
    type: str # 'audit' or 'system'
    timestamp: float # unified timestamp for sorting

# Helpers
def parse_audit_line(line: str) -> Optional[LogEntry]:
    try:
        data = json.loads(line)
        # Parse timestamp string like "2026-02-18T15:58:38.141Z"
        ts_str = data.get("ts")
        ts = 0.0
        if ts_str:
            try:
                # dateutil handles ISO + Z automatically
                dt = parse_date(ts_str)
                ts = dt.timestamp()
            except:
                ts = datetime.now().timestamp()
        return LogEntry(raw=data, type="audit", timestamp=ts)
    except:
        return None

def parse_system_line(line: str) -> Optional[LogEntry]:
    try:
        data = json.loads(line)
        # System logs: "time": "2026-02-19T17:08:21.921Z"
        ts_val = data.get("time")
        ts = 0.0
        
        if isinstance(ts_val, str):
            try:
                dt = parse_date(ts_val)
                ts = dt.timestamp()
            except:
                pass
        elif isinstance(ts_val, (int, float)):
             # Fallback for old mock format if mixed
             if ts_val > 10000000000:
                 ts = ts_val / 1000.0
             else:
                 ts = float(ts_val)
        
        return LogEntry(raw=data, type="system", timestamp=ts)
    except:
        return None

async def log_generator(log_type: str, request: Request):
    """
    Generator for SSE. Tails the file.
    """
    audit_path, system_path = get_log_paths()
    target_path = audit_path if log_type == "audit" else system_path
    
    if not target_path or not target_path.exists():
        yield {"event": "error", "data": f"Log file not found: {str(target_path)}"}
        return

    # "Tail -f" implementation
    # We open the file and seek to the end, then watch for new data.
    with open(target_path, "r") as f:
        # Move to end
        f.seek(0, 2)
        
        while True:
            if await request.is_disconnected():
                break
                
            line = f.readline()
            if line:
                entry = None
                if log_type == "audit":
                    entry = parse_audit_line(line)
                else:
                    entry = parse_system_line(line)
                
                if entry:
                    yield {"data": json.dumps(entry.dict())}
            else:
                await asyncio.sleep(0.5)

# Routes
@app.get("/api/logs/{log_type}")
def get_logs(log_type: str, limit: int = 100, search: Optional[str] = None):
    audit_path, system_path = get_log_paths()
    target_path = audit_path if log_type == "audit" else system_path
    
    # If path is mocked or real, we return it so frontend can see what we are loading
    path_str = str(target_path) if target_path else "Not found"
    
    if not target_path or not target_path.exists():
        return {"error": "File not found", "path": path_str, "logs": []}
    
    results = []
    
    try:
        # Read last N lines roughly
        # This simple approach reads full file logic which might be heavy for GB logs
        # but optimized for 'minimalist dashboard' request.
        # For production large files, we'd use 'tail' command via subprocess or seek.
        
        # Check file size, if > 10MB, warn or truncate?
        # Let's trust it mimics 'tail' for the initial load.
        
        with open(target_path, "r") as f:
            lines = f.readlines()
            
        # Parse and filter (newest first)
        for line in reversed(lines):
            if len(results) >= limit:
                break
                
            entry = None
            if log_type == "audit":
                entry = parse_audit_line(line)
            else:
                entry = parse_system_line(line)
                
            if entry:
                # Text filter
                if search:
                    if search.lower() not in json.dumps(entry.raw).lower():
                        continue
                results.append(entry)
                
        return {"logs": results, "path": path_str}
        
    except Exception as e:
        return {"error": str(e), "logs": [], "path": path_str}

@app.get("/api/stream/{log_type}")
async def stream_logs(log_type: str, request: Request):
    return EventSourceResponse(log_generator(log_type, request))

@app.get("/", response_class=HTMLResponse)
def read_root():
    html_path = Path("frontend/index.html")
    if html_path.exists():
        return html_path.read_text()
    return "Frontend not found"

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
