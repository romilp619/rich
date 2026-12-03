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

    for text in (
        "",
        "request 3 failed in handler after 9ms",
        "plain\ntext",
        "already 💩",
        "time\uff1a9ms",
    ):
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


def test_replace_with_colon_still_runs_substitution():
    """A colon can still introduce an emoji code, so the pattern must run."""

    def fail_sub(repl, text):
        raise AssertionError(text)

    with pytest.raises(AssertionError, match="1:2"):
        _emoji_replace("ratio 1:2", _emoji_sub=fail_sub)


def test_replace_with_colon_keeps_non_emoji():
    for text in (
        "ratio 1:2",
        "http://example.com",
        ":",
        "::",
        ":not_an_emoji:",
        "end:",
    ):
        assert _emoji_replace(text) == text


def test_replace_with_colon_still_substitutes():
    assert _emoji_replace("hello :pile_of_poo:") == "hello 💩"
    assert _emoji_replace(":warning:", default_variant="emoji") == "⚠" + "\ufe0f"
    assert _emoji_replace(":warning:", default_variant="text") == "⚠" + "\ufe0e"
    assert _emoji_replace(":warning-emoji:") == "⚠" + "\ufe0f"
    assert _emoji_replace(":warning-text:") == "⚠" + "\ufe0e"


def _capture(text, **kwargs):
    console = Console(
        file=StringIO(),
        width=100,
        force_terminal=True,
        color_system="truecolor",
        highlight=False,
        legacy_windows=False,
        _environ={},
    )
    console.print(text, **kwargs)
    return console.file.getvalue()


def test_console_print_without_colon_matches_emoji_disabled():
    """Markup with no emoji code is unchanged when replacement is skipped."""
    line = (
        "[bold red]ERROR[/] request [cyan]3[/] failed in "
        "[i]handler[/i] after [b]9ms[/]"
    )
    assert _capture(line) == _capture(line, emoji=False)
    plain = "request 3 failed in handler after 9ms"
    assert _capture(plain, markup=False) == _capture(plain, markup=False, emoji=False)


def test_console_print_replaces_emoji_in_markup():
    rendered = _capture("[bold]ERROR[/] :pile_of_poo:")
    assert "ERROR" in rendered
    assert "💩" in rendered
    assert ":pile_of_poo:" not in rendered
    assert _capture("see :pile_of_poo:", markup=False) == "see 💩\n"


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
