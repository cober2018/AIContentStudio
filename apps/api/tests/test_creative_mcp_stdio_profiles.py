import importlib.util
from pathlib import Path

import pytest

from app.services import creative_mcp

_spec = importlib.util.spec_from_file_location(
    "creative_mcp_stdio", Path(__file__).resolve().parents[1] / "scripts" / "creative_mcp_stdio.py")
bridge = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bridge)

ALL_TOOLS = {tool["name"] for tool in creative_mcp.tools_list()["tools"]}


@pytest.mark.parametrize("profile", sorted(bridge.PROFILES))
def test_profile_fits_client_limit_and_names_real_tools(profile):
    names = bridge.PROFILES[profile]
    assert len(names) <= 55
    assert names <= ALL_TOOLS, sorted(names - ALL_TOOLS)


def _listed(profile):
    message = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
    return bridge.filter_tools(message, {"jsonrpc": "2.0", "id": 1, "result": creative_mcp.tools_list()},
                               bridge.PROFILES[profile])["result"]["tools"]


@pytest.mark.parametrize("profile", sorted(bridge.PROFILES))
def test_listed_schemas_fit_the_client_byte_budget(profile):
    # Antigravity drops the largest tools past about 45 KB; a new or longer tool must fail here first.
    assert bridge.profile_bytes(_listed(profile)) <= bridge.PROFILE_BYTES


def test_video_profile_has_the_whole_video_chain():
    required = {"create_project", "create_unit", "get_video_brief", "import_material_folder", "save_director_draft",
                "set_shot_materials", "submit_video_materials", "generate_video_voiceover", "prepare_video_edit",
                "save_publish_copy", "get_video_decision", "submit_facts", "submit_review", "get_fact_template",
                "start_material_match", "get_material_match", "generate_shot_image", "set_shot_first_frame",
                "render_ae_template", "claim_execution", "start_execution", "materialize_inputs", "submit_output",
                "reconcile_unknown", "get_craft_skill"}
    assert required <= bridge.PROFILES["video"]
    assert {"get_article_brief", "save_article_draft", "get_article_decision"} <= bridge.PROFILES["article"]


def test_slimming_keeps_what_a_call_needs():
    full = {t["name"]: t["inputSchema"] for t in creative_mcp.tools_list()["tools"]}
    for tool in _listed("video"):
        schema = full[tool["name"]]
        assert tool["inputSchema"].get("required") == schema.get("required")
        assert set(tool["inputSchema"].get("properties", {})) == set(schema.get("properties", {}))


def test_creator_leaves_out_publish_promotion_and_account_tools():
    creator = bridge.PROFILES["creator"] | bridge.PROFILES["article"]
    left_out = {"list_publish_targets", "get_publish_package", "report_publish_draft", "report_publish_result",
                "report_publish_link", "record_account_followers", "import_account_metrics", "list_accounts",
                "list_promotion_subjects", "save_promotion_subject_draft", "get_search_subject",
                "save_question_library", "open_search_projects", "get_search_project", "adopt_search_draft",
                "get_search_version_template", "save_search_version", "submit_search_batch", "get_search_review"}
    assert not creator & left_out


def test_tools_list_is_filtered_to_the_profile():
    message = {"jsonrpc": "2.0", "id": 3, "method": "tools/list"}
    result = {"jsonrpc": "2.0", "id": 3, "result": creative_mcp.tools_list()}
    filtered = bridge.filter_tools(message, result, bridge.PROFILES["ops"])
    assert {t["name"] for t in filtered["result"]["tools"]} == bridge.PROFILES["ops"]
    unfiltered = {"jsonrpc": "2.0", "id": 3, "result": creative_mcp.tools_list()}
    assert len(bridge.filter_tools(message, unfiltered, None)["result"]["tools"]) == len(ALL_TOOLS)


def test_call_outside_profile_is_refused_in_the_bridge():
    allowed = bridge.PROFILES["creator"]
    call = {"jsonrpc": "2.0", "id": 9, "method": "tools/call", "params": {"name": "report_publish_result", "arguments": {}}}
    refusal = bridge.refuse_call(call, allowed)
    assert refusal["id"] == 9 and refusal["error"]["message"] == "creative_mcp_tool_not_in_profile"
    assert bridge.refuse_call({**call, "params": {"name": "save_director_draft"}}, allowed) is None
    assert bridge.refuse_call(call, None) is None
    assert bridge.refuse_call({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}, allowed) is None
