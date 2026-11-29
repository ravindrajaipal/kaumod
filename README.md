# KAUMOD (v1.0.1)

Zero-dependency, pure-Python autonomous cognitive execution engine. The repository keeps the original root-level modules for compatibility and provides the organized `apex_core/` package used by the documented commands.

## Quickstart

### Standalone CLI
```bash
python3 apex_standalone.py --version
python3 apex_standalone.py --command "Report telemetry status"
python3 apex_standalone.py --benchmark
python3 apex_standalone.py
```

### Web UI
```bash
python3 apex_core/ui/server.py
```
Open http://127.0.0.1:8080. Set `APEX_PORT` to change the port.

### Install
```bash
python -m pip install -e .
kaumod --version
```

## Package layout

- `apex_core/brain/` — orchestrator and prompt/LLM coordination
- `apex_core/tools/` — tool base, registry, code runner, system tools
- `apex_core/memory/` — episodic and vector memory
- `apex_core/audio/` — STT, TTS, and voice activity detection
- `apex_core/core/` — configuration, event bus, and execution state
- `apex_core/benchmarks/` — metrics, functional, stress, and security suites
- `apex_core/ui/` — HTTP server and dashboard

Original root-level source files are intentionally retained; package files are organized copies so existing paths are not removed.

## Configuration

KAUMOD supports optional LLM provider configuration through environment variables. Keep API keys out of source control.

```bash
# Gemini
export APEX_LLM_PROVIDER=gemini
export GEMINI_API_KEY="your-key"
export APEX_LLM_MODEL="gemini-2.5-flash"

# Local Ollama
export APEX_LLM_PROVIDER=ollama
export APEX_LLM_BASE_URL="http://localhost:11434"
export APEX_LLM_MODEL="llama3"

# OpenAI-compatible provider
export APEX_LLM_PROVIDER=openai
export APEX_LLM_API_KEY="your-key"
export APEX_LLM_MODEL="gpt-4o-mini"
```

## Verification

Run the checks from the repository root:

```bash
python -m unittest apex_core.benchmarks.security_audit_test
python apex_core/benchmarks/test_suite.py
python apex_core/benchmarks/stress_test_suite.py
```

## Security note

The AST validator in the code runner is a defense-in-depth check, not an operating-system sandbox. Do not execute untrusted code without process/container isolation, resource limits, and restricted filesystem/network access.
