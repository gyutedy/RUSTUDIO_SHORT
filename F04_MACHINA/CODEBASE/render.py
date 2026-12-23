#!/usr/bin/env python3
import argparse
import base64
import json
import os
import subprocess
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAX_POSES = 3000


class Mcp:
    def __init__(self, url, token):
        self.url = url
        self.token = token
        self.id = 0

    def call(self, method, params=None):
        self.id += 1
        body = json.dumps({"jsonrpc": "2.0", "id": self.id, "method": method,
                           "params": params or {}}).encode("utf-8")
        req = urllib.request.Request(
            self.url,
            data=body,
            method="POST",
            headers={
                "Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream",
                "User-Agent": "rustudio-render",
            },
        )
        with urllib.request.urlopen(req, timeout=600) as resp:
            raw = resp.read().decode("utf-8", "replace")
        return self._parse(raw)

    def _parse(self, raw):
        raw = raw.strip()
        if raw.startswith("{"):
            return json.loads(raw)
        for line in raw.splitlines():
            if line.startswith("data:"):
                payload = line[5:].strip()
                if payload and payload != "[DONE]":
                    return json.loads(payload)
        raise RuntimeError(f"unexpected MCP response: {raw[:300]}")

    def tool(self, name, arguments=None):
        res = self.call("tools/call", {"name": name, "arguments": arguments or {}})
        if "error" in res:
            raise RuntimeError(f"MCP {name}: {res['error']}")
        result = res.get("result", {})
        if result.get("isError"):
            raise RuntimeError(f"MCP tool {name}: {str(result.get('content'))[:400]}")
        content = result.get("content") or []
        texts = [c.get("text", "") for c in content if c.get("type") == "text"]
        return "\n".join(texts)


def launch_rustudio(place, port):
    env = os.environ.copy()
    env["RUSTUDIO_DETERMINISTIC"] = "1"
    cmd = ["rustudio", str(place), "--mcp", "--mcp-port", str(port)]
    print("[render] launching:", " ".join(cmd), flush=True)
    return subprocess.Popen(cmd, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def wait_mcp(mcp, tries=40):
    for i in range(tries):
        try:
            mcp.call("initialize", {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "rustudio-render", "version": "1.0"},
            })
            return
        except Exception:
            time.sleep(2)
    raise RuntimeError("rustudio MCP not reachable")


def collect_pngs(chunks_dir):
    return sorted(p for p in Path(chunks_dir).rglob("*.png") if p.is_file())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--place", default=str(ROOT / "F03_FULGUR/OUT/place.rbxlx"))
    ap.add_argument("--poses", default=str(ROOT / "F03_FULGUR/OUT/poses.json"))
    ap.add_argument("--timing", default=str(ROOT / "F02_GRIMALDUS/OUT/timing.json"))
    ap.add_argument("--out", default=str(ROOT / "F04_MACHINA/OUT"))
    ap.add_argument("--mcp-url", default="http://127.0.0.1:8765/mcp")
    ap.add_argument("--token", default=os.environ.get("RUSTUDIO_MCP_TOKEN", "rustudio-local"))
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--launch", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    out = Path(a.out)
    chunks_dir = out / "chunks"
    chunks_dir.mkdir(parents=True, exist_ok=True)
    pose_path = Path(a.poses)
    if pose_path.exists():
        poses_data = json.loads(pose_path.read_text(encoding="utf-8"))
        poses = poses_data["poses"]
        fps = poses_data.get("fps", 30)
    else:
        poses = []
        fps = 30
        timing_path = Path(a.timing)
        total = 0
        if timing_path.exists():
            total = int((json.loads(timing_path.read_text(encoding="utf-8"))
                         .get("meta") or {}).get("total_frames") or 0)
        chunks = [list(range(i, min(i + MAX_POSES, total))) for i in range(0, total, MAX_POSES)]
        manifest = {"fps": fps, "total_frames": total,
                    "chunk_sizes": [len(c) for c in chunks], "frames": []}
        (out / "frames_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        print(json.dumps(manifest, indent=2))
        return
    chunks = [poses[i:i + MAX_POSES] for i in range(0, len(poses), MAX_POSES)]

    if a.dry_run:
        manifest = {"fps": fps, "total_frames": len(poses), "chunk_sizes": [len(c) for c in chunks],
                    "frames": []}
        (out / "frames_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        print(json.dumps(manifest, indent=2))
        return

    proc = launch_rustudio(a.place, a.port) if a.launch else None
    try:
        mcp = Mcp(a.mcp_url, a.token)
        wait_mcp(mcp)
        place = str(Path(a.place).resolve())
        mcp.tool("open_place", {"file": place})
        mcp.tool("run_luau", {
            "code": "require(game.ServerScriptService.Director); return _G.RS_TOTAL_FRAMES",
            "target": "edit",
        })
        for idx, chunk in enumerate(chunks):
            target = chunks_dir / f"part_{idx:02d}"
            target.mkdir(parents=True, exist_ok=True)
            print(f"[render] chunk {idx + 1}/{len(chunks)} ({len(chunk)} poses)", flush=True)
            mcp.tool("shot_path", {
                "poses": chunk,
                "dir": str(target.resolve()),
                "overwrite": True,
            })
        pngs = collect_pngs(chunks_dir)
        if len(pngs) < len(poses):
            raise RuntimeError(f"rendered {len(pngs)} frames, expected {len(poses)}")
        manifest = {
            "fps": fps,
            "total_frames": len(poses),
            "chunk_sizes": [len(c) for c in chunks],
            "frames": [str(p) for p in pngs],
        }
        (out / "frames_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        print(json.dumps({"frames": len(pngs), "chunks": len(chunks)}, indent=2))
    finally:
        if proc is not None:
            proc.terminate()
            try:
                proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                proc.kill()


if __name__ == "__main__":
    main()
