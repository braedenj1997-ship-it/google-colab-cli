# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import json

from typer.testing import CliRunner

from colab_cli.cli import app


runner = CliRunner()


def test_paper_trading_init_status_buy_sell(tmp_path):
    state_file = tmp_path / "paper-trading.json"

    result = runner.invoke(app, ["paper-trading", "--state", str(state_file), "init"])
    assert result.exit_code == 0
    assert "USD 1000.00" in result.output

    result = runner.invoke(
        app,
        ["paper-trading", "--state", str(state_file), "buy", "SXBT", "10", "0.55"],
    )
    assert result.exit_code == 0
    assert "Bought 10.000000" in result.output

    result = runner.invoke(app, ["paper-trading", "--state", str(state_file), "status"])
    assert result.exit_code == 0
    assert "Cash: USD 994.50" in result.output
    assert "SXBT" in result.output

    result = runner.invoke(
        app,
        ["paper-trading", "--state", str(state_file), "sell", "SXBT", "4", "0.60"],
    )
    assert result.exit_code == 0
    assert "Sold 4.000000" in result.output

    persisted = json.loads(state_file.read_text())
    assert persisted["cash"] == 997.50
    assert persisted["positions"]["SXBT"]["quantity"] == 6


def test_paper_trading_init_custom_balance(tmp_path):
    state_file = tmp_path / "paper-trading.json"
    result = runner.invoke(
        app,
        ["paper-trading", "--state", str(state_file), "init", "--balance", "250.25"],
    )
    assert result.exit_code == 0
    assert "USD 250.25" in result.output


def test_paper_trading_rejects_insufficient_cash(tmp_path):
    state_file = tmp_path / "paper-trading.json"
    runner.invoke(app, ["paper-trading", "--state", str(state_file), "init"])

    result = runner.invoke(
        app,
        ["paper-trading", "--state", str(state_file), "buy", "SXBT", "100", "0.75"],
    )
    assert result.exit_code == 1
    assert "Insufficient cash" in result.output


def test_paper_trading_rejects_insufficient_position(tmp_path):
    state_file = tmp_path / "paper-trading.json"
    runner.invoke(app, ["paper-trading", "--state", str(state_file), "init"])
    runner.invoke(
        app,
        ["paper-trading", "--state", str(state_file), "buy", "SXBT", "10", "0.50"],
    )

    result = runner.invoke(
        app,
        ["paper-trading", "--state", str(state_file), "sell", "SXBT", "11", "0.55"],
    )
    assert result.exit_code == 1
    assert "Insufficient position" in result.output


def test_paper_trading_recommendation(tmp_path):
    state_file = tmp_path / "paper-trading.json"
    runner.invoke(app, ["paper-trading", "--state", str(state_file), "init"])

    result = runner.invoke(
        app,
        [
            "paper-trading",
            "--state",
            str(state_file),
            "recommend",
            "SXBT",
            "--price",
            "0.40",
            "--target",
            "0.55",
        ],
    )
    assert result.exit_code == 0
    assert "BUY" in result.output
    assert "SXBT" in result.output


def test_paper_trading_never_uses_auth_or_network(tmp_path, mocker):
    network = mocker.patch("requests.get")
    auth = mocker.patch("colab_cli.auth.get_credentials")
    state_file = tmp_path / "paper-trading.json"

    runner.invoke(app, ["paper-trading", "--state", str(state_file), "init"])

    network.assert_not_called()
    auth.assert_not_called()


def test_paper_trading_help_lists_commands():
    result = runner.invoke(app, ["paper-trading", "--help"])
    assert result.exit_code == 0
    assert "init" in result.output
    assert "buy" in result.output
    assert "sell" in result.output
    assert "status" in result.output
    assert "recommend" in result.output
