#!/usr/bin/env python3
import json
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.github.com"
WORKFLOWS = {
    "F02": "f02-timing.yml",
    "F03": "f03-scene.yml",
    "F04": "f04-render.yml",
    "F04B": "f04-b-bender.yml",
    "F04C": "f04-c-town.yml",
    "SMOKE": "smoke.yml",
}


class GithubError(RuntimeError):
    pass


class GithubActions:
    def __init__(self, token, repo, ref="main", prefix=""):
        self.token = token.strip()
        self.repo = repo.strip()
        self.ref = ref
        self.prefix = prefix.strip().strip("/")
        if self.prefix:
            self.prefix += "/"

    def _req(self, method, path, data=None):
        url = API + path
        body = json.dumps(data).encode() if data is not None else None
        req = urllib.request.Request(
            url,
            data=body,
            method=method,
            headers={
                "Authorization": f"Bearer {self.token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "Content-Type": "application/json",
                "User-Agent": "rustudio-master-of-watch",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                raw = resp.read()
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")[:300]
            raise GithubError(f"HTTP {exc.code} sur {path} : {detail}") from exc

    def _latest_run_id(self, workflow_file):
        data = self._req(
            "GET",
            f"/repos/{self.repo}/actions/workflows/{workflow_file}/runs?per_page=1",
        )
        runs = data.get("workflow_runs") or []
        return runs[0]["id"] if runs else None

    def dispatch(self, frigate, inputs):
        wf = WORKFLOWS.get(frigate.upper())
        if not wf:
            raise GithubError(f"frégate inconnue : {frigate}")
        before = self._latest_run_id(wf)
        self._req(
            "POST",
            f"/repos/{self.repo}/actions/workflows/{wf}/dispatches",
            {"ref": self.ref, "inputs": {k: str(v) for k, v in inputs.items()}},
        )
        for _ in range(20):
            time.sleep(3)
            rid = self._latest_run_id(wf)
            if rid and rid != before:
                return rid
        raise GithubError("workflow déclenché mais run introuvable")

    def run_status(self, run_id):
        d = self._req("GET", f"/repos/{self.repo}/actions/runs/{run_id}")
        return {
            "status": d.get("status"),
            "conclusion": d.get("conclusion"),
            "html_url": d.get("html_url"),
            "name": d.get("name"),
        }

    def busy_frigate(self):
        actifs = {"queued", "in_progress", "waiting", "requested", "pending"}
        for fr in ("F02", "F03", "F04", "F04B", "F04C"):
            st = self.latest_for(fr)
            if st and st.get("status") in actifs:
                return fr
        return None

    def latest_for(self, frigate):
        wf = WORKFLOWS.get(frigate.upper())
        if not wf:
            return None
        try:
            data = self._req(
                "GET",
                f"/repos/{self.repo}/actions/workflows/{wf}/runs?per_page=1",
            )
        except GithubError:
            return None
        runs = data.get("workflow_runs") or []
        if not runs:
            return None
        r = runs[0]
        return {
            "id": r["id"],
            "status": r.get("status"),
            "conclusion": r.get("conclusion"),
            "html_url": r.get("html_url"),
            "created_at": r.get("created_at"),
        }

    def _contents(self, path):
        full = self.prefix + path
        try:
            return self._req(
                "GET",
                f"/repos/{self.repo}/contents/{urllib.parse.quote(full)}?ref={self.ref}",
            )
        except GithubError:
            return None

    def file_exists(self, path):
        d = self._contents(path)
        return bool(d) and d.get("type") in ("file", "symlink")

    def read_json_file(self, path):
        import base64
        d = self._contents(path)
        if not d or d.get("type") != "file":
            return None
        content = d.get("content", "")
        if not content:
            return None
        try:
            return json.loads(base64.b64decode(content))
        except Exception:
            return None

    def read_file_bytes(self, path):
        import base64
        d = self._contents(path)
        if not d or d.get("type") != "file":
            return None
        content = d.get("content", "")
        if content:
            try:
                return base64.b64decode(content)
            except Exception:
                return None
        sha = d.get("sha")
        if not sha:
            return None
        try:
            blob = self._req("GET", f"/repos/{self.repo}/git/blobs/{sha}")
            return base64.b64decode(blob.get("content", ""))
        except GithubError:
            return None

    def put_bytes(self, path, data, message="update"):
        import base64
        payload = {
            "message": message,
            "content": base64.b64encode(data).decode("ascii"),
            "branch": self.ref,
        }
        existing = self._contents(path)
        if existing and existing.get("sha"):
            payload["sha"] = existing["sha"]
        full = self.prefix + path
        try:
            self._req("PUT", f"/repos/{self.repo}/contents/{urllib.parse.quote(full)}", payload)
            return True
        except GithubError as exc:
            print("[put_bytes]", exc, flush=True)
            return False

    def put_file(self, path, text, message="update"):
        return self.put_bytes(path, text.encode("utf-8"), message)

    def list_artifacts(self, run_id):
        try:
            d = self._req("GET", f"/repos/{self.repo}/actions/runs/{run_id}/artifacts")
            return d.get("artifacts", []) or []
        except GithubError:
            return []

    def download_artifact_zip(self, artifact_id):
        class _NoAuthRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, req, fp, code, msg, headers, newurl):
                newreq = super().redirect_request(req, fp, code, msg, headers, newurl)
                if newreq is not None:
                    for h in ("Authorization", "authorization"):
                        try:
                            newreq.remove_header(h)
                        except Exception:
                            pass
                return newreq

        req = urllib.request.Request(
            f"{API}/repos/{self.repo}/actions/artifacts/{artifact_id}/zip",
            headers={
                "Authorization": f"Bearer {self.token}",
                "Accept": "application/vnd.github+json",
                "User-Agent": "rustudio-master-of-watch",
            },
        )
        try:
            opener = urllib.request.build_opener(_NoAuthRedirect)
            with opener.open(req, timeout=600) as r:
                return r.read()
        except Exception as exc:
            print("[artifact] download err:", repr(exc), flush=True)
            return None


def human_status(st):
    if not st:
        return "aucun run"
    status = st.get("status")
    concl = st.get("conclusion")
    if status == "completed":
        icon = "✅" if concl == "success" else "❌"
        return f"{icon} {concl}"
    return f"⏳ {status}"
