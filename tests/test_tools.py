import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from jarvis.tools import match_start_app, matching_exes, resolve_app

APPS = {"whatsapp": "5319275A.WhatsAppDesktop!App",
        "telegram desktop": "Telegram.Desktop!App",
        "microsoft teams": "MSTeams!App",
        "teams machine-wide installer": "TeamsInstaller"}


def resolve(name, on_path=(), app_paths=()):
    return resolve_app(name, which=lambda n: n in on_path or None,
                       app_paths=lambda n: n in app_paths,
                       start_apps=lambda refresh=False: APPS)


def test_folder_and_uri():
    assert resolve("downloads")[0] == "folder"
    assert resolve("ms-settings:") == ("uri", "ms-settings:")


def test_path_and_app_paths_win_first():
    assert resolve("notepad", on_path={"notepad"}) == ("exe", "notepad")
    assert resolve("chrome", app_paths={"chrome"}) == ("exe", "chrome")


def test_store_apps_via_start_menu():
    assert resolve("whatsapp") == ("appid", APPS["whatsapp"])
    assert resolve("telegram") == ("appid", APPS["telegram desktop"])  # prefix
    assert resolve("teams") == ("appid", APPS["microsoft teams"])  # shortest whole-word


def test_unknown_app_is_none_not_a_dialog():
    assert resolve("definitelynotanapp") is None


def test_close_matches_process_names():
    running = {"chrome.exe", "WhatsApp.Root.exe", "chromedriver.exe", "Code.exe"}
    assert matching_exes("chrome", running) == {"chrome.exe"}
    assert matching_exes("whatsapp", running) == {"WhatsApp.Root.exe"}
    assert matching_exes("code", running) == {"Code.exe"}
    assert matching_exes("spotify", running) == set()


def test_match_needs_whole_word():
    assert match_start_app("app", {"whatsapp": "x"}) is None
    assert match_start_app("", APPS) is None
