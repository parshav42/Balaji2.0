from dataclasses import replace

import pytest

from balaji import config, hardware
from balaji.context_budget import prepare_context
from balaji.inference_types import ContextOverflow, InstalledModel, InsufficientResources, ResidentModel
from balaji.model_registry import catalog
from balaji.resource_manager import available_budget, plan_generation, profile_for


def message(role, content, **extra):
    return {"role": role, "content": content, **extra}


@pytest.mark.parametrize(("gib", "profile"), [(4, "4 GB"), (8, "8 GB"), (16, "16 GB"),
                                              (32, "32 GB"), (64, "64 GB+")])
def test_performance_profiles(gib, profile):
    assert profile_for(gib * hardware.GIB).name == profile


def test_swap_does_not_make_model_fit(monkeypatch):
    monkeypatch.setattr(config, "CONTEXT_LENGTH", 2048)
    spec = catalog().models[0]
    model = InstalledModel(spec.name, spec.download_bytes, spec.manifest_sha256)
    report = hardware.Resources(4 * hardware.GIB, 300 * hardware.MIB, 0, 64 * hardware.GIB, 5)
    assert available_budget(report, profile_for(report.total_ram)) == 0
    with pytest.raises(InsufficientResources, match="OS reserve"):
        plan_generation(model, [], report, [message("user", "Hi")], [], [])


def test_context_shrinks_to_fit_and_retention_is_bounded(monkeypatch):
    monkeypatch.setattr(config, "CONTEXT_LENGTH", 8192)
    monkeypatch.setattr(config, "KEEP_ALIVE", "99m")
    spec = catalog().models[0]
    model = InstalledModel(spec.name, spec.download_bytes, spec.manifest_sha256)
    report = hardware.Resources(4 * hardware.GIB, 1300 * hardware.MIB, 0, 0, 5)
    plan = plan_generation(model, [], report, [message("user", "Hi")], [], [])
    assert plan.context_length < 2048
    assert plan.keep_alive == "0s"


def test_shared_resident_model_credit_is_conservative(monkeypatch):
    monkeypatch.setattr(config, "CONTEXT_LENGTH", 1024)
    spec = catalog().models[0]
    model = InstalledModel(spec.name, spec.download_bytes, spec.manifest_sha256)
    resident = ResidentModel(model.name, model.digest, model.size, 0, 1024)
    report = hardware.Resources(4 * hardware.GIB, 1050 * hardware.MIB, 0, 0, 5)
    plan = plan_generation(model, [resident], report, [message("user", "Hi")], [], [])
    assert plan.context_length == 1024
    assert plan.keep_alive is None
    with pytest.raises(InsufficientResources):
        plan_generation(model, [replace(resident, context_length=4096)], report, [message("user", "Hi")], [], [])


def test_context_preserves_required_instruction_current_call_and_result():
    system = message("system", "Always use the approved tool boundary.")
    current = message("user", "What did the tool return?")
    call = message("assistant", "", tool_calls=[{"function": {"name": "list_tasks", "arguments": {}}}])
    result = message("tool", "Task 7 completed", tool_name="list_tasks")
    messages = [system, message("user", "old " * 500), message("assistant", "old reply"),
                current, call, result]
    prepared = prepare_context(messages, [], [{"citation": "report.txt chunk 1", "content": "Evidence " * 80}], 512, 128)
    assert prepared.messages[0]["content"].startswith(system["content"])
    assert prepared.messages[-3:] == [current, call, result]
    assert prepared.omitted_history_messages == 2
    assert prepared.estimated_input_tokens + 128 <= 512
    assert "report.txt chunk 1" in prepared.messages[0]["content"]
    assert prepared.included_passages == 1


def test_context_refuses_required_overflow_and_counts_schemas():
    messages = [message("system", "Important"), message("user", "request")]
    with pytest.raises(ContextOverflow):
        prepare_context(messages, [{"description": "tool " * 500}], [], 512, 128)
    with pytest.raises(ContextOverflow):
        prepare_context([message("user", "long " * 500)], [], [], 512, 128)
    with pytest.raises(ContextOverflow, match="incomplete"):
        prepare_context([message("user", "Hi"), message("assistant", "", tool_calls=[{}])], [], [], 512, 128)
