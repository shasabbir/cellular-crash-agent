"""Bounded schema-constrained local LLM request, with an explicit orchestration graph."""

import json
import math
import subprocess
import time
from typing import TypedDict
from urllib.parse import urlparse
from urllib.request import Request, urlopen


STRATEGIES = ("relieve_congestion", "restore_coverage", "protect_energy", "prioritize_critical", "observe")
REPLAN = ("verification_failure", "risk_change", "none")
PROMPT = (
    "You plan critical-service recovery for a damaged 5G network. Choose up to three ranked IDs "
    "from the supplied menu; noop is permitted. Use supplied evidence, critical-service attainment, "
    "protected ordinary-service loss, energy and recent failures. Prefer a feasible useful action, "
    "avoid repeating failed decisions and abstain if evidence is inadequate. The executor independently "
    "rechecks feasibility and verification. Return only the requested JSON object."
)


def action_id(action):
    return "noop" if action.kind == "noop" else f"{action.kind}:{action.target}:{action.subject}:{action.value:g}"


def schema(ids):
    return {
        "type": "object", "additionalProperties": False,
        "properties": {
            "ranked_action_ids": {"type": "array", "minItems": 1, "maxItems": 3,
                                  "items": {"type": "string", "enum": list(ids)}},
            "strategy": {"type": "string", "enum": list(STRATEGIES)},
            "replan_on": {"type": "string", "enum": list(REPLAN)},
            "reason": {"type": "string", "maxLength": 240},
        }, "required": ["ranked_action_ids", "strategy", "replan_on", "reason"],
    }


def validate_plan(data, ids):
    if not isinstance(data, dict) or set(data) != set(schema(ids)["required"]):
        raise ValueError("Unexpected planner fields")
    ranks = data["ranked_action_ids"]
    if (not isinstance(ranks, list) or not 1 <= len(ranks) <= 3
            or any(not isinstance(item, str) or item not in ids for item in ranks)
            or len(set(ranks)) != len(ranks) or data["strategy"] not in STRATEGIES
            or data["replan_on"] not in REPLAN or not isinstance(data["reason"], str)
            or len(data["reason"]) > 240):
        raise ValueError("Planner response does not conform to the current candidate menu")
    return data


def bounded_context(frame, forecast, entries, recent, remaining):
    # Aggregate UE evidence, with bounded candidate records and no future scenario inputs.
    return {
        "measurement_epoch": frame["epoch"], "critical_attainment": frame["critical"],
        "protected_attainment": frame["unaffected"], "forecast": forecast,
        "cells": [{k: s[k] for k in ("id", "online", "backhaul", "battery_j", "power_dbm", "users", "offered")}
                  for s in frame["cells"]],
        "candidates": entries, "recent_outcomes": recent[-4:], "remaining_forward_actions": remaining,
    }


class LocalLLM:
    """The endpoint is local and never has access to a simulator or shell tool."""

    def __init__(self, c):
        self.c = c
        self.endpoint = c["llm_endpoint"].rstrip("/")
        parsed = urlparse(self.endpoint)
        if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
            raise ValueError("Use a loopback llama.cpp endpoint")

    def request(self, context):
        start = time.monotonic()
        c = self.c
        ids = [candidate["id"] for candidate in context["candidates"]]
        body = {
            "model": c["llm_model"], "messages": [{"role": "system", "content": PROMPT},
                {"role": "user", "content": json.dumps(context, separators=(",", ":"), allow_nan=False)}],
            "temperature": 0, "seed": c["llm_seed"], "max_tokens": c["llm_max_tokens"],
            "response_format": {"type": "json_schema", "schema": schema(ids)},
            "chat_template_kwargs": {"enable_thinking": False}, "stream": False,
        }
        payload = json.dumps(body).encode()
        record = {"request": body, "status": "invalid"}
        try:
            if c.get("llm_windows_bridge", False):
                completed = subprocess.run(["/mnt/c/Windows/System32/curl.exe", "-sS", "--fail",
                    "--max-time", str(c["llm_timeout_seconds"]), "-H", "Content-Type: application/json",
                    "--data-binary", "@-", self.endpoint + "/v1/chat/completions"], input=payload,
                    capture_output=True, check=True, timeout=c["llm_timeout_seconds"] + 1)
                response = json.loads(completed.stdout)
            else:
                req = Request(self.endpoint + "/v1/chat/completions", data=payload,
                              headers={"Content-Type": "application/json"})
                with urlopen(req, timeout=c["llm_timeout_seconds"]) as reply:
                    response = json.load(reply)
            record["response"] = response
            if response.get("model") != c["llm_model"]:
                raise ValueError("Inference server reported a different model alias")
            choice = response["choices"][0]
            if choice.get("finish_reason") == "length":
                raise ValueError("Response truncated by generation budget")
            record["plan"] = validate_plan(json.loads(choice["message"]["content"]), ids)
            record["status"] = "valid"
            record["usage"] = response.get("usage")
            record["timings"] = response.get("timings")
        except (TimeoutError, subprocess.TimeoutExpired) as error:
            record.update(status="timeout", error=str(error))
        except subprocess.CalledProcessError as error:
            record.update(status="timeout" if error.returncode == 28 else "invalid", error=str(error))
        except (OSError, ValueError, KeyError, IndexError, TypeError) as error:
            record["error"] = str(error)
        record["elapsed_seconds"] = time.monotonic() - start
        if record["elapsed_seconds"] > c["llm_timeout_seconds"]:
            record["status"] = "timeout"
            record.pop("plan", None)
        return record


class PlannerState(TypedDict, total=False):
    context: dict
    result: dict


class Planner:
    def __init__(self, c, client=None):
        from langgraph.graph import END, START, StateGraph

        self.client = client or LocalLLM(c)
        self.timeout = c["llm_timeout_seconds"]
        builder = StateGraph(PlannerState)
        builder.add_node("request_ranked_plan", self._request)
        builder.add_node("validate_ranked_plan", self._validate)
        builder.add_edge(START, "request_ranked_plan")
        builder.add_edge("request_ranked_plan", "validate_ranked_plan")
        builder.add_edge("validate_ranked_plan", END)
        self.graph = builder.compile()

    def _request(self, state):
        return {"result": self.client.request(state["context"])}

    def _validate(self, state):
        result = dict(state["result"])
        if result["status"] == "valid":
            try:
                validate_plan(result["plan"], [item["id"] for item in state["context"]["candidates"]])
            except ValueError as error:
                result.update(status="invalid", error=str(error))
        return {"result": result}

    def plan(self, context):
        start = time.monotonic()
        result = self.graph.invoke({"context": context})["result"]
        result["request_seconds"] = result["elapsed_seconds"]
        # Mock clients report virtual request duration for synthetic tests.
        result["elapsed_seconds"] = max(result["request_seconds"], time.monotonic() - start)
        if result["elapsed_seconds"] > self.timeout:
            result["status"] = "timeout"
            result.pop("plan", None)
        return result


def delay_epochs(result, c, zero_delay=False):
    if zero_delay:
        return 0
    duration = min(c["llm_timeout_seconds"], result["elapsed_seconds"] * c["llm_delay_multiplier"])
    return math.ceil(duration * 1000 / c["epoch_ms"])


def gpu_sample(stop, samples):
    """Sample total GPU use, including the resident model, at half-second intervals."""
    while not stop.is_set():
        try:
            proc = subprocess.run(["nvidia-smi", "--query-gpu=memory.used,utilization.gpu,power.draw",
                                   "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=3, check=True)
            row = proc.stdout.splitlines()[0].split(",")
            memory, utilization, watts = [float(x.strip()) for x in row]
            samples.append({"time": time.time(), "vram_mib": memory, "utilization_pct": utilization, "power_w": watts})
        except (OSError, ValueError, IndexError, subprocess.SubprocessError):
            pass
        stop.wait(.5)
