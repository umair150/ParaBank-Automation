"""Lets a product's conftest.py register its own per-module run order,
Feature name/description metadata, and report title, so
framework/reporting/html_report.py can build its dashboard without
hardcoding any product's file names or branding.
"""

_run_order: list = []
_feature_info: dict = {}
_report_title = "Automation — Test Dashboard"


def register_run_order(names) -> None:
    _run_order.extend(names)


def register_feature_info(mapping: dict) -> None:
    _feature_info.update(mapping)


def register_report_title(title: str) -> None:
    global _report_title
    _report_title = title


def get_run_order() -> list:
    return _run_order


def get_feature_info() -> dict:
    return _feature_info


def get_report_title() -> str:
    return _report_title
