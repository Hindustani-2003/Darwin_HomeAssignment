from __future__ import annotations
import json, time
from pathlib import Path

class Trace:
    def __init__(self, path: Path):
        self.path = path; path.parent.mkdir(parents=True, exist_ok=True)
    def add(self, step, agent, event, tool=None, args=None, status="ok", latency_ms=0):
        record = {"step": step, "agent": agent, "event": event, "tool": tool,
                  "args": args or {}, "status": status, "latency_ms": round(latency_ms, 2)}
        with self.path.open("a", encoding="utf-8") as f: f.write(json.dumps(record, ensure_ascii=False)+"\n")
    def timed(self, step, agent, tool, args, fn):
        self.add(step, agent, "tool_call", tool, args)
        started=time.perf_counter()
        try:
            result=fn(); self.add(step, agent, "tool_result", tool, {}, "ok", (time.perf_counter()-started)*1000); return result
        except Exception as e:
            self.add(step, agent, "error", tool, {"error":str(e)}, "error", (time.perf_counter()-started)*1000); raise
