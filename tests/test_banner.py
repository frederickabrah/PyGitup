from pygitup import __version__
from pygitup.utils import banner


def test_deprecated_banners_are_excluded_from_rotation():
    assert banner.LEGACY_BANNERS
    assert all(
        not any(marker in item for marker in banner.DEPRECATED_MARKERS)
        for item in banner.ACTIVE_BANNERS
    )
    assert len(banner.ACTIVE_BANNERS) == len(banner.BANNERS) - len(banner.LEGACY_BANNERS)


def test_new_banners_use_the_current_version():
    versioned = [item for item in banner.ACTIVE_BANNERS if __version__ in item]
    assert len(versioned) >= 4


def test_show_banner_is_deterministic_with_index(capsys):
    banner.show_banner(index=0, clear=False)
    first = capsys.readouterr().out
    banner.show_banner(index=0, clear=False)
    second = capsys.readouterr().out
    assert first == second
    assert "Agent Ready" in first
