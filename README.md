# KAUMOD (v1.0.0)

Zero-dependency, pure Python standard-library autonomous cognitive execution engine (`apex_core` + `apex_standalone.py`).

## Quickstart

### 1. Run Standalone CLI
```bash
python3 apex_standalone.py --version
python3 apex_standalone.py --command "Report telemetry status"
python3 apex_standalone.py --benchmark
python3 apex_standalone.py   # interactive shell
```

### 2. Launch Web UI Dashboard
```bash
python3 apex_core/ui/server.py
```
Open `http://localhost:8080` in your browser (override port with `APEX_PORT=9000`).

### 3. Install as Python Package
```bash
pip install -e .
kaumod --version
```

## Optional Live LLM Configuration
By default KAUMOD runs offline with its local deterministic orchestrator. To connect a live LLM provider, set environment variables:

```bash
# Gemini API
export APEX_LLM_PROVIDER=gemini
export GEMINI_API_KEY="your-key"
export APEX_LLM_MODEL="gemini-2.5-flash"
export APEX_LLM_TIMEOUT="20"

# Local Ollama
export APEX_LLM_PROVIDER=ollama
export APEX_LLM_BASE_URL="http://localhost:11434"
export APEX_LLM_MODEL="llama3"

# OpenAI-Compatible API
export APEX_LLM_PROVIDER=openai
export APEX_LLM_API_KEY="your-key"
export APEX_LLM_MODEL="gpt-4o-mini"
```

## Verification & Tests
```bash
python3 -m unittest apex_core/benchmarks/security_audit_test.py
python3 apex_core/benchmarks/test_suite.py
python3 apex_core/benchmarks/stress_test_suite.py
```
