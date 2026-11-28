# Compute setup (pilot)

Use a Google Cloud G2 instance with one NVIDIA L4 GPU, subject to quota and credit eligibility. Do not start an instance until pricing and billing are confirmed. Use a GPU-enabled Linux image with working NVIDIA drivers.

Verify with `nvidia-smi`. Install Ollama using its official Linux instructions (https://docs.ollama.com/linux), then run:

    ollama pull gpt-oss:20b
    ollama list
    ollama run gpt-oss:20b "Return only the number 2."

Record the model digest, Ollama version, driver version, region and hourly price. Keep Ollama bound to localhost. Stop the VM when not actively running experiments; disks can continue to incur costs. Budget alerts are not hard spending caps.

Run unit tests from the repository root: `python3 -m unittest discover -s tests`.

The full fishery and governance engine is not implemented yet. Do not start production runs until the paper's mechanics are verified and a pilot is complete.
