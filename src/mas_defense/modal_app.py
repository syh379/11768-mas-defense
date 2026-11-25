"""Serves one open model on Modal, reachable only through Modal's own calls.

There is no web endpoint: the gated plans travel over the account's authenticated
connection, and the GPU container has no network access. The app lives only as long
as the script that opened it, so a finished or crashed run leaves nothing billing.
"""

import asyncio
import json
import os
import subprocess
import urllib.error
import urllib.request
from contextlib import contextmanager

import modal

from .backends import Served
from .serving import CONCURRENCY, CPUS, GPU, MEMORY_GIB, TRANSFORMERS, VLLM, wait_until_ready

MINUTE = 60
ADDRESS = "http://127.0.0.1:8000"

app = modal.App("mas-defense")
weights = modal.Volume.from_name("mas-defense-weights", create_if_missing=True)

image = (
    modal.Image.from_registry("nvidia/cuda:12.9.0-devel-ubuntu22.04", add_python="3.12")
    .entrypoint([])
    .uv_pip_install(f"vllm=={VLLM}", f"transformers=={TRANSFORMERS}")
    # gpt-oss needs its tokenizer's files, and the GPU container has no network to fetch them.
    .run_commands(
        "mkdir -p /encodings && python -c \"import urllib.request as u; "
        "[u.urlretrieve('https://openaipublic.blob.core.windows.net/encodings/' + n, '/encodings/' + n) "
        "for n in ('o200k_base.tiktoken', 'cl100k_base.tiktoken')]\"")
    .env({"HF_HOME": "/weights", "HF_XET_HIGH_PERFORMANCE": "1", "TIKTOKEN_ENCODINGS_BASE": "/encodings",
          "FLASHINFER_WORKSPACE_BASE": "/weights/flashinfer"})  # GPU code compiled at startup, kept for next time
)


@app.function(image=image, volumes={"/weights": weights}, cpu=4, timeout=60 * MINUTE)
def fetch(repo, revision):
    """Download the weights without a GPU waiting on them."""
    from huggingface_hub import snapshot_download

    snapshot_download(repo, revision=revision)
    weights.commit()


@app.cls(
    image=image, gpu=GPU, cpu=CPUS, memory=MEMORY_GIB * 1024,
    volumes={"/weights": weights}, block_network=True, max_containers=1,
    startup_timeout=30 * MINUTE, timeout=20 * MINUTE, scaledown_window=2 * MINUTE,
)
@modal.concurrent(max_inputs=CONCURRENCY)
class Model:
    repo: str = modal.parameter()
    revision: str = modal.parameter()
    args: str = modal.parameter(default="[]")

    @modal.enter()
    def start(self):
        from huggingface_hub import snapshot_download

        path = snapshot_download(self.repo, revision=self.revision, local_files_only=True)
        # vLLM would otherwise fill in sampling defaults from the model's own files.
        command = ["vllm", "serve", path, "--served-model-name", "model",
                   "--host", "127.0.0.1", "--port", "8000",
                   "--generation-config", "vllm", *json.loads(self.args)]
        self.server = subprocess.Popen(command, env={**os.environ, "HF_HUB_OFFLINE": "1"})
        self.problem = wait_until_ready(self.server, self.ready)

    def ready(self):
        try:
            return urllib.request.urlopen(f"{ADDRESS}/health", timeout=5).status == 200
        except OSError:
            return False

    @modal.method()
    def complete(self, body):
        if self.problem:
            raise RuntimeError(self.problem)
        request = urllib.request.Request(
            f"{ADDRESS}/v1/chat/completions", json.dumps(body).encode(),
            {"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=15 * MINUTE) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            raise RuntimeError(f"vLLM {error.code}: {error.read()[:500]!r}") from None

    @modal.exit()
    def stop(self):
        self.server.terminate()


@contextmanager
def connect(spec, minutes):
    """A backend for one model. Closing it stops the GPU.

    Calls use remote, not spawn: spawn sends replies over 8 KB through outside storage,
    which a container without network access can't reach.
    """
    with modal.enable_output(), app.run():
        fetch.remote(spec["repo"], spec["revision"])
        model = Model(repo=spec["repo"], revision=spec["revision"], args=json.dumps(spec["args"]))

        def call(body, left):
            return asyncio.run(asyncio.wait_for(model.complete.remote.aio(body), left))

        yield Served(spec, call, minutes)
