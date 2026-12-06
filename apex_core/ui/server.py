"""Local-only KAUMOD web UI server.

The UI exposes powerful agent and tool-execution capabilities. By default it
must only listen on loopback and must reject cross-origin browser requests.
"""
import asyncio
import http.server
import ipaddress
import json
import os
import socketserver
import sys
import time
from urllib.parse import urlsplit

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from apex_core.brain.orchestrator import Orchestrator
from apex_core.benchmarks.stress_test_suite import ApexStressBenchmarkSuite

PORT = int(os.getenv("APEX_PORT", "8080"))
HOST = os.getenv("APEX_HOST", "127.0.0.1")
MAX_BODY_BYTES = 1024 * 1024
MAX_COMMAND_CHARS = 2000
UI_DIR = os.path.dirname(os.path.abspath(__file__))
orchestrator = Orchestrator()


def _is_loopback_address(value):
    """Return True only for literal loopback IP addresses."""
    try:
        return ipaddress.ip_address(value).is_loopback
    except (TypeError, ValueError):
        return False


class ApexHTTPHandler(http.server.SimpleHTTPRequestHandler):
    """HTTP handler restricted to local clients and same-origin browser calls."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=UI_DIR, **kwargs)

    def _local_request_allowed(self):
        client_ip = self.client_address[0] if self.client_address else ""
        if not _is_loopback_address(client_ip):
            self.send_error(403, "Local access only")
            return False
        origin = self.headers.get("Origin")
        if origin:
            parsed = urlsplit(origin)
            request_host = self.headers.get("Host", "")
            if parsed.scheme not in ("http", "https") or not parsed.netloc or parsed.netloc.lower() != request_host.lower():
                self.send_error(403, "Cross-origin request blocked")
                return False
        return True

    def _send_json(self, payload, status=200):
        body = json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)

    @staticmethod
    def _get_version_info():
        v_path = os.path.join(os.path.dirname(UI_DIR), "version.json")
        try:
            with open(v_path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            return data.get("current", {})
        except (OSError, ValueError, TypeError):
            return {"version": "1.0.0", "codename": "Kaumod", "build": "1000.261129.1513"}

    def do_OPTIONS(self):
        if not self._local_request_allowed():
            return
        # No permissive CORS policy: the UI is served from this same origin.
        self.send_response(204)
        self.send_header("Allow", "GET, POST, OPTIONS")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_POST(self):
        if not self._local_request_allowed():
            return
        if self.path.split("?", 1)[0] != "/api/command":
            self.send_error(404, "Not found")
            return
        if self.headers.get("Transfer-Encoding"):
            self.send_error(400, "Transfer-Encoding is not supported")
            return
        if self.headers.get_content_type() != "application/json":
            self.send_error(415, "Content-Type must be application/json")
            return
        raw_length = self.headers.get("Content-Length")
        try:
            length = int(raw_length) if raw_length is not None else -1
        except (TypeError, ValueError):
            length = -1
        if length < 0:
            self.send_error(411, "A valid Content-Length is required")
            return
        if length > MAX_BODY_BYTES:
            self.send_error(413, "Payload too large")
            return
        try:
            body = self.rfile.read(length)
            if len(body) != length:
                self.send_error(400, "Incomplete request body")
                return
            payload = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self.send_error(400, "Malformed JSON payload")
            return
        if not isinstance(payload, dict):
            self.send_error(400, "JSON body must be an object")
            return
        command = payload.get("command")
        if not isinstance(command, str) or not command.strip():
            self.send_error(400, "A non-empty command string is required")
            return
        if len(command) > MAX_COMMAND_CHARS:
            self.send_error(413, "Command exceeds the 2000 character limit")
            return

        loop = asyncio.new_event_loop()
        try:
            asyncio.set_event_loop(loop)
            result = loop.run_until_complete(orchestrator.process_command(command.strip()))
            self._send_json(result)
        except Exception:
            self.log_error("Command processing failed", exc_info=True)
            self._send_json({"error": "Command processing failed"}, status=500)
        finally:
            pending = asyncio.all_tasks(loop)
            for task in pending:
                task.cancel()
            if pending:
                try:
                    loop.run_until_complete(asyncio.wait_for(
                        asyncio.gather(*pending, return_exceptions=True), timeout=2.0
                    ))
                except (asyncio.TimeoutError, RuntimeError):
                    pass
            try:
                loop.run_until_complete(loop.shutdown_asyncgens())
            except (AttributeError, RuntimeError):
                pass
            asyncio.set_event_loop(None)
            loop.close()

    def do_GET(self):
        if not self._local_request_allowed():
            return
        route = self.path.split("?", 1)[0]
        if route == "/api/health":
            info = self._get_version_info()
            return self._send_json({
                "status": "HEALTHY",
                "service": "KAUMOD (" + str(info.get("codename", "Kaumod")) + ")",
                "version": info.get("version", "1.0.0"),
                "build": info.get("build", "unknown"),
            })
        if route == "/api/version":
            return self._send_json(self._get_version_info())
        if route == "/api/tools":
            from apex_core.tools import REGISTRY
            tools_data = REGISTRY.list_tools()
            return self._send_json({"total_tools": len(tools_data), "tools": tools_data})
        if route == "/api/status":
            from apex_core.tools import REGISTRY
            info = self._get_version_info()
            return self._send_json({
                "status": "OPERATIONAL",
                "tier": "Release 1.0 (" + str(info.get("codename", "Kaumod")) + ")",
                "version": info.get("version", "1.0.0"),
                "tools_registered": len(REGISTRY.list_tools()),
                "tool_names": list(REGISTRY.list_tools().keys()),
                "memory_documents": orchestrator.vector_memory.doc_count,
            })
        if route in ("/api/swarm/status", "/api/swarm/nodes", "/api/swarm"):
            from apex_core.tools import REGISTRY
            tool = REGISTRY.get("edge_swarm")
            result = tool.execute(action="cluster_status") if tool else {"status": "OFFLINE", "nodes": []}
            return self._send_json(result)
        if route == "/api/state":
            from apex_core.core.state import GLOBAL_STATE
            return self._send_json(GLOBAL_STATE.get_summary())
        if route == "/api/telemetry":
            history = orchestrator.telemetry_history
            return self._send_json({"history_count": len(history), "telemetry": list(history)[-50:]})
        if route == "/api/memory":
            vm = orchestrator.vector_memory
            ep = orchestrator.episodic_memory
            return self._send_json({
                "vector_documents": vm.doc_count,
                "avg_doc_len": round(vm.avg_doc_len, 2),
                "unique_terms": len(vm.term_doc_freq),
                "dialogue_turns": len(ep.history),
                "user_facts_count": len(ep.user_facts),
            })
        if route == "/api/heartbeat":
            from apex_core.tools import REGISTRY
            started = time.perf_counter()
            telemetry = REGISTRY.execute("system_telemetry")
            swarm = REGISTRY.execute("edge_swarm", action="cluster_status")
            return self._send_json({
                "status": "HEALTHY" if telemetry.get("success", False) else "DEGRADED",
                "timestamp": time.time(),
                "telemetry": telemetry,
                "edge_swarm": swarm,
                "active_tools_count": len(REGISTRY.list_tools()),
                "latency_ms": round((time.perf_counter() - started) * 1000.0, 3),
            })
        if route == "/api/benchmark":
            loop = asyncio.new_event_loop()
            try:
                report = loop.run_until_complete(ApexStressBenchmarkSuite().run_all())
                return self._send_json({
                    "composite_score": report.composite_apex_score,
                    "passed": str(report.passed_scenarios) + "/" + str(report.total_scenarios),
                    "avg_latency_ms": report.average_latency_ms,
                    "status": report.status,
                })
            except Exception:
                self.log_error("Benchmark execution failed", exc_info=True)
                return self._send_json({"error": "Benchmark execution failed"}, status=500)
            finally:
                asyncio.set_event_loop(None)
                loop.close()
        if route == "/api/audit":
            try:
                from apex_core.brain.prompt_templates import ProactiveAgent
                result = ProactiveAgent(orchestrator).run_autonomous_audit()
                return self._send_json(result)
            except Exception:
                self.log_error("Autonomous audit failed", exc_info=True)
                return self._send_json({"error": "Autonomous audit failed"}, status=500)
        if route in ("/", "/index.html"):
            self.path = "/index.html"
            return super().do_GET()

        # Resolve and jail static paths; commonpath avoids prefix-confusion bugs.
        requested = os.path.realpath(os.path.join(UI_DIR, route.lstrip("/")))
        try:
            if os.path.commonpath((os.path.realpath(UI_DIR), requested)) != os.path.realpath(UI_DIR):
                self.send_error(403, "Path traversal blocked")
                return
        except ValueError:
            self.send_error(403, "Path traversal blocked")
            return
        return super().do_GET()


class _ThreadingHTTPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def start_ui_server():
    if not _is_loopback_address(HOST):
        raise ValueError("APEX_HOST must be a loopback IP (127.0.0.1 or ::1). Remote exposure is disabled.")
    with _ThreadingHTTPServer((HOST, PORT), ApexHTTPHandler) as httpd:
        print("[KAUMOD UI] Local-only server at http://" + HOST + ":" + str(PORT))
        httpd.serve_forever()


if __name__ == "__main__":
    start_ui_server()
