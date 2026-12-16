import pytest


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption("--eval-report", help="Write replay metrics to this JSON file.")
