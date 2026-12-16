"""Load the ComfyUI API workflows in /workflows.

Node ids in these files are words, not numbers ("prompt", "noise", "save"),
so the code that fills them in reads like what it does.

Model loader nodes are named after a key in ``settings["models"]``
(``h3_i2v_unet``, ``klein_vae`` ...). ``load()`` copies the file name from
the settings into the node, which is how you switch to another quantization
without touching a workflow.
"""

from __future__ import annotations

import json

from config import WORKFLOW_DIR

_NAME_FIELDS = ("unet_name", "clip_name", "vae_name", "lora_name", "ckpt_name")


def load(name: str, settings: dict) -> dict:
    with open(WORKFLOW_DIR / f"{name}.json", "r", encoding="utf-8") as f:
        wf = json.load(f)
    models = settings.get("models", {})
    for node_id, node in wf.items():
        if node_id in models and models[node_id]:
            for field in _NAME_FIELDS:
                if field in node["inputs"]:
                    node["inputs"][field] = models[node_id]
    return wf


def required_nodes(name: str) -> set[str]:
    """Node classes a workflow needs (used by tools/check_setup.py)."""
    with open(WORKFLOW_DIR / f"{name}.json", "r", encoding="utf-8") as f:
        return {node["class_type"] for node in json.load(f).values()}
