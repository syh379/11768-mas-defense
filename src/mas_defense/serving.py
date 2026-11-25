"""What the model runs on. No Modal import, so the client and tests can read it."""

import time

VLLM = "0.21.0"
TRANSFORMERS = "5.8.1"
GPU = "H100"
CPUS = 16  # vLLM compiles GPU code as it starts, which took 7 to 20 minutes with 4
MEMORY_GIB = 32
CONCURRENCY = 64

# Modal's list prices on Nov 23, 2026, in dollars per second.
PRICE = 0.001097 + CPUS * 0.00001314 + MEMORY_GIB * 0.00000222


def dollars(minutes):
    return minutes * 60 * PRICE


def wait_until_ready(server, ready, pause=2):
    """Wait for a server to come up. Returns what went wrong, or None.

    It doesn't raise. A container that fails to start is started again by Modal, over and over
    and with the GPU billed each time, so the problem is kept for the first call to report.
    """
    while not ready():
        if server.poll() is not None:
            return f"vLLM exited with code {server.returncode} while starting"
        time.sleep(pause)
