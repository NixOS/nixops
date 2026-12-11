from argparse import Namespace
from pathlib import Path
from unittest.mock import patch

from pytest import CaptureFixture, MonkeyPatch

from nixops.evaluation import NetworkEval
from nixops.script_defs import op_list_deployments
from nixops.statefile import StateFile


def test_list_uses_saved_deployment_details(
    tmp_path: Path, monkeypatch: MonkeyPatch, capsys: CaptureFixture[str]
) -> None:
    state_path = tmp_path / "state.nixops"
    monkeypatch.setenv("NIXOPS_STATE", str(state_path))
    (tmp_path / "nixops.nix").touch()
    state = StateFile(str(state_path), writable=True)
    try:
        first = state.create_deployment()
        first.name = "first"
        first.description = "First network"
        first._create_resource("machine1", "none")
        first._create_resource("machine2", "none")
        first._create_resource("key", "ssh-keypair")
        second = state.create_deployment()
        second.name = "second"
        second.description = "Second network"
    finally:
        state.close()

    network = NetworkEval(
        storage={"provider": "legacy", "configuration": {}},
        lock={"provider": "noop", "configuration": {}},
    )
    with patch("nixops.script_defs.eval_network", return_value=network), patch(
        "nixops.deployment.Deployment.eval",
        return_value={
            "network": {"description": "Current directory's network"},
            "machines": {},
            "resources": {},
        },
    ) as eval_deployment:
        op_list_deployments(Namespace(network_dir=str(tmp_path)))

    rows = [
        [field.strip() for field in line.split("|")[1:-1]]
        for line in capsys.readouterr().out.splitlines()
        if line.startswith("|")
    ]
    assert rows[1:] == [
        [first.uuid, "first", "First network", "2", "none"],
        [second.uuid, "second", "Second network", "0", ""],
    ]
    eval_deployment.assert_not_called()
