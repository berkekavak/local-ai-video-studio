"""Minimal ComfyUI HTTP client.

One job is: upload the inputs, POST the workflow to /prompt, poll
/history/<id> until it finishes, download the results through /view.
ComfyUI does the heavy lifting; this file only talks to it.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
import uuid
from pathlib import Path

import requests


class ComfyUIError(RuntimeError):
    pass


class ComfyClient:
    def __init__(self, base_url: str, timeout_sec: int = 28800,
                 poll_interval_sec: float = 2.0):
        self.base_url = base_url.rstrip("/")
        self.client_id = f"lavs-{uuid.uuid4().hex[:8]}"
        self.timeout_sec = timeout_sec
        self.poll_interval_sec = poll_interval_sec

    # ---------------------------------------------------------------- status

    def is_up(self) -> bool:
        try:
            return requests.get(f"{self.base_url}/system_stats", timeout=3).ok
        except requests.RequestException:
            return False

    def vram_stats(self) -> dict:
        r = requests.get(f"{self.base_url}/system_stats", timeout=10)
        r.raise_for_status()
        dev = r.json()["devices"][0]
        return {"total_mb": round(dev["vram_total"] / 1024**2),
                "free_mb": round(dev["vram_free"] / 1024**2)}

    def object_info(self) -> dict:
        """Every node class the server knows, with its inputs."""
        r = requests.get(f"{self.base_url}/object_info", timeout=60)
        r.raise_for_status()
        return r.json()

    def free_memory(self) -> None:
        """Unload models and clear caches (POST /free).

        Call this when switching between model families, for example from
        the image model to the video model. Both do not fit in RAM together
        on a 32 GB machine.
        """
        try:
            requests.post(f"{self.base_url}/free",
                          json={"unload_models": True, "free_memory": True},
                          timeout=30)
        except requests.RequestException as exc:
            print(f"  [comfy] /free failed (non-fatal): {exc}")

    def use_family(self, family: str) -> None:
        """Free memory when the model family changes.

        The image model, the H3 image-to-video model and the H3 reference
        model are three separate sets of weights of 4 to 26 GB. ComfyUI keeps
        the last one cached; loading the next one on top of it runs a 32 GB
        machine out of RAM and the render slows to a crawl. The family used
        last is remembered in output/work/last_family.txt.
        """
        from config import WORK_DIR
        marker = WORK_DIR / "last_family.txt"
        last = marker.read_text(encoding="utf-8").strip() if marker.exists() else ""
        if last and last != family:
            print(f"  [comfy] model family {last} -> {family}: freeing memory")
            self.free_memory()
        WORK_DIR.mkdir(parents=True, exist_ok=True)
        marker.write_text(family, encoding="utf-8")

    def interrupt(self) -> None:
        requests.post(f"{self.base_url}/interrupt", timeout=30)

    # ---------------------------------------------------------------- upload

    def upload(self, path: Path | str) -> str:
        """Upload an image, video or audio file to ComfyUI's input folder.

        Returns the server-side name to put into LoadImage / LoadVideo /
        LoadAudio nodes.
        """
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(path)
        with open(path, "rb") as f:
            r = requests.post(f"{self.base_url}/upload/image",
                              files={"image": (path.name, f, "application/octet-stream")},
                              data={"overwrite": "true"}, timeout=600)
        r.raise_for_status()
        return r.json()["name"]

    # ------------------------------------------------------------------- run

    def queue(self, workflow: dict) -> str:
        r = requests.post(f"{self.base_url}/prompt",
                          json={"prompt": workflow, "client_id": self.client_id},
                          timeout=60)
        if r.status_code != 200:
            try:
                detail = json.dumps(r.json(), indent=2)[:3000]
            except ValueError:
                detail = r.text[:3000]
            raise ComfyUIError(f"ComfyUI rejected the workflow ({r.status_code}):\n{detail}")
        return r.json()["prompt_id"]

    def wait(self, prompt_id: str) -> dict:
        deadline = time.time() + self.timeout_sec
        while time.time() < deadline:
            r = requests.get(f"{self.base_url}/history/{prompt_id}", timeout=30)
            r.raise_for_status()
            history = r.json()
            if prompt_id in history:
                entry = history[prompt_id]
                status = entry.get("status", {})
                if status.get("status_str") == "error":
                    msgs = [m for m in status.get("messages", []) if m[0] == "execution_error"]
                    raise ComfyUIError(f"workflow failed: {json.dumps(msgs)[:3000]}")
                if entry.get("outputs"):
                    return entry
            time.sleep(self.poll_interval_sec)
        raise ComfyUIError(f"timed out after {self.timeout_sec}s waiting for {prompt_id}")

    def download_outputs(self, history_entry: dict, dest_dir: Path) -> list[Path]:
        """Download every file the workflow produced."""
        dest_dir = Path(dest_dir)
        dest_dir.mkdir(parents=True, exist_ok=True)
        saved: list[Path] = []
        for node_output in history_entry.get("outputs", {}).values():
            for value in node_output.values():
                if not isinstance(value, list):
                    continue
                for item in value:
                    if not (isinstance(item, dict) and "filename" in item):
                        continue
                    # Loader nodes such as LoadVideo report their *input* file
                    # as well. Skip those, or the source clip comes back as
                    # if it were the result.
                    if item.get("type") == "input":
                        continue
                    params = {"filename": item["filename"],
                              "subfolder": item.get("subfolder", ""),
                              "type": item.get("type", "output")}
                    r = requests.get(f"{self.base_url}/view", params=params, timeout=600)
                    r.raise_for_status()
                    out = dest_dir / item["filename"].replace("/", "_").replace("\\", "_")
                    out.write_bytes(r.content)
                    saved.append(out)
        if not saved:
            raise ComfyUIError("workflow finished but produced no downloadable outputs")
        return saved

    def run(self, workflow: dict, dest_dir: Path) -> list[Path]:
        return self.download_outputs(self.wait(self.queue(workflow)), dest_dir)


def connect(settings: dict) -> ComfyClient:
    """Return a client for a running server, starting ComfyUI if configured."""
    c = settings["comfyui"]
    client = ComfyClient(c["base_url"], c.get("timeout_sec", 28800),
                         c.get("poll_interval_sec", 2.0))
    if client.is_up():
        return client
    if c.get("auto_launch") and c.get("comfyui_dir") and c.get("python_exe"):
        _launch(c["comfyui_dir"], c["python_exe"], c.get("launch_flags", []), client)
        return client
    raise SystemExit(
        f"ComfyUI is not reachable at {c['base_url']}.\n"
        "Start it (python main.py in your ComfyUI folder) or set auto_launch, "
        "comfyui_dir and python_exe in config/settings.json.")


def _launch(comfyui_dir: str, python_exe: str, flags: list[str],
            client: ComfyClient, wait_sec: int = 300) -> None:
    """Start ComfyUI as an independent process and wait for the API.

    Independent on purpose: a render keeps running when the script that
    queued it is interrupted.
    """
    cmd = [python_exe, "main.py", *flags]
    print(f"  [comfy] starting: {' '.join(cmd)}  (cwd={comfyui_dir})")
    kwargs: dict = {"cwd": comfyui_dir, "stdout": subprocess.DEVNULL,
                    "stderr": subprocess.DEVNULL, "stdin": subprocess.DEVNULL}
    if sys.platform == "win32":
        kwargs["creationflags"] = (subprocess.DETACHED_PROCESS
                                   | subprocess.CREATE_NEW_PROCESS_GROUP)
    else:
        kwargs["start_new_session"] = True
    proc = subprocess.Popen(cmd, **kwargs)
    deadline = time.time() + wait_sec
    while time.time() < deadline:
        if client.is_up():
            print("  [comfy] server is up")
            return
        if proc.poll() is not None:
            raise ComfyUIError(f"ComfyUI exited immediately (code {proc.returncode})")
        time.sleep(2)
    raise ComfyUIError(f"ComfyUI did not come up within {wait_sec}s")
