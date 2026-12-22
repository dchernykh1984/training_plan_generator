"""Behavioural tests for GUI widgets using pytest-qt."""

from __future__ import annotations

import datetime
import json
from collections.abc import Iterator
from pathlib import Path
from typing import override
from unittest.mock import MagicMock, patch

import pytest
from PySide6.QtWidgets import QDialog, QLabel, QLineEdit, QTabWidget

from app.gui.app import (
    APP_DESKTOP_NAME,
    APP_DISPLAY_NAME,
    CredentialDialog,
    CredentialsTab,
    MainWindow,
    ResolvedTarget,
    TargetDialog,
    UploadTab,
    UploadWorker,
    _find_credential,
    _keepass_paths,
    _keepass_provider,
    _target_label,
    check_credential,
    configure_app_identity,
    make_app_icon,
)
from app.gui.config_store import ConfigStore, CredentialEntry, UploadTarget


@pytest.fixture()
def store(tmp_path: Path) -> ConfigStore:
    return ConfigStore(config_dir=tmp_path / "cfg")


@pytest.fixture()
def stay_at_size_hint_style(qapp) -> Iterator[None]:
    """Force the field growth policy the macOS style reports.

    macOS answers SH_FormLayoutFieldGrowthPolicy with FieldsStayAtSizeHint,
    pinning form fields to their size hint. The offscreen platform used in CI
    defaults to a style that grows fields, so layout regressions caused by that
    policy stay invisible unless it is forced here.
    """
    from PySide6.QtWidgets import QFormLayout, QProxyStyle, QStyle, QStyleFactory

    class _StayAtSizeHintStyle(QProxyStyle):
        @override
        def styleHint(self, hint, option=None, widget=None, return_data=None):
            if hint == QStyle.StyleHint.SH_FormLayoutFieldGrowthPolicy:
                return QFormLayout.FieldGrowthPolicy.FieldsStayAtSizeHint.value
            return super().styleHint(hint, option, widget, return_data)

    original_name = qapp.style().objectName()
    qapp.setStyle(_StayAtSizeHintStyle())
    try:
        yield
    finally:
        restored = QStyleFactory.create(original_name)
        # Leaving the proxy style installed would silently change the layout of
        # every later test in this worker.
        assert restored is not None, f"cannot restore style {original_name!r}"
        qapp.setStyle(restored)


_VALID_PLAN = {
    "name": "Morning Ride",
    "sport": "cycling",
    "steps": [{"type": "warmup", "duration_seconds": 300}],
}

_MULTI_PLAN = [
    {
        "name": "Morning Ride",
        "sport": "cycling",
        "steps": [{"type": "warmup", "duration_seconds": 300}],
    },
    {
        "name": "Evening Run",
        "sport": "running",
        "steps": [{"type": "cooldown", "duration_seconds": 600}],
    },
]

_GARMIN_CRED = CredentialEntry(
    service="garmin",
    url="https://connect.garmin.com",
    login="me@x",
    password="pw",
)

_GARMIN_TARGET = UploadTarget(
    connector="garmin",
    credential_service="garmin",
    credential_login="me@x",
)


def _plan_file(tmp_path: Path, data: object, name: str = "plan.json") -> Path:
    path = tmp_path / name
    path.write_text(json.dumps(data))
    return path


# ---------------------------------------------------------------------------
# _find_credential
# ---------------------------------------------------------------------------


def test_find_credential_matches_service_and_login() -> None:
    assert _find_credential([_GARMIN_CRED], "garmin", "me@x") is _GARMIN_CRED


def test_find_credential_returns_none_when_absent() -> None:
    assert _find_credential([_GARMIN_CRED], "strava", "me@x") is None


def test_find_credential_distinguishes_logins() -> None:
    other = CredentialEntry(service="garmin", url="", login="other@x", password="pw2")
    assert _find_credential([_GARMIN_CRED, other], "garmin", "other@x") is other


def test_two_accounts_alike_resolve_to_none_and_say_so(
    qtbot, store: ConfigStore
) -> None:
    # A file loaded with two alike: the first could be another site's, its token
    # would go there.
    prod = CredentialEntry("cycling-site", "https://universalbicycle.team", "me@x")
    dev = CredentialEntry("cycling-site", "http://localhost:8000", "me@x")
    assert _find_credential([prod, dev], "cycling-site", "me@x") is None
    target = UploadTarget("cycling-site", "cycling-site", "me@x")
    assert _target_label(target, [prod, dev]).endswith("[two alike: rename one]")
    # a KeePass entry is found by its Title: its login is what can differ
    kept = CredentialEntry(
        "cycling-site", "", "me@x", source="keepass", keepass_path="/db.kdbx"
    )
    assert _target_label(target, [prod, kept]).endswith(
        "[two alike: give one another login]"
    )
    store.save_credentials([prod, dev])
    store.save_targets([target])
    tab = _upload_tab(qtbot, store)
    assert tab._resolve_targets() == (
        [],
        ["cycling-site / cycling-site (two accounts alike: rename one)"],
    )


def test_find_credential_does_not_fall_back_on_login_mismatch() -> None:
    """A blank-login target must not silently match a different account."""
    assert _find_credential([_GARMIN_CRED], "garmin", "") is None


# ---------------------------------------------------------------------------
# _keepass_paths
# ---------------------------------------------------------------------------


def test_keepass_paths_deduplicates_same_database() -> None:
    a = CredentialEntry("garmin", "", "a@x", source="keepass", keepass_path="/db.kdbx")
    b = CredentialEntry("garmin", "", "b@x", source="keepass", keepass_path="/db.kdbx")
    assert _keepass_paths([a, b]) == ["/db.kdbx"]


def test_keepass_paths_keeps_distinct_databases_in_order() -> None:
    a = CredentialEntry("garmin", "", "a@x", source="keepass", keepass_path="/one.kdbx")
    b = CredentialEntry("garmin", "", "b@x", source="keepass", keepass_path="/two.kdbx")
    assert _keepass_paths([a, b]) == ["/one.kdbx", "/two.kdbx"]


def test_keepass_paths_ignores_manual_credentials() -> None:
    assert _keepass_paths([_GARMIN_CRED]) == []


# ---------------------------------------------------------------------------
# _keepass_provider
# ---------------------------------------------------------------------------


def test_keepass_provider_reused_within_one_cache() -> None:
    cache: dict = {}
    first = _keepass_provider("/db.kdbx", {"/db.kdbx": "master"}, cache)
    second = _keepass_provider("/db.kdbx", {"/db.kdbx": "master"}, cache)
    assert first is second


def test_keepass_provider_not_shared_between_caches() -> None:
    """A new upload must not reuse a provider built with an earlier password."""
    from app.credentials.keepass import KeePassProvider

    first = _keepass_provider("/db.kdbx", {"/db.kdbx": "wrong"}, {})
    second = _keepass_provider("/db.kdbx", {"/db.kdbx": "correct"}, {})
    assert first is not second
    assert isinstance(second, KeePassProvider)
    assert second._password == "correct"


# ---------------------------------------------------------------------------
# check_credential
# ---------------------------------------------------------------------------


def test_check_credential_manual_ok() -> None:
    ok, message = check_credential(_GARMIN_CRED)
    assert ok
    assert "me@x" in message


def test_check_credential_manual_without_login_fails() -> None:
    ok, message = check_credential(CredentialEntry("garmin", "", "", password="pw"))
    assert not ok
    assert "login" in message.lower()


def test_check_credential_manual_without_password_fails() -> None:
    ok, message = check_credential(CredentialEntry("garmin", "", "me@x"))
    assert not ok
    assert "password" in message.lower()


def test_check_credential_keepass_without_path_fails() -> None:
    entry = CredentialEntry("garmin", "", "me@x", source="keepass")
    ok, message = check_credential(entry)
    assert not ok
    assert "KeePass file" in message


def test_check_credential_keepass_searches_by_title_only(monkeypatch) -> None:
    """The check must not filter on URL, so it reports purely on Title/login."""
    seen = []

    class _Provider:
        def get(self, request):
            seen.append(request)
            from app.credentials.base import Credentials

            return Credentials(login="kp@x", password="s")

    monkeypatch.setattr("app.gui.app._keepass_provider", lambda *a: _Provider())
    entry = CredentialEntry(
        "garmin",
        "https://connect.garmin.com",
        "kp@x",
        source="keepass",
        keepass_path="/db.kdbx",
    )
    ok, message = check_credential(entry, "master")
    assert ok
    assert "kp@x" in message
    assert seen[0].url == ""
    assert seen[0].service == "garmin"


def test_check_credential_keepass_reports_lookup_failure(monkeypatch) -> None:
    class _Provider:
        def get(self, request):
            raise RuntimeError("No KeePass entry found for service='wrong-title'")

    monkeypatch.setattr("app.gui.app._keepass_provider", lambda *a: _Provider())
    entry = CredentialEntry(
        "wrong-title", "", "kp@x", source="keepass", keepass_path="/db.kdbx"
    )
    ok, message = check_credential(entry, "master")
    assert not ok
    assert "No KeePass entry found" in message


# ---------------------------------------------------------------------------
# CredentialsTab - Test button
# ---------------------------------------------------------------------------


def test_credentials_tab_test_button_reports_success(
    qtbot, store: ConfigStore, monkeypatch
) -> None:
    store.save_credentials([_GARMIN_CRED])
    tab = CredentialsTab(store)
    qtbot.addWidget(tab)
    tab._table.selectRow(0)

    shown: list[str] = []
    monkeypatch.setattr(
        "app.gui.app.QMessageBox.information", lambda *a, **k: shown.append(a[2])
    )
    tab._test()
    assert shown and "me@x" in shown[0]


def test_credentials_tab_test_button_reports_failure(
    qtbot, store: ConfigStore, monkeypatch
) -> None:
    store.save_credentials([CredentialEntry("garmin", "", "me@x")])  # no password
    tab = CredentialsTab(store)
    qtbot.addWidget(tab)
    tab._table.selectRow(0)

    warned: list[str] = []
    monkeypatch.setattr(
        "app.gui.app.QMessageBox.warning", lambda *a, **k: warned.append(a[2])
    )
    tab._test()
    assert warned and "password" in warned[0].lower()


def test_credentials_tab_test_prompts_for_keepass_password(
    qtbot, store: ConfigStore, monkeypatch
) -> None:
    kp = CredentialEntry(
        "garmin", "", "kp@x", source="keepass", keepass_path="/db.kdbx"
    )
    store.save_credentials([kp])
    tab = CredentialsTab(store)
    qtbot.addWidget(tab)
    tab._table.selectRow(0)

    passwords: list[str] = []

    class _Provider:
        def get(self, request):
            from app.credentials.base import Credentials

            return Credentials(login="kp@x", password="s")

    def _capture(path, pw_map, cache):
        passwords.append(pw_map[path])
        return _Provider()

    monkeypatch.setattr("app.gui.app._keepass_provider", _capture)
    monkeypatch.setattr(
        "app.gui.app.QInputDialog.getText", lambda *a, **k: ("master", True)
    )
    monkeypatch.setattr("app.gui.app.QMessageBox.information", lambda *a, **k: None)
    tab._test()
    assert passwords == ["master"]


def test_credentials_tab_test_aborts_when_keepass_prompt_cancelled(
    qtbot, store: ConfigStore, monkeypatch
) -> None:
    kp = CredentialEntry(
        "garmin", "", "kp@x", source="keepass", keepass_path="/db.kdbx"
    )
    store.save_credentials([kp])
    tab = CredentialsTab(store)
    qtbot.addWidget(tab)
    tab._table.selectRow(0)

    called: list[str] = []
    monkeypatch.setattr(
        "app.gui.app._keepass_provider",
        lambda *a: called.append("built"),
    )
    monkeypatch.setattr("app.gui.app.QInputDialog.getText", lambda *a, **k: ("", False))
    tab._test()
    assert called == []


def test_credentials_tab_test_does_not_prompt_when_keepass_path_missing(
    qtbot, store: ConfigStore, monkeypatch
) -> None:
    """A keepass entry with no .kdbx path must fail before asking for a password."""
    store.save_credentials(
        [CredentialEntry("garmin", "", "kp@x", source="keepass", keepass_path="")]
    )
    tab = CredentialsTab(store)
    qtbot.addWidget(tab)
    tab._table.selectRow(0)

    prompted: list[str] = []
    warned: list[str] = []

    def _fake_get_text(*args, **kwargs) -> tuple[str, bool]:
        prompted.append(args[2])
        return "", True

    monkeypatch.setattr("app.gui.app.QInputDialog.getText", _fake_get_text)
    monkeypatch.setattr(
        "app.gui.app.QMessageBox.warning", lambda *a, **k: warned.append(a[2])
    )
    tab._test()
    assert prompted == []
    assert warned == ["No KeePass file set."]


def test_check_credential_manual_message_says_it_is_unverified() -> None:
    """'Test' must not imply the password was checked against the service."""
    ok, message = check_credential(_GARMIN_CRED)
    assert ok
    assert "not verified" in message.lower()


def test_credentials_tab_test_noop_without_selection(
    qtbot, store: ConfigStore, monkeypatch
) -> None:
    store.save_credentials([_GARMIN_CRED])
    tab = CredentialsTab(store)
    qtbot.addWidget(tab)
    tab._table.setCurrentCell(-1, -1)

    shown: list[str] = []
    monkeypatch.setattr(
        "app.gui.app.QMessageBox.information", lambda *a, **k: shown.append(a[2])
    )
    tab._test()
    assert shown == []


# ---------------------------------------------------------------------------
# make_app_icon
# ---------------------------------------------------------------------------


def test_make_app_icon_returns_icon(qtbot) -> None:
    assert not make_app_icon().isNull()


# ---------------------------------------------------------------------------
# CredentialDialog
# ---------------------------------------------------------------------------


def test_credential_dialog_empty(qtbot) -> None:
    dlg = CredentialDialog()
    qtbot.addWidget(dlg)
    entry = dlg.result_entry()
    assert entry.service == ""
    assert entry.login == ""


def test_credential_dialog_prefilled(qtbot) -> None:
    existing = CredentialEntry(
        "Garmin Connect", "https://connect.garmin.com", "user", "pass"
    )
    dlg = CredentialDialog(entry=existing)
    qtbot.addWidget(dlg)
    entry = dlg.result_entry()
    assert entry.service == "Garmin Connect"
    assert entry.login == "user"
    assert entry.password == "pass"


def test_credential_dialog_password_echo_hidden(qtbot) -> None:
    dlg = CredentialDialog()
    qtbot.addWidget(dlg)
    assert dlg._password.echoMode() == QLineEdit.EchoMode.Password


def test_credential_dialog_ok_disabled_until_service_filled(qtbot) -> None:
    dlg = CredentialDialog()
    qtbot.addWidget(dlg)
    assert not dlg._ok_btn.isEnabled()
    dlg._service.setText("Garmin Connect")
    assert dlg._ok_btn.isEnabled()


def test_credential_dialog_defaults_to_manual(qtbot) -> None:
    dlg = CredentialDialog()
    qtbot.addWidget(dlg)
    assert dlg._manual_radio.isChecked()
    assert not dlg._password.isHidden()
    assert dlg._keepass_row.isHidden()


def test_credential_dialog_service_label_is_account_name(qtbot) -> None:
    dlg = CredentialDialog()
    qtbot.addWidget(dlg)
    labels = [w.text() for w in dlg.findChildren(QLabel)]
    assert "Account name:" in labels


def test_credential_dialog_service_label_says_title_in_keepass_mode(qtbot) -> None:
    """The field is used verbatim as the KeePass Title - the label must say so."""
    dlg = CredentialDialog()
    qtbot.addWidget(dlg)
    dlg._keepass_radio.setChecked(True)
    assert dlg._service_label.text() == "KeePass entry title:"
    assert "Title" in dlg._service.placeholderText()
    assert "Title" in dlg._service.toolTip()


def test_credential_dialog_service_label_reverts_to_account_name(qtbot) -> None:
    dlg = CredentialDialog()
    qtbot.addWidget(dlg)
    dlg._keepass_radio.setChecked(True)
    dlg._manual_radio.setChecked(True)
    assert dlg._service_label.text() == "Account name:"
    assert dlg._service.placeholderText() == ""


def test_credential_dialog_marks_url_informational_in_keepass_mode(qtbot) -> None:
    dlg = CredentialDialog()
    qtbot.addWidget(dlg)
    assert dlg._url_label.text() == "URL:"
    dlg._keepass_radio.setChecked(True)
    assert "informational" in dlg._url_label.text()


def test_credential_dialog_url_dropdown_has_service_presets(qtbot) -> None:
    dlg = CredentialDialog()
    qtbot.addWidget(dlg)
    urls = [dlg._url.itemText(i) for i in range(dlg._url.count())]
    assert "https://connect.garmin.com" in urls
    assert "https://intervals.icu" in urls
    assert dlg._url.isEditable()


def test_credential_dialog_manual_result(qtbot) -> None:
    dlg = CredentialDialog()
    qtbot.addWidget(dlg)
    dlg._service.setText("Garmin Connect")
    dlg._url.setCurrentText("https://connect.garmin.com")
    dlg._login.setText("me@x")
    dlg._password.setText("secret")
    entry = dlg.result_entry()
    assert entry.source == "manual"
    assert entry.password == "secret"
    assert entry.keepass_path == ""


def test_credential_dialog_keepass_switches_fields(qtbot) -> None:
    dlg = CredentialDialog()
    qtbot.addWidget(dlg)
    dlg._keepass_radio.setChecked(True)
    assert not dlg._keepass_row.isHidden()
    assert dlg._password.isHidden()


def test_credential_dialog_keepass_requires_path(qtbot) -> None:
    dlg = CredentialDialog()
    qtbot.addWidget(dlg)
    dlg._service.setText("Garmin Connect")
    assert dlg._ok_btn.isEnabled()
    dlg._keepass_radio.setChecked(True)
    assert not dlg._ok_btn.isEnabled()
    dlg._keepass_path.setText("/x/db.kdbx")
    assert dlg._ok_btn.isEnabled()


def test_credential_dialog_keepass_result(qtbot) -> None:
    dlg = CredentialDialog()
    qtbot.addWidget(dlg)
    dlg._service.setText("Garmin Connect")
    dlg._login.setText("me@x")
    dlg._keepass_radio.setChecked(True)
    dlg._keepass_path.setText("/home/me/db.kdbx")
    entry = dlg.result_entry()
    assert entry.source == "keepass"
    assert entry.keepass_path == "/home/me/db.kdbx"
    assert entry.password == ""


def test_credential_dialog_prefilled_keepass(qtbot) -> None:
    existing = CredentialEntry(
        "Garmin Connect",
        "https://connect.garmin.com",
        "me@x",
        source="keepass",
        keepass_path="/x/db.kdbx",
    )
    dlg = CredentialDialog(entry=existing)
    qtbot.addWidget(dlg)
    assert dlg._keepass_radio.isChecked()
    assert dlg._keepass_path.text() == "/x/db.kdbx"


def test_credential_dialog_browse_keepass_sets_path(qtbot, monkeypatch) -> None:
    from PySide6.QtWidgets import QFileDialog

    dlg = CredentialDialog()
    qtbot.addWidget(dlg)
    monkeypatch.setattr(
        QFileDialog, "getOpenFileName", lambda *a, **k: ("/chosen/db.kdbx", "")
    )
    dlg._browse_keepass()
    assert dlg._keepass_path.text() == "/chosen/db.kdbx"


def test_credential_dialog_browse_keepass_cancel_keeps_path(qtbot, monkeypatch) -> None:
    from PySide6.QtWidgets import QFileDialog

    dlg = CredentialDialog()
    qtbot.addWidget(dlg)
    dlg._keepass_path.setText("/existing/db.kdbx")
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a, **k: ("", ""))
    dlg._browse_keepass()
    assert dlg._keepass_path.text() == "/existing/db.kdbx"


# ---------------------------------------------------------------------------
# CredentialsTab
# ---------------------------------------------------------------------------


def test_credentials_tab_starts_empty(qtbot, store: ConfigStore) -> None:
    tab = CredentialsTab(store)
    qtbot.addWidget(tab)
    assert tab._table.rowCount() == 0


def test_credentials_tab_add_credential(qtbot, store: ConfigStore, monkeypatch) -> None:
    tab = CredentialsTab(store)
    qtbot.addWidget(tab)

    class _AcceptDialog:
        def __init__(self, *a, **k):
            pass

        def exec(self):
            return QDialog.DialogCode.Accepted

        def result_entry(self):
            return _GARMIN_CRED

    monkeypatch.setattr("app.gui.app.CredentialDialog", _AcceptDialog)
    tab._add()
    assert tab._table.rowCount() == 1
    assert store.load_credentials()[0].login == "me@x"


def _dialog_answering(monkeypatch, typed, *answers):
    """A credential dialog answering each exec in turn with `typed`; the entries it
    was opened with are kept."""
    shown: list = []
    queue = list(answers)

    class _Dialog:
        def __init__(self, entry=None, parent=None):
            shown.append(entry)

        def exec(self):
            return queue.pop(0)

        def result_entry(self):
            return typed

    monkeypatch.setattr("app.gui.app.CredentialDialog", _Dialog)
    return shown


@pytest.mark.parametrize(
    ("source", "advice"), [("manual", "another name"), ("keepass", "another login")]
)
def test_credentials_tab_refuses_a_second_account_of_one_name_and_login(
    qtbot, store: ConfigStore, monkeypatch, source, advice
) -> None:
    # A target finds its account by name and login: of two alike it took the first,
    # whatever site the second was for.
    store.save_credentials([_GARMIN_CRED])
    tab = CredentialsTab(store)
    qtbot.addWidget(tab)
    warned: list[str] = []
    monkeypatch.setattr(
        "app.gui.app.QMessageBox.warning", lambda *a, **k: warned.append(a[2])
    )
    typed = CredentialEntry(
        _GARMIN_CRED.service, "https://other", "me@x", source=source
    )
    accepted, cancelled = QDialog.DialogCode.Accepted, QDialog.DialogCode.Rejected
    shown = _dialog_answering(monkeypatch, typed, accepted, cancelled)
    tab._add()
    assert len(store.load_credentials()) == 1 and advice in warned[0]
    assert shown == [None, typed]  # asked again with what was typed, the token too


def test_credentials_tab_edits_an_account_into_its_own_name_and_login(
    qtbot, store: ConfigStore, monkeypatch
) -> None:
    store.save_credentials([_GARMIN_CRED])
    tab = CredentialsTab(store)
    qtbot.addWidget(tab)
    typed = CredentialEntry(_GARMIN_CRED.service, "https://other", "me@x")
    _dialog_answering(monkeypatch, typed, QDialog.DialogCode.Accepted)
    tab._table.setCurrentCell(0, 0)
    tab._edit()  # the account itself, changed: not another one
    assert store.load_credentials()[0].url == "https://other"


def test_credentials_tab_hides_manual_password_in_table(
    qtbot, store: ConfigStore
) -> None:
    store.save_credentials([_GARMIN_CRED])
    tab = CredentialsTab(store)
    qtbot.addWidget(tab)
    cell = tab._table.item(0, 4)
    assert cell is not None
    assert "pw" not in cell.text()


def test_credentials_tab_delete_credential(
    qtbot, store: ConfigStore, monkeypatch
) -> None:
    from PySide6.QtWidgets import QMessageBox

    store.save_credentials([_GARMIN_CRED])
    tab = CredentialsTab(store)
    qtbot.addWidget(tab)
    assert tab._table.rowCount() == 1

    tab._table.selectRow(0)
    monkeypatch.setattr(
        "app.gui.app.QMessageBox.question",
        lambda *a, **k: QMessageBox.StandardButton.Yes,
    )
    tab._delete()
    assert tab._table.rowCount() == 0
    assert store.load_credentials() == []


def test_credentials_tab_edit_noop_on_cancel(
    qtbot, store: ConfigStore, monkeypatch
) -> None:
    store.save_credentials([_GARMIN_CRED])
    tab = CredentialsTab(store)
    qtbot.addWidget(tab)

    class _RejectDialog:
        def __init__(self, *a, **k):
            pass

        def exec(self):
            return QDialog.DialogCode.Rejected

    monkeypatch.setattr("app.gui.app.CredentialDialog", _RejectDialog)
    tab._table.selectRow(0)
    tab._edit()
    assert tab._table.rowCount() == 1
    assert store.load_credentials()[0].login == "me@x"


def test_credentials_tab_double_click_opens_edit(
    qtbot, store: ConfigStore, monkeypatch
) -> None:
    store.save_credentials([_GARMIN_CRED])
    tab = CredentialsTab(store)
    qtbot.addWidget(tab)

    class _AcceptDialog:
        def __init__(self, *a, **k):
            pass

        def exec(self):
            return QDialog.DialogCode.Accepted

        def result_entry(self):
            return CredentialEntry("garmin", "", "edited@x", password="pw")

    monkeypatch.setattr("app.gui.app.CredentialDialog", _AcceptDialog)
    tab._table.selectRow(0)
    # Emitting the signal exercises the same path a real double-click takes.
    tab._table.itemDoubleClicked.emit(tab._table.item(0, 0))
    assert store.load_credentials()[0].login == "edited@x"


def test_credentials_tab_load_from_file(
    qtbot, store: ConfigStore, monkeypatch, tmp_path: Path
) -> None:
    creds_file = tmp_path / "creds.json"
    creds_file.write_text(
        json.dumps(
            [
                {
                    "service": "garmin",
                    "url": "https://connect.garmin.com",
                    "login": "loaded@x",
                    "password": "pw",
                    "source": "manual",
                }
            ]
        )
    )

    tab = CredentialsTab(store)
    qtbot.addWidget(tab)

    from PySide6.QtWidgets import QFileDialog

    monkeypatch.setattr(
        QFileDialog, "getOpenFileName", lambda *a, **k: (str(creds_file), "")
    )
    tab._load_from_file()
    assert tab._table.rowCount() == 1
    cell = tab._table.item(0, 2)
    assert cell is not None
    assert cell.text() == "loaded@x"


def test_credentials_tab_entries_returns_copy(qtbot, store: ConfigStore) -> None:
    store.save_credentials([_GARMIN_CRED])
    tab = CredentialsTab(store)
    qtbot.addWidget(tab)
    entries = tab.entries()
    entries.clear()
    assert len(tab.entries()) == 1


# ---------------------------------------------------------------------------
# TargetDialog
# ---------------------------------------------------------------------------


def test_target_dialog_lists_credentials(qtbot) -> None:
    dlg = TargetDialog([_GARMIN_CRED])
    qtbot.addWidget(dlg)
    assert dlg._credential.count() == 1
    target = dlg.result_target()
    assert target.connector == "garmin"
    assert target.credential_service == "garmin"
    assert target.credential_login == "me@x"


def test_target_dialog_ok_disabled_without_credentials(qtbot) -> None:
    dlg = TargetDialog([])
    qtbot.addWidget(dlg)
    assert dlg.result_target().credential_service == ""


def test_target_dialog_needs_a_credential_for_a_service(qtbot) -> None:
    dlg = TargetDialog([])
    qtbot.addWidget(dlg)
    assert dlg._form.isRowVisible(dlg._credential)
    assert not dlg._form.isRowVisible(dlg._folder_row)
    assert not dlg._ok_btn.isEnabled()


def test_target_dialog_takes_a_folder_for_zwift(qtbot) -> None:
    dlg = TargetDialog([])
    qtbot.addWidget(dlg)
    dlg._connector.setCurrentText("zwift")
    assert not dlg._form.isRowVisible(dlg._credential)
    assert dlg._form.isRowVisible(dlg._folder_row)
    # Zwift finds its own folder, so an empty one is fine.
    assert dlg._ok_btn.isEnabled()
    dlg._folder.setText(" /home/me/zwift ")
    assert dlg.result_target() == UploadTarget("zwift", folder="/home/me/zwift")


def test_target_dialog_asks_the_site_for_a_member_a_coach_plans_for(qtbot) -> None:
    site = CredentialEntry("cycling-site", "https://universalbicycle.team", "coach")
    dlg = TargetDialog([site])
    qtbot.addWidget(dlg)
    assert not dlg._form.isRowVisible(dlg._member)  # garmin first: no member there
    dlg._connector.setCurrentText("cycling-site")
    assert dlg._form.isRowVisible(dlg._member)
    assert dlg.result_target().member is None  # empty: the coach's own Training
    dlg._member.setText("7")
    assert dlg.result_target() == UploadTarget(
        "cycling-site", "cycling-site", "coach", member=7
    )
    dlg._connector.setCurrentText("intervals")
    assert dlg.result_target().member is None  # only the site takes one


@pytest.mark.parametrize("typed", ["1,234", "1.000", "1\u00a0000", "42 ", " 42"])
def test_target_dialog_s_member_id_takes_digits_alone(qtbot, typed) -> None:
    # (review) a locale's group separator passed the field and then failed silently
    site = CredentialEntry("cycling-site", "https://universalbicycle.team", "coach")
    dlg = TargetDialog([site])
    qtbot.addWidget(dlg)
    dlg._connector.setCurrentText("cycling-site")
    qtbot.keyClicks(dlg._member, typed)
    shown = dlg._member.text().strip()
    assert shown.isdigit() or not shown
    assert dlg.result_target().member == (int(shown) if shown else None)


def test_target_dialog_s_member_id_pasted_with_spaces_is_kept(qtbot) -> None:
    # (review) "42 " pasted from a spreadsheet was refused whole: the coach's own
    # Training took the workouts
    site = CredentialEntry("cycling-site", "https://universalbicycle.team", "coach")
    dlg = TargetDialog([site])
    qtbot.addWidget(dlg)
    dlg._connector.setCurrentText("cycling-site")
    dlg._member.insert(" 42 ")
    assert dlg.result_target().member == 42


def test_target_dialog_needs_a_folder_for_erg_files(qtbot) -> None:
    dlg = TargetDialog([])
    qtbot.addWidget(dlg)
    dlg._connector.setCurrentText("erg-file")
    assert not dlg._ok_btn.isEnabled()
    dlg._folder.setText("/home/me/erg")
    assert dlg._ok_btn.isEnabled()


def test_target_dialog_preselects_a_folder_target(qtbot) -> None:
    dlg = TargetDialog([], target=UploadTarget("zwift", folder="/home/me/zwift"))
    qtbot.addWidget(dlg)
    assert dlg._connector.currentText() == "zwift"
    assert dlg._folder.text() == "/home/me/zwift"


def test_target_dialog_browse_fills_the_folder(qtbot, monkeypatch) -> None:
    dlg = TargetDialog([])
    qtbot.addWidget(dlg)
    monkeypatch.setattr(
        "app.gui.app.QFileDialog.getExistingDirectory", lambda *a, **k: "/home/me/z"
    )
    dlg._browse_folder()
    assert dlg._folder.text() == "/home/me/z"


def test_target_dialog_preselects_existing_target(qtbot) -> None:
    other = CredentialEntry(service="garmin", url="", login="other@x", password="p")
    dlg = TargetDialog(
        [_GARMIN_CRED, other],
        target=UploadTarget("garmin", "garmin", "other@x"),
    )
    qtbot.addWidget(dlg)
    assert dlg.result_target().credential_login == "other@x"


# ---------------------------------------------------------------------------
# UploadTab - targets table
# ---------------------------------------------------------------------------


def _upload_tab(qtbot, store: ConfigStore) -> UploadTab:
    tab = UploadTab(store, CredentialsTab(store))
    qtbot.addWidget(tab)
    return tab


def test_upload_tab_starts_with_no_targets(qtbot, store: ConfigStore) -> None:
    assert _upload_tab(qtbot, store)._table.rowCount() == 0


def test_upload_tab_second_column_names_both_kinds_of_target(
    qtbot, store: ConfigStore
) -> None:
    tab = _upload_tab(qtbot, store)
    header = tab._table.horizontalHeaderItem(1)
    assert header is not None
    assert header.text() == "Credential / Folder"


def test_upload_tab_names_the_member_a_site_target_plans_for(
    qtbot, store: ConfigStore
) -> None:
    site = CredentialEntry("cycling-site", "https://universalbicycle.team", "coach")
    store.save_credentials([site])
    store.save_targets(
        [UploadTarget("cycling-site", "cycling-site", "coach", member=7)]
    )
    tab = _upload_tab(qtbot, store)
    item = tab._table.item(0, 1)
    assert item is not None and item.text() == "cycling-site (coach), member 7"
    assert tab._resolve_targets()[0][0].member == 7


def test_upload_tab_loads_persisted_targets(qtbot, store: ConfigStore) -> None:
    store.save_credentials([_GARMIN_CRED])
    store.save_targets([_GARMIN_TARGET])
    tab = _upload_tab(qtbot, store)
    assert tab._table.rowCount() == 1
    cell = tab._table.item(0, 0)
    assert cell is not None
    assert cell.text() == "garmin"


def test_upload_tab_marks_target_with_missing_credential(
    qtbot, store: ConfigStore
) -> None:
    store.save_targets([_GARMIN_TARGET])  # no credentials saved
    tab = _upload_tab(qtbot, store)
    cell = tab._table.item(0, 1)
    assert cell is not None
    assert "missing" in cell.text()


def test_upload_tab_add_target(qtbot, store: ConfigStore, monkeypatch) -> None:
    store.save_credentials([_GARMIN_CRED])
    tab = _upload_tab(qtbot, store)

    class _AcceptDialog:
        def __init__(self, *a, **k):
            pass

        def exec(self):
            return QDialog.DialogCode.Accepted

        def result_target(self):
            return _GARMIN_TARGET

    monkeypatch.setattr("app.gui.app.TargetDialog", _AcceptDialog)
    tab._add_target()
    assert tab._table.rowCount() == 1
    assert store.load_targets()[0].connector == "garmin"


def test_upload_tab_adds_a_folder_target_without_credentials(
    qtbot, store: ConfigStore, monkeypatch
) -> None:
    tab = _upload_tab(qtbot, store)  # no credentials saved

    class _AcceptDialog:
        def __init__(self, *a, **k):
            pass

        def exec(self):
            return QDialog.DialogCode.Accepted

        def result_target(self):
            return UploadTarget("zwift", folder="/home/me/zwift")

    monkeypatch.setattr("app.gui.app.TargetDialog", _AcceptDialog)
    tab._add_target()
    assert store.load_targets()[0].folder == "/home/me/zwift"
    cell = tab._table.item(0, 1)
    assert cell is not None
    assert cell.text() == "folder: /home/me/zwift"


def test_upload_tab_delete_target(qtbot, store: ConfigStore) -> None:
    store.save_credentials([_GARMIN_CRED])
    store.save_targets([_GARMIN_TARGET])
    tab = _upload_tab(qtbot, store)
    tab._table.selectRow(0)
    tab._delete_target()
    assert tab._table.rowCount() == 0
    assert store.load_targets() == []


def test_upload_tab_delete_target_noop_without_selection(
    qtbot, store: ConfigStore
) -> None:
    store.save_credentials([_GARMIN_CRED])
    store.save_targets([_GARMIN_TARGET])
    tab = _upload_tab(qtbot, store)
    tab._table.clearSelection()
    tab._table.setCurrentCell(-1, -1)
    tab._delete_target()
    assert tab._table.rowCount() == 1


def test_upload_tab_edit_target(qtbot, store: ConfigStore, monkeypatch) -> None:
    other = CredentialEntry(service="garmin", url="", login="other@x", password="p")
    store.save_credentials([_GARMIN_CRED, other])
    store.save_targets([_GARMIN_TARGET])
    tab = _upload_tab(qtbot, store)

    class _AcceptDialog:
        def __init__(self, *a, **k):
            pass

        def exec(self):
            return QDialog.DialogCode.Accepted

        def result_target(self):
            return UploadTarget("garmin", "garmin", "other@x")

    monkeypatch.setattr("app.gui.app.TargetDialog", _AcceptDialog)
    tab._table.selectRow(0)
    tab._edit_target()
    assert store.load_targets()[0].credential_login == "other@x"


def test_upload_tab_double_click_opens_edit(
    qtbot, store: ConfigStore, monkeypatch
) -> None:
    other = CredentialEntry(service="garmin", url="", login="other@x", password="p")
    store.save_credentials([_GARMIN_CRED, other])
    store.save_targets([_GARMIN_TARGET])
    tab = _upload_tab(qtbot, store)

    class _AcceptDialog:
        def __init__(self, *a, **k):
            pass

        def exec(self):
            return QDialog.DialogCode.Accepted

        def result_target(self):
            return UploadTarget("garmin", "garmin", "other@x")

    monkeypatch.setattr("app.gui.app.TargetDialog", _AcceptDialog)
    tab._table.selectRow(0)
    tab._table.itemDoubleClicked.emit(tab._table.item(0, 0))
    assert store.load_targets()[0].credential_login == "other@x"


# ---------------------------------------------------------------------------
# UploadTab - plan file and upload guards
# ---------------------------------------------------------------------------


def test_upload_tab_plan_path_field_fills_width_when_fields_stay_at_size_hint(
    qtbot, store: ConfigStore, stay_at_size_hint_style: None
) -> None:
    """The path field must fill the row even under the macOS field policy."""
    tab = _upload_tab(qtbot, store)
    tab.resize(1000, 600)
    tab.show()
    qtbot.waitExposed(tab)

    group = tab._plan_path.parentWidget()
    assert group is not None
    assert tab._plan_path.width() > group.width() * 0.7


def test_credential_dialog_fields_fill_width_when_fields_stay_at_size_hint(
    qtbot, stay_at_size_hint_style: None
) -> None:
    """Same policy, same requirement: no dead space right of the dialog fields."""
    dlg = CredentialDialog()
    qtbot.addWidget(dlg)
    dlg.resize(700, 400)
    dlg.show()
    qtbot.waitExposed(dlg)

    for field in (dlg._service, dlg._url, dlg._login, dlg._password):
        assert field.width() > dlg.width() * 0.7


def test_target_dialog_fields_fill_width_when_fields_stay_at_size_hint(
    qtbot, stay_at_size_hint_style: None
) -> None:
    dlg = TargetDialog([_GARMIN_CRED])
    qtbot.addWidget(dlg)
    dlg.resize(700, 200)
    dlg.show()
    qtbot.waitExposed(dlg)

    for field in (dlg._connector, dlg._credential):
        assert field.width() > dlg.width() * 0.7


def test_upload_tab_browse_plan_sets_and_persists_path(
    qtbot, store: ConfigStore, monkeypatch, tmp_path: Path
) -> None:
    from PySide6.QtWidgets import QFileDialog

    plan_file = _plan_file(tmp_path, _VALID_PLAN)
    monkeypatch.setattr(
        QFileDialog, "getOpenFileName", lambda *a, **k: (str(plan_file), "")
    )
    tab = _upload_tab(qtbot, store)
    tab._browse_plan()
    assert tab._plan_path.text() == str(plan_file)
    assert store.load_gui_config().last_plan_path == str(plan_file)


def test_upload_tab_warns_when_no_plan_path(
    qtbot, store: ConfigStore, monkeypatch
) -> None:
    warned: list[str] = []
    monkeypatch.setattr(
        "app.gui.app.QMessageBox.warning", lambda *a, **k: warned.append(a[2])
    )
    tab = _upload_tab(qtbot, store)
    tab._plan_path.setText("")
    tab._run_upload()
    assert any("plan" in w.lower() for w in warned)


def test_upload_tab_warns_when_no_targets(
    qtbot, store: ConfigStore, monkeypatch, tmp_path: Path
) -> None:
    warned: list[str] = []
    monkeypatch.setattr(
        "app.gui.app.QMessageBox.warning", lambda *a, **k: warned.append(a[2])
    )
    tab = _upload_tab(qtbot, store)
    tab._plan_path.setText(str(_plan_file(tmp_path, _VALID_PLAN)))
    tab._run_upload()
    assert any("target" in w.lower() for w in warned)


def test_upload_tab_warns_when_target_credential_missing(
    qtbot, store: ConfigStore, monkeypatch, tmp_path: Path
) -> None:
    store.save_targets([_GARMIN_TARGET])  # credential was deleted
    warned: list[str] = []
    monkeypatch.setattr(
        "app.gui.app.QMessageBox.warning", lambda *a, **k: warned.append(a[2])
    )
    tab = _upload_tab(qtbot, store)
    tab._plan_path.setText(str(_plan_file(tmp_path, _VALID_PLAN)))
    tab._run_upload()
    assert any("no credential of their own" in w for w in warned)
    assert tab._worker is None


def test_upload_tab_resolve_targets_reports_missing(qtbot, store: ConfigStore) -> None:
    store.save_targets([_GARMIN_TARGET])
    tab = _upload_tab(qtbot, store)
    resolved, missing = tab._resolve_targets()
    assert resolved == []
    assert missing == ["garmin / garmin"]


def test_upload_tab_resolves_a_folder_target_without_credentials(
    qtbot, store: ConfigStore
) -> None:
    store.save_targets([UploadTarget("zwift", folder="/home/me/zwift")])
    resolved, missing = _upload_tab(qtbot, store)._resolve_targets()
    assert missing == []
    assert resolved == [ResolvedTarget("zwift", folder="/home/me/zwift")]


def test_upload_tab_resolve_targets_succeeds(qtbot, store: ConfigStore) -> None:
    store.save_credentials([_GARMIN_CRED])
    store.save_targets([_GARMIN_TARGET])
    tab = _upload_tab(qtbot, store)
    resolved, missing = tab._resolve_targets()
    assert missing == []
    assert resolved[0].credential is not None
    assert resolved[0].credential.login == "me@x"


def test_upload_tab_cancelled_keepass_prompt_aborts_upload(
    qtbot, store: ConfigStore, monkeypatch, tmp_path: Path
) -> None:
    kp_cred = CredentialEntry(
        service="garmin", url="", login="me@x", source="keepass", keepass_path="/d.kdbx"
    )
    store.save_credentials([kp_cred])
    store.save_targets([_GARMIN_TARGET])
    tab = _upload_tab(qtbot, store)
    tab._plan_path.setText(str(_plan_file(tmp_path, _VALID_PLAN)))

    monkeypatch.setattr("app.gui.app.QInputDialog.getText", lambda *a, **k: ("", False))
    tab._run_upload()
    assert tab._worker is None


def test_upload_tab_prompts_once_per_keepass_file(
    qtbot, store: ConfigStore, monkeypatch
) -> None:
    """Two credentials in one .kdbx must trigger a single password prompt."""
    calls: list[str] = []

    def _fake_get_text(*args, **kwargs) -> tuple[str, bool]:
        calls.append(args[2])
        return "secret", True

    monkeypatch.setattr("app.gui.app.QInputDialog.getText", _fake_get_text)
    tab = _upload_tab(qtbot, store)
    a = CredentialEntry("garmin", "", "a@x", source="keepass", keepass_path="/db.kdbx")
    b = CredentialEntry("garmin", "", "b@x", source="keepass", keepass_path="/db.kdbx")
    proceed, passwords = tab._prompt_keepass_passwords(_keepass_paths([a, b]))
    assert proceed
    assert len(calls) == 1
    assert passwords == {"/db.kdbx": "secret"}


# ---------------------------------------------------------------------------
# UploadWorker
# ---------------------------------------------------------------------------


def _run_worker(qtbot, worker: UploadWorker) -> tuple[list[str], list[int]]:
    lines: list[str] = []
    results: list[int] = []
    worker.log_line.connect(lines.append)
    worker.finished.connect(results.append)
    with qtbot.waitSignal(worker.finished, timeout=5000):
        worker.start()
    worker.wait()
    return lines, results


def _worker(plan_path: Path, tmp_path: Path, **kwargs) -> UploadWorker:
    return UploadWorker(
        plan_path=str(plan_path),
        targets=kwargs.pop("targets", [ResolvedTarget("garmin", _GARMIN_CRED)]),
        keepass_passwords=kwargs.pop("keepass_passwords", {}),
        cache_dir=tmp_path / "cache",
    )


def test_upload_worker_errors_on_missing_file(qtbot, tmp_path: Path) -> None:
    lines, results = _run_worker(
        qtbot, _worker(tmp_path / "nonexistent.json", tmp_path)
    )
    assert results == [1]
    assert any("ERROR" in ln for ln in lines)


def test_upload_worker_errors_without_targets(qtbot, tmp_path: Path) -> None:
    plan = _plan_file(tmp_path, _VALID_PLAN)
    lines, results = _run_worker(qtbot, _worker(plan, tmp_path, targets=[]))
    assert results == [1]
    assert any("No upload targets" in ln for ln in lines)


def test_upload_worker_errors_on_invalid_json(qtbot, tmp_path: Path) -> None:
    bad = tmp_path / "bad.json"
    bad.write_text("{not json}")
    _, results = _run_worker(qtbot, _worker(bad, tmp_path))
    assert results == [1]


def test_upload_worker_uploads_single_workout(qtbot, tmp_path: Path) -> None:
    plan = _plan_file(tmp_path, _VALID_PLAN)
    connector = MagicMock()
    connector.upload.return_value = "w-1"
    with patch("app.connectors.registry.get_connector", return_value=connector):
        lines, results = _run_worker(qtbot, _worker(plan, tmp_path))
    assert results == [0]
    assert connector.upload.call_count == 1
    assert any("1/1" in ln for ln in lines)


def test_upload_worker_uploads_every_workout_in_file(qtbot, tmp_path: Path) -> None:
    plan = _plan_file(tmp_path, _MULTI_PLAN, "multi.json")
    connector = MagicMock()
    connector.upload.return_value = "w-n"
    with patch("app.connectors.registry.get_connector", return_value=connector):
        lines, results = _run_worker(qtbot, _worker(plan, tmp_path))
    assert results == [0]
    assert connector.upload.call_count == 2
    assert any("2/2" in ln for ln in lines)


def test_upload_worker_logs_in_once_per_target(qtbot, tmp_path: Path) -> None:
    plan = _plan_file(tmp_path, _MULTI_PLAN, "multi.json")
    connector = MagicMock()
    connector.upload.return_value = "w-n"
    with patch("app.connectors.registry.get_connector", return_value=connector):
        _run_worker(qtbot, _worker(plan, tmp_path))
    connector.login.assert_called_once()


def test_upload_worker_uploads_to_every_target(qtbot, tmp_path: Path) -> None:
    plan = _plan_file(tmp_path, _MULTI_PLAN, "multi.json")
    second = CredentialEntry("garmin", "", "two@x", password="pw2")
    targets = [
        ResolvedTarget("garmin", _GARMIN_CRED),
        ResolvedTarget("garmin", second),
    ]
    connector = MagicMock()
    connector.upload.return_value = "w-n"
    with patch("app.connectors.registry.get_connector", return_value=connector):
        _, results = _run_worker(qtbot, _worker(plan, tmp_path, targets=targets))
    assert results == [0]
    assert connector.upload.call_count == 4  # 2 workouts x 2 targets


def test_upload_worker_continues_after_one_workout_fails(qtbot, tmp_path: Path) -> None:
    plan = _plan_file(tmp_path, _MULTI_PLAN, "multi.json")
    connector = MagicMock()
    connector.upload.side_effect = [RuntimeError("boom"), "w-2"]
    with patch("app.connectors.registry.get_connector", return_value=connector):
        _, results = _run_worker(qtbot, _worker(plan, tmp_path))
    assert results == [1]
    assert connector.upload.call_count == 2


def test_upload_worker_login_failure_skips_target(qtbot, tmp_path: Path) -> None:
    plan = _plan_file(tmp_path, _MULTI_PLAN, "multi.json")
    connector = MagicMock()
    connector.login.side_effect = RuntimeError("bad password")
    with patch("app.connectors.registry.get_connector", return_value=connector):
        lines, results = _run_worker(qtbot, _worker(plan, tmp_path))
    assert results == [1]
    connector.upload.assert_not_called()
    assert any("Login" in ln for ln in lines)


def test_upload_worker_caches_payload_per_workout(qtbot, tmp_path: Path) -> None:
    plan = _plan_file(tmp_path, _MULTI_PLAN, "multi.json")
    connector = MagicMock()
    connector.upload.return_value = "w-n"
    with patch("app.connectors.registry.get_connector", return_value=connector):
        _run_worker(qtbot, _worker(plan, tmp_path))
    cached = {p.name for p in (tmp_path / "cache" / "workouts").iterdir()}
    assert any("morning" in n for n in cached)
    assert any("evening" in n for n in cached)


def test_upload_worker_saves_one_source_snapshot_per_run(qtbot, tmp_path: Path) -> None:
    """The whole file is one source artifact, not one copy per workout."""
    plan = _plan_file(tmp_path, _MULTI_PLAN, "multi.json")
    connector = MagicMock()
    connector.upload.return_value = "w-n"
    with patch("app.connectors.registry.get_connector", return_value=connector):
        _run_worker(qtbot, _worker(plan, tmp_path))
    workouts_dir = tmp_path / "cache" / "workouts"
    sources = [p.name for p in workouts_dir.iterdir() if ".source." in p.name]
    assert sources == ["multi.source.json"]


def test_upload_worker_keepass_request_uses_connector_name_as_url(
    qtbot, tmp_path: Path, monkeypatch
) -> None:
    """A KeePass entry whose URL is shorter than the stored one must still match.

    The provider matches request.url as a substring of the entry URL, so the
    GUI has to send the connector name just like the CLI does.
    """
    from app.credentials.base import CredentialRequest

    seen: list[CredentialRequest] = []

    class _Provider:
        def get(self, request):
            seen.append(request)
            from app.credentials.base import Credentials

            return Credentials(login="kp@x", password="kp-pw")

    monkeypatch.setattr("app.gui.app._keepass_provider", lambda *a: _Provider())

    kp_cred = CredentialEntry(
        service="garmin",
        url="https://connect.garmin.com",
        login="kp@x",
        source="keepass",
        keepass_path="/db.kdbx",
    )
    plan = _plan_file(tmp_path, _VALID_PLAN)
    connector = MagicMock()
    connector.upload.return_value = "w-1"
    with patch("app.connectors.registry.get_connector", return_value=connector):
        _, results = _run_worker(
            qtbot,
            _worker(plan, tmp_path, targets=[ResolvedTarget("garmin", kp_cred)]),
        )

    assert results == [0]
    assert seen[0].url == "garmin"
    assert seen[0].service == "garmin"
    assert seen[0].login == "kp@x"


def test_upload_worker_sends_to_the_credential_s_site_and_member(
    qtbot, tmp_path: Path, monkeypatch
) -> None:
    """A site's KeePass entry is found by the site's host, wherever its URL goes."""
    from app.connectors.cycling_site import CyclingSiteConnector
    from app.credentials.base import CredentialRequest, Credentials

    seen: list[CredentialRequest] = []

    class _Provider:
        def get(self, request):
            seen.append(request)
            return Credentials(login="coach", password="personal-token")

    monkeypatch.setattr("app.gui.app._keepass_provider", lambda *a: _Provider())
    site = CredentialEntry(
        service="My site",
        url="https://universalbicycle.team",
        login="coach",
        source="keepass",
        keepass_path="/db.kdbx",
    )
    connector = MagicMock(spec=CyclingSiteConnector)
    connector.upload.return_value = "42"
    plan = _plan_file(tmp_path, _VALID_PLAN)
    target = ResolvedTarget("cycling-site", site, member=7)
    with patch("app.connectors.registry.get_connector", return_value=connector):
        _, results = _run_worker(qtbot, _worker(plan, tmp_path, targets=[target]))

    assert results == [0]
    assert seen[0].url == "universalbicycle.team"
    assert (connector.site, connector.member) == ("https://universalbicycle.team", 7)


def test_upload_worker_reports_a_site_credential_without_an_address(
    qtbot, tmp_path: Path
) -> None:
    from app.connectors.cycling_site import CyclingSiteConnector

    site = CredentialEntry("My site", "universalbicycle.team", "coach", "token")
    connector = MagicMock(spec=CyclingSiteConnector)
    plan = _plan_file(tmp_path, _VALID_PLAN)
    with patch("app.connectors.registry.get_connector", return_value=connector):
        lines, results = _run_worker(
            qtbot,
            _worker(plan, tmp_path, targets=[ResolvedTarget("cycling-site", site)]),
        )

    assert results == [1]
    assert any("https://host" in line for line in lines)
    connector.login.assert_not_called()


def test_upload_worker_clears_keepass_passwords_after_run(
    qtbot, tmp_path: Path
) -> None:
    passwords = {"/db.kdbx": "master"}
    worker = _worker(tmp_path / "missing.json", tmp_path, keepass_passwords=passwords)
    _run_worker(qtbot, worker)
    assert passwords == {}


# ---------------------------------------------------------------------------
# MainWindow
# ---------------------------------------------------------------------------


def test_main_window_has_upload_and_credentials_tabs(qtbot, store: ConfigStore) -> None:
    win = MainWindow(store)
    qtbot.addWidget(win)
    tabs = win.centralWidget()
    assert isinstance(tabs, QTabWidget)
    labels = [tabs.tabText(i) for i in range(tabs.count())]
    assert labels == ["Upload", "Credentials"]


def test_main_window_title(qtbot, store: ConfigStore) -> None:
    win = MainWindow(store)
    qtbot.addWidget(win)
    assert "Training Plan Generator" in win.windowTitle()


def test_main_window_title_is_the_display_name(qtbot, store: ConfigStore) -> None:
    win = MainWindow(store)
    qtbot.addWidget(win)
    assert win.windowTitle() == APP_DISPLAY_NAME


def test_configure_app_identity_names_the_app_for_the_shell(qapp) -> None:
    before = (
        qapp.applicationName(),
        qapp.applicationDisplayName(),
        qapp.desktopFileName(),
    )
    try:
        configure_app_identity(qapp)
        assert qapp.applicationName() == APP_DISPLAY_NAME
        assert qapp.applicationDisplayName() == APP_DISPLAY_NAME
        assert qapp.desktopFileName() == APP_DESKTOP_NAME
    finally:
        qapp.setApplicationName(before[0])
        qapp.setApplicationDisplayName(before[1])
        qapp.setDesktopFileName(before[2])


def test_display_name_is_not_the_artifact_name() -> None:
    # The regression this guards: the shell name fell back to the packaged
    # file name, so the dock read "training-plan-generator".
    assert APP_DISPLAY_NAME != APP_DESKTOP_NAME
    assert "-" not in APP_DISPLAY_NAME


def test_main_window_refreshes_targets_when_returning_to_upload_tab(
    qtbot, store: ConfigStore
) -> None:
    store.save_targets([_GARMIN_TARGET])
    win = MainWindow(store)
    qtbot.addWidget(win)
    # Credential added after the Upload tab was built.
    win._creds_tab._entries.append(_GARMIN_CRED)
    win._on_tab_changed(0)
    cell = win._upload_tab._table.item(0, 1)
    assert cell is not None
    assert "missing" not in cell.text()


def test_upload_worker_passes_the_plan_date(qtbot, tmp_path: Path) -> None:
    plan = _plan_file(tmp_path, {**_VALID_PLAN, "date": "2026-11-20"})
    connector = MagicMock()
    connector.upload.return_value = "w-1"
    with patch("app.connectors.registry.get_connector", return_value=connector):
        lines, results = _run_worker(qtbot, _worker(plan, tmp_path))
    assert results == [0]
    assert connector.upload.call_args.args[1] == datetime.date(2026, 11, 20)
    assert any('"Morning Ride" for 2026-11-20' in ln for ln in lines)


_ZWIFT_PLAN = {
    "name": "Morning Ride",
    "sport": "cycling",
    "ftp_watts": 250,
    "steps": [
        {
            "type": "interval",
            "duration_seconds": 60,
            "targets": [{"type": "power", "low": 250, "high": 250}],
        }
    ],
}


def test_upload_worker_writes_a_zwift_file_into_the_folder(
    qtbot, tmp_path: Path
) -> None:
    plan = _plan_file(tmp_path, {**_ZWIFT_PLAN, "date": "2026-11-20"})
    folder = tmp_path / "zwift"
    folder.mkdir()
    target = ResolvedTarget("zwift", folder=str(folder))
    lines, results = _run_worker(qtbot, _worker(plan, tmp_path, targets=[target]))
    assert results == [0]
    written = (folder / "2026-11-20_morning_ride.zwo").read_text()
    assert '<SteadyState Duration="60" Power="1.0" />' in written
    assert any(f"Writing .zwo files to {folder}" in ln for ln in lines)


def test_upload_worker_reports_a_missing_folder(qtbot, tmp_path: Path) -> None:
    plan = _plan_file(tmp_path, _ZWIFT_PLAN)
    target = ResolvedTarget("zwift", folder=str(tmp_path / "nope"))
    lines, results = _run_worker(qtbot, _worker(plan, tmp_path, targets=[target]))
    assert results == [1]
    assert any("[ERROR] Folder: Folder not found" in ln for ln in lines)


def test_upload_worker_reports_a_plan_the_connector_cannot_take(
    qtbot, tmp_path: Path
) -> None:
    plan = _plan_file(tmp_path, {**_ZWIFT_PLAN, "sport": "running"})
    target = ResolvedTarget("zwift", folder=str(tmp_path))
    lines, results = _run_worker(qtbot, _worker(plan, tmp_path, targets=[target]))
    assert results == [1]
    assert any("Zwift workouts are rides" in ln for ln in lines)
