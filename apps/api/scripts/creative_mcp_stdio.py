"""Connect stdio MCP clients to the existing loopback creative MCP."""

from __future__ import annotations

import argparse
import http.client
import json
import os
import re
import shlex
import stat
import sys
from pathlib import Path

MAX_BYTES = 2 * 1024 * 1024

# Antigravity attaches only about 45 KB of tool schemas per server (compact JSON of name, description and
# inputSchema) and drops the largest tools beyond that, so each bot gets a fixed list under PROFILE_BYTES,
# measured after slim_schema(). No --profile keeps every tool, unchanged, for Claude Code and other clients.
PROFILE_BYTES = 40_000
_COMMON = {"list_personas", "list_form_works", "create_project", "create_unit", "get_context",
           "get_fact_template", "submit_facts", "get_review_tasks", "submit_review", "submit_warning_judgment",
           "save_publish_copy", "get_craft_skill", "import_material_folder", "generate_video_image",
           "get_package", "get_execution", "claim_execution", "start_execution", "materialize_inputs",
           "report_progress", "report_blocker", "submit_output", "reconcile_unknown"}
PROFILES = {
    # 沙克做视频：导演稿、素材、配音、小样和成片任务。
    "video": frozenset(_COMMON | {
        "get_video_brief", "save_director_draft", "get_video_decision", "get_shot_slots",
        "start_material_match", "get_material_match", "set_shot_materials", "submit_video_materials",
        "generate_shot_image", "set_shot_first_frame", "generate_video_voiceover",
        "list_ae_templates", "render_ae_template", "prepare_video_edit",
    }),
    # 沙克写长文、图卡、每日复盘，含平台生成阶段。
    "article": frozenset(_COMMON | {
        "get_article_brief", "save_article_draft", "get_article_decision", "prepare_daily_review", "propose_lesson",
        "get_stages", "start_run", "preview_stage", "run_stage", "get_stage_result", "get_stage_decision",
        "find_capabilities", "use_capability", "report_checkpoint", "mark_unknown", "request_human_review",
    }),
    # 小白：发布、账号指标、审阅和读取。
    "ops": frozenset({
        "list_publish_targets", "get_publish_package", "report_publish_draft", "report_publish_result",
        "report_publish_link",
        "list_accounts", "record_account_followers", "import_account_metrics", "list_published_works",
        "list_personas", "list_form_works", "get_context", "get_package", "get_execution",
        "get_stages", "get_stage_result", "get_stage_decision", "get_video_decision", "get_article_decision",
        "get_video_brief", "get_article_brief", "get_shot_slots", "get_material_match", "get_craft_skill",
        "get_review_tasks", "submit_review", "submit_warning_judgment",
        "list_promotion_subjects", "get_search_subject", "get_search_project", "get_search_review",
    }),
}
PROFILES["creator"] = PROFILES["video"]  # the name Antigravity was first configured with


def slim_schema(value):
    """Drop what the model does not need to call a tool; the platform still validates every argument.

    Removes generated property titles, the JavaScript safe-integer maximum and regex patterns, and turns
    optional `anyOf: [X, null]` with default null into plain X.
    """
    if isinstance(value, list):
        return [slim_schema(item) for item in value]
    if not isinstance(value, dict):
        return value
    out = {key: slim_schema(item) for key, item in value.items()
           if not (key in {"title", "pattern"} and isinstance(item, str)) and not (key == "maximum" and item == 9007199254740991)}
    options = out.get("anyOf")
    if (isinstance(options, list) and len(options) == 2 and {"type": "null"} in options
            and "default" in out and out["default"] is None):
        other = next(item for item in options if item != {"type": "null"})
        if isinstance(other, dict):
            out.pop("anyOf")
            out.pop("default")
            out = {**other, **out}
    return out


def profile_bytes(tools: list[dict]) -> int:
    return sum(len(json.dumps({"name": t.get("name"), "description": t.get("description"), "inputSchema": t.get("inputSchema")},
                              ensure_ascii=False, separators=(",", ":")).encode()) for t in tools)


def refuse_call(message: dict, allowed: frozenset | None) -> dict | None:
    """The bridge's own error for a tools/call outside the profile; None means forward it."""
    if allowed is None or message.get("method") != "tools/call":
        return None
    params = message.get("params")
    name = params.get("name") if isinstance(params, dict) else None
    if name in allowed:
        return None
    return {"jsonrpc": "2.0", "id": message.get("id"),
            "error": {"code": -32602, "message": "creative_mcp_tool_not_in_profile", "data": {"tool": name}}}


def filter_tools(message: dict, result: dict, allowed: frozenset | None) -> dict:
    if allowed is None or message.get("method") != "tools/list" or not isinstance(result.get("result"), dict):
        return result
    tools = result["result"].get("tools")
    if isinstance(tools, list):
        result["result"]["tools"] = [{**t, "inputSchema": slim_schema(t.get("inputSchema"))}
                                     for t in tools if isinstance(t, dict) and t.get("name") in allowed]
    return result


def load_token(path: Path) -> str:
    info = path.stat()
    if info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) & 0o077:
        raise ValueError("private_runtime_required")
    for line in path.read_text().splitlines():
        fields = shlex.split(line, comments=True)
        if fields and fields[0] == "export":
            fields = fields[1:]
        if len(fields) == 1 and fields[0].startswith("AICS_CREATIVE_MCP_TOKEN="):
            token = fields[0].split("=", 1)[1]
            if re.fullmatch(r"[A-Za-z0-9._~+/-]{32,512}", token):
                return token
    raise ValueError("creative_mcp_token_unavailable")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime-env", required=True, type=Path)
    parser.add_argument("--profile", choices=sorted(PROFILES), help="only expose this bot's tools")
    args = parser.parse_args()
    allowed = PROFILES.get(args.profile)
    try:
        token = load_token(args.runtime_env)
    except (OSError, ValueError):
        print("Creative MCP requires the existing private runtime configuration.", file=sys.stderr)
        raise SystemExit(1) from None
    while raw := sys.stdin.buffer.readline(MAX_BYTES + 1):
        message = None
        connection = None
        try:
            if len(raw) > MAX_BYTES:
                raise ValueError("request_too_large")
            message = json.loads(raw)
            if not isinstance(message, dict):
                raise TypeError("request_invalid")
            if (refusal := refuse_call(message, allowed)) is not None:
                if "id" in message:
                    print(json.dumps(refusal, ensure_ascii=False), flush=True)
                continue
            # A fixed destination keeps the credential confined to its existing service.
            connection = http.client.HTTPConnection("127.0.0.1", 8000, timeout=330)
            connection.request("POST", "/api/v1/creative-mcp", body=raw, headers={
                "Authorization": f"Bearer {token}", "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream", "MCP-Protocol-Version": "2025-11-25",
            })
            response = connection.getresponse()
            body = response.read(MAX_BYTES + 1)
            if len(body) > MAX_BYTES:
                raise ValueError("response_too_large")
            if body and "id" in message:  # never answer a notification
                result = json.loads(body)
                if not isinstance(result, dict):
                    raise ValueError("response_invalid")
                result = filter_tools(message, result, allowed)
                print(json.dumps(result, ensure_ascii=False), flush=True)
        except (OSError, TypeError, ValueError, http.client.HTTPException):
            if not isinstance(message, dict) or "id" in message:
                print(json.dumps({"jsonrpc": "2.0", "id": message.get("id") if isinstance(message, dict) else None,
                    "error": {"code": -32000, "message": "creative_mcp_transport_unavailable",
                              "data": {"read_execution_before_retry": True}}}), flush=True)
        finally:
            if connection is not None:
                connection.close()
        if len(raw) > MAX_BYTES:
            break


if __name__ == "__main__":
    main()
