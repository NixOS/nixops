from contextlib import nullcontext
from types import SimpleNamespace
from typing import Tuple
from unittest.mock import Mock, patch

import pytest

from nixops.args import parser
from nixops.script_defs import op_ssh_for_each


@pytest.mark.parametrize(
    "statuses, expected", [((7, 0), 7), ((7, 3), 7), ((0, 0), 0), ((), 0)]
)
def test_ssh_for_each_exit_status_across_deployments(
    statuses: Tuple[int, ...], expected: int
) -> None:
    deployments = []
    for status in statuses:
        ssh = Mock()
        ssh.run_command_get_status.return_value = status
        machine = SimpleNamespace(name="machine", ssh=ssh, ssh_user="root")
        deployments.append(
            SimpleNamespace(
                machines={"machine": machine}, active_machines={"machine": machine}
            )
        )
    state = Mock()
    state.get_all_deployments.return_value = deployments
    args = parser.parse_args(["ssh-for-each", "--all", "test-command"])

    with patch("nixops.script_defs.network_state", return_value=nullcontext(state)):
        with pytest.raises(SystemExit) as exc:
            op_ssh_for_each(args)

    assert exc.value.code == expected
