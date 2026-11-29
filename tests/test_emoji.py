import subprocess
import sys
from io import StringIO

import pytest

from rich._emoji_replace import _emoji_replace
from rich.console import Console
from rich.emoji import Emoji, NoEmoji

from .render import render


def test_no_emoji():
    with pytest.raises(NoEmoji):
        Emoji("ambivalent_bunny")


def test_str_repr():
    assert str(Emoji("pile_of_poo")) == "💩"
    assert repr(Emoji("pile_of_poo")) == "<emoji 'pile_of_poo'>"


def test_replace():
    assert Emoji.replace("my code is :pile_of_poo:") == "my code is 💩"


def test_replace_without_colon_skips_substitution():
    """Emoji codes contain a colon, so substitution must not run without one.

    https://github.com/Textualize/rich/issues/4272
    """

    def fail_sub(repl, text):
        raise AssertionError(f"emoji substitution ran for {text!r}")

    for text in ("", "request 3 failed in handler after 9ms", "plain\ntext"):
        assert _emoji_replace(text, _emoji_sub=fail_sub) is text
        assert (
            _emoji_replace(text, default_variant="emoji", _emoji_sub=fail_sub) is text
        )


def test_replace_without_colon_does_not_load_emoji_table():
    """The emoji table is large; do not import it when the text has no colon."""
    script = """
import sys
from rich._emoji_replace import _emoji_replace

text = "request 3 failed in handler after 9ms"
assert _emoji_replace(text) is text
assert "rich._emoji_codes" not in sys.modules
"""
    completed = subprocess.run(
        [sys.executable, "-c", script],
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stderr


def test_replace_with_colon_still_substitutes():
    assert _emoji_replace("ratio 1:2") == "ratio 1:2"
    assert _emoji_replace("http://example.com") == "http://example.com"
    assert _emoji_replace(":warning:", default_variant="emoji") == "⚠" + "\ufe0f"
    assert _emoji_replace(":warning:", default_variant="text") == "⚠" + "\ufe0e"
    assert _emoji_replace("hello :pile_of_poo:") == "hello 💩"


def test_console_print_without_colon():
    """Markup with no emoji codes keeps its output when replacement is skipped."""
    console = Console(
        file=StringIO(),
        width=100,
        force_terminal=True,
        color_system="truecolor",
        legacy_windows=False,
        _environ={},
    )
    line = (
        "[bold red]ERROR[/] request [cyan]3[/] failed in "
        "[i]handler[/i] after [b]9ms[/]"
    )
    console.print(line)
    assert console.file.getvalue() == (
        "\x1b[1;31mERROR\x1b[0m request \x1b[1;36m3\x1b[0m failed in "
        "\x1b[3mhandler\x1b[0m after \x1b[1m9ms\x1b[0m\n"
    )


def test_console_print_replaces_emoji_in_markup():
    console = Console(
        file=StringIO(),
        width=100,
        force_terminal=True,
        color_system="truecolor",
        legacy_windows=False,
        _environ={},
    )
    console.print("[bold]ERROR[/] :pile_of_poo:")
    output = console.file.getvalue()
    assert "ERROR" in output
    assert "💩" in output
    assert ":pile_of_poo:" not in output


def test_render():
    render_result = render(Emoji("pile_of_poo"))
    assert render_result == "💩"


def test_variant():
    print(repr(Emoji.replace(":warning:")))
    assert Emoji.replace(":warning:") == "⚠"
    assert Emoji.replace(":warning-text:") == "⚠" + "\ufe0e"
    assert Emoji.replace(":warning-emoji:") == "⚠" + "\ufe0f"
    assert Emoji.replace(":warning-foo:") == ":warning-foo:"


def test_variant_non_default():
    render_result = render(Emoji("warning", variant="emoji"))
    assert render_result == "⚠" + "\ufe0f"
