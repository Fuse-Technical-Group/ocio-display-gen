#!/usr/bin/env python3
"""Tests for reference-space derivation from OCIO interchange roles."""

import colour
import numpy as np
import pytest

import ocio_display_gen._core as OCIODisplayGen
import PyOpenColorIO as OCIO
from conftest import (
    ACES2_STUDIO_CONFIG_URI,
    DISPLAY_PRIMARIES,
    DISPLAY_WHITEPOINT,
    STUDIO_CONFIG_URI,
    make_characterization,
)
from ocio_display_gen._core import (
    D65_WHITE_XY,
    DISPLAY_REFERENCE,
    KNOWN_DISPLAY_REFERENCES,
    create_base_ocio_config,
    create_display_xyz_to_native_matrix,
    derive_reference_spaces,
    validate_display_reference,
)

ACES2_DISPLAY_REFERENCE = "CIE XYZ-D65 - Display-referred"


def test_studio_config_roles_resolve() -> None:
    config = OCIO.Config.CreateFromFile(STUDIO_CONFIG_URI)
    assert derive_reference_spaces(config) == ("ACES2065-1", "CIE-XYZ-D65")


def test_aces2_studio_config_roles_resolve() -> None:
    config = OCIO.Config.CreateFromFile(ACES2_STUDIO_CONFIG_URI)
    assert derive_reference_spaces(config) == (
        "ACES2065-1",
        ACES2_DISPLAY_REFERENCE,
    )


def test_create_base_ocio_config_selects_aces2_studio() -> None:
    config = create_base_ocio_config(
        {
            "ocio": {
                "base_config": {
                    "type": "studio",
                    "config_version": "v4.0.0",
                    "aces_version": "v2.0",
                    "ocio_version": "v2.5",
                }
            }
        }
    )
    assert (config.getMajorVersion(), config.getMinorVersion()) == (2, 5)
    assert derive_reference_spaces(config) == (
        "ACES2065-1",
        ACES2_DISPLAY_REFERENCE,
    )


def test_both_studio_display_reference_names_known() -> None:
    # The 1.3 and 2.0 studio configs name the same space differently.
    assert DISPLAY_REFERENCE in KNOWN_DISPLAY_REFERENCES
    assert ACES2_DISPLAY_REFERENCE in KNOWN_DISPLAY_REFERENCES


@pytest.mark.parametrize("name", KNOWN_DISPLAY_REFERENCES)
def test_known_display_references_accepted(name: str) -> None:
    validate_display_reference(name)


def test_unknown_display_reference_fails_loud() -> None:
    with pytest.raises(ValueError, match="Rec709"):
        validate_display_reference("Rec709")


def test_missing_interchange_roles_raise() -> None:
    config = OCIO.Config()
    with pytest.raises(ValueError, match="aces_interchange"):
        derive_reference_spaces(config)


def test_matrix_matches_colour_science_xyz_to_native() -> None:
    matrix_4x4 = create_display_xyz_to_native_matrix(make_characterization())

    display_cs = colour.RGB_Colourspace(
        "Display", DISPLAY_PRIMARIES, np.array(DISPLAY_WHITEPOINT), "Display White"
    )
    display_cs.use_derived_transformation_matrices()
    cat = colour.adaptation.matrix_chromatic_adaptation_VonKries(
        colour.xy_to_XYZ(np.array(D65_WHITE_XY)),
        colour.xy_to_XYZ(np.array(DISPLAY_WHITEPOINT)),
        transform="CAT02",
    )
    expected = display_cs.matrix_XYZ_to_RGB @ cat

    assert matrix_4x4.shape == (4, 4)
    assert np.allclose(matrix_4x4[:3, :3], expected, atol=1e-10)
    assert np.allclose(matrix_4x4[3], [0.0, 0.0, 0.0, 1.0])
    assert np.allclose(matrix_4x4[:3, 3], [0.0, 0.0, 0.0])


def test_no_scene_referred_hardcode_remains() -> None:
    # The scene-referred matrix path (ACEScg/AP1 hardcode, then the
    # RGB-to-RGB helper) is gone: the module derives from XYZ only.
    assert not hasattr(OCIODisplayGen, "get_reference_space_primaries")
    assert not hasattr(OCIODisplayGen, "create_reference_to_display_matrix")

    # The generated matrix is the XYZ-based computation — not an
    # RGB-to-RGB matrix from any scene reference space.
    matrix_4x4 = create_display_xyz_to_native_matrix(make_characterization())
    display_cs = colour.RGB_Colourspace(
        "Display", DISPLAY_PRIMARIES, np.array(DISPLAY_WHITEPOINT), "Display White"
    )
    display_cs.use_derived_transformation_matrices()
    for scene_space in ("ACEScg", "ACES2065-1"):
        rgb_to_rgb = colour.matrix_RGB_to_RGB(
            colour.RGB_COLOURSPACES[scene_space], display_cs
        )
        assert not np.allclose(matrix_4x4[:3, :3], rgb_to_rgb, atol=1e-3)
