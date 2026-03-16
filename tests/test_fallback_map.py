"""Tests for fallback_map.py — chain data integrity and merge utilities."""

from __future__ import annotations

import pytest

from django_locale_chain.fallback_map import DEFAULT_FALLBACKS, merge_fallbacks


# ---------------------------------------------------------------------------
# Chain data integrity
# ---------------------------------------------------------------------------


class TestDefaultFallbacksIntegrity:
    """Verify the canonical 75-entry fallback map is complete and valid."""

    def test_has_exactly_75_entries(self):
        assert len(DEFAULT_FALLBACKS) == 75

    def test_all_keys_are_strings(self):
        for key in DEFAULT_FALLBACKS:
            assert isinstance(key, str), f"Key {key!r} is not a string"

    def test_all_values_are_non_empty_lists_of_strings(self):
        for key, chain in DEFAULT_FALLBACKS.items():
            assert isinstance(chain, list), f"{key}: chain is not a list"
            assert len(chain) > 0, f"{key}: chain is empty"
            for item in chain:
                assert isinstance(item, str), (
                    f"{key}: chain item {item!r} is not a string"
                )

    def test_no_self_references(self):
        for key, chain in DEFAULT_FALLBACKS.items():
            assert key not in chain, (
                f"{key} appears in its own fallback chain: {chain}"
            )

    def test_no_duplicate_entries_in_any_chain(self):
        for key, chain in DEFAULT_FALLBACKS.items():
            assert len(chain) == len(set(chain)), (
                f"{key}: chain has duplicates: {chain}"
            )


# ---------------------------------------------------------------------------
# Language group presence
# ---------------------------------------------------------------------------


class TestLanguageGroupsPresent:
    """Every expected language group must be represented in the defaults."""

    def test_chinese_traditional_variants(self):
        trad = [k for k in DEFAULT_FALLBACKS if k.startswith("zh-Hant")]
        assert len(trad) == 3
        assert "zh-Hant-HK" in DEFAULT_FALLBACKS
        assert "zh-Hant-MO" in DEFAULT_FALLBACKS
        assert "zh-Hant-TW" in DEFAULT_FALLBACKS

    def test_chinese_simplified_variants(self):
        simp = [k for k in DEFAULT_FALLBACKS if k.startswith("zh-Hans")]
        assert len(simp) == 2
        assert "zh-Hans-SG" in DEFAULT_FALLBACKS
        assert "zh-Hans-MY" in DEFAULT_FALLBACKS

    def test_chinese_total_count(self):
        chinese = [k for k in DEFAULT_FALLBACKS if k.startswith("zh-")]
        assert len(chinese) == 5

    def test_portuguese_variants(self):
        portuguese = [k for k in DEFAULT_FALLBACKS if k.startswith("pt-")]
        assert len(portuguese) == 4
        assert "pt-BR" in DEFAULT_FALLBACKS
        assert "pt-PT" in DEFAULT_FALLBACKS
        assert "pt-AO" in DEFAULT_FALLBACKS
        assert "pt-MZ" in DEFAULT_FALLBACKS

    def test_spanish_variants(self):
        expected = [
            "es-419", "es-MX", "es-AR", "es-CO", "es-CL", "es-PE",
            "es-VE", "es-EC", "es-GT", "es-CU", "es-BO", "es-DO",
            "es-HN", "es-PY", "es-SV", "es-NI", "es-CR", "es-PA",
            "es-UY", "es-PR",
        ]
        spanish = [k for k in DEFAULT_FALLBACKS if k.startswith("es-")]
        assert len(spanish) == 20
        for loc in expected:
            assert loc in DEFAULT_FALLBACKS, f"Missing Spanish locale: {loc}"

    def test_french_variants(self):
        expected = [
            "fr-CA", "fr-BE", "fr-CH", "fr-LU", "fr-MC",
            "fr-SN", "fr-CI", "fr-ML", "fr-CM", "fr-MG", "fr-CD",
        ]
        french = [k for k in DEFAULT_FALLBACKS if k.startswith("fr-")]
        assert len(french) == 11
        for loc in expected:
            assert loc in DEFAULT_FALLBACKS, f"Missing French locale: {loc}"

    def test_german_variants(self):
        german = [k for k in DEFAULT_FALLBACKS if k.startswith("de-")]
        assert len(german) == 4
        for loc in ("de-AT", "de-CH", "de-LU", "de-LI"):
            assert loc in DEFAULT_FALLBACKS, f"Missing German locale: {loc}"

    def test_italian_variants(self):
        italian = [k for k in DEFAULT_FALLBACKS if k.startswith("it-")]
        assert len(italian) == 1
        assert "it-CH" in DEFAULT_FALLBACKS

    def test_dutch_variants(self):
        dutch = [k for k in DEFAULT_FALLBACKS if k.startswith("nl-")]
        assert len(dutch) == 1
        assert "nl-BE" in DEFAULT_FALLBACKS

    def test_english_variants(self):
        expected = [
            "en-GB", "en-AU", "en-NZ", "en-IN", "en-CA",
            "en-ZA", "en-IE", "en-SG",
        ]
        english = [k for k in DEFAULT_FALLBACKS if k.startswith("en-")]
        assert len(english) == 8
        for loc in expected:
            assert loc in DEFAULT_FALLBACKS, f"Missing English locale: {loc}"

    def test_arabic_variants(self):
        expected = [
            "ar-SA", "ar-EG", "ar-AE", "ar-MA", "ar-DZ", "ar-IQ",
            "ar-KW", "ar-QA", "ar-BH", "ar-OM", "ar-JO", "ar-LB",
            "ar-TN", "ar-LY", "ar-SD", "ar-YE",
        ]
        arabic = [k for k in DEFAULT_FALLBACKS if k.startswith("ar-")]
        assert len(arabic) == 16
        for loc in expected:
            assert loc in DEFAULT_FALLBACKS, f"Missing Arabic locale: {loc}"

    def test_norwegian_variants(self):
        assert "nb" in DEFAULT_FALLBACKS
        assert "nn" in DEFAULT_FALLBACKS

    def test_malay_variants(self):
        malay = [k for k in DEFAULT_FALLBACKS if k.startswith("ms-")]
        assert len(malay) == 3
        for loc in ("ms-MY", "ms-SG", "ms-BN"):
            assert loc in DEFAULT_FALLBACKS, f"Missing Malay locale: {loc}"


# ---------------------------------------------------------------------------
# Specific chain values
# ---------------------------------------------------------------------------


class TestSpecificChainValues:
    """Spot-check important chain orderings."""

    def test_pt_br_chain(self):
        assert DEFAULT_FALLBACKS["pt-BR"] == ["pt-PT", "pt"]

    def test_pt_pt_chain(self):
        assert DEFAULT_FALLBACKS["pt-PT"] == ["pt"]

    def test_pt_ao_chain(self):
        assert DEFAULT_FALLBACKS["pt-AO"] == ["pt-PT", "pt"]

    def test_pt_mz_chain(self):
        assert DEFAULT_FALLBACKS["pt-MZ"] == ["pt-PT", "pt"]

    def test_zh_hant_hk_chain(self):
        assert DEFAULT_FALLBACKS["zh-Hant-HK"] == ["zh-Hant-TW", "zh-Hant"]

    def test_zh_hant_mo_chain(self):
        assert DEFAULT_FALLBACKS["zh-Hant-MO"] == [
            "zh-Hant-HK", "zh-Hant-TW", "zh-Hant"
        ]

    def test_zh_hant_tw_chain(self):
        assert DEFAULT_FALLBACKS["zh-Hant-TW"] == ["zh-Hant"]

    def test_zh_hans_sg_chain(self):
        assert DEFAULT_FALLBACKS["zh-Hans-SG"] == ["zh-Hans"]

    def test_zh_hans_my_chain(self):
        assert DEFAULT_FALLBACKS["zh-Hans-MY"] == ["zh-Hans"]

    def test_en_gb_chain(self):
        assert DEFAULT_FALLBACKS["en-GB"] == ["en"]

    def test_en_au_chain(self):
        assert DEFAULT_FALLBACKS["en-AU"] == ["en-GB", "en"]

    def test_en_nz_chain(self):
        assert DEFAULT_FALLBACKS["en-NZ"] == ["en-AU", "en-GB", "en"]

    def test_en_in_chain(self):
        assert DEFAULT_FALLBACKS["en-IN"] == ["en-GB", "en"]

    def test_en_ca_chain(self):
        assert DEFAULT_FALLBACKS["en-CA"] == ["en"]

    def test_es_419_chain(self):
        assert DEFAULT_FALLBACKS["es-419"] == ["es"]

    def test_es_mx_chain(self):
        assert DEFAULT_FALLBACKS["es-MX"] == ["es-419", "es"]

    def test_fr_ca_chain(self):
        assert DEFAULT_FALLBACKS["fr-CA"] == ["fr"]

    def test_de_at_chain(self):
        assert DEFAULT_FALLBACKS["de-AT"] == ["de"]

    def test_it_ch_chain(self):
        assert DEFAULT_FALLBACKS["it-CH"] == ["it"]

    def test_nl_be_chain(self):
        assert DEFAULT_FALLBACKS["nl-BE"] == ["nl"]

    def test_ar_sa_chain(self):
        assert DEFAULT_FALLBACKS["ar-SA"] == ["ar"]

    def test_nb_chain(self):
        assert DEFAULT_FALLBACKS["nb"] == ["no"]

    def test_nn_chain(self):
        assert DEFAULT_FALLBACKS["nn"] == ["nb", "no"]

    def test_ms_my_chain(self):
        assert DEFAULT_FALLBACKS["ms-MY"] == ["ms"]


# ---------------------------------------------------------------------------
# merge_fallbacks()
# ---------------------------------------------------------------------------


class TestMergeFallbacks:
    """Tests for the merge_fallbacks() utility."""

    def test_no_args_returns_copy_of_defaults(self):
        result = merge_fallbacks()
        assert result == DEFAULT_FALLBACKS
        # Must be a new dict, not a reference
        assert result is not DEFAULT_FALLBACKS

    def test_override_replaces_existing_chain(self):
        result = merge_fallbacks(overrides={"pt-BR": ["pt"]})
        assert result["pt-BR"] == ["pt"]
        # Other chains unaffected
        assert result["en-GB"] == ["en"]

    def test_override_adds_new_chain(self):
        result = merge_fallbacks(overrides={"xx-YY": ["xx"]})
        assert result["xx-YY"] == ["xx"]
        assert len(result) == 76

    def test_override_preserves_unmodified_entries(self):
        result = merge_fallbacks(overrides={"pt-BR": ["custom"]})
        assert result["en-NZ"] == ["en-AU", "en-GB", "en"]
        assert result["nn"] == ["nb", "no"]

    def test_merge_defaults_false_returns_only_overrides(self):
        custom = {"a-A": ["a"], "b-B": ["b"]}
        result = merge_fallbacks(overrides=custom, merge_defaults=False)
        assert result == custom
        assert "pt-BR" not in result

    def test_merge_defaults_false_with_none_overrides(self):
        result = merge_fallbacks(overrides=None, merge_defaults=False)
        assert result == {}

    def test_does_not_mutate_defaults(self):
        original_len = len(DEFAULT_FALLBACKS)
        original_pt = list(DEFAULT_FALLBACKS["pt-BR"])
        merge_fallbacks(overrides={"pt-BR": ["custom"], "new-XX": ["new"]})
        assert len(DEFAULT_FALLBACKS) == original_len
        assert DEFAULT_FALLBACKS["pt-BR"] == original_pt

    def test_returns_deep_copies_of_chains(self):
        result = merge_fallbacks()
        result["pt-BR"].append("extra")
        assert "extra" not in DEFAULT_FALLBACKS["pt-BR"]

    def test_custom_base(self):
        base = {"a-A": ["a"]}
        result = merge_fallbacks(overrides={"b-B": ["b"]}, base=base)
        assert "a-A" in result
        assert "b-B" in result
        assert "pt-BR" not in result

    def test_custom_base_not_mutated(self):
        base = {"a-A": ["a"]}
        merge_fallbacks(overrides={"b-B": ["b"]}, base=base)
        assert "b-B" not in base

    def test_empty_overrides_returns_copy_of_defaults(self):
        result = merge_fallbacks(overrides={})
        assert result == DEFAULT_FALLBACKS
        assert result is not DEFAULT_FALLBACKS

    def test_none_overrides_returns_copy_of_defaults(self):
        result = merge_fallbacks(overrides=None)
        assert result == DEFAULT_FALLBACKS

    def test_multiple_overrides_all_applied(self):
        overrides = {
            "pt-BR": ["custom-pt"],
            "en-GB": ["custom-en"],
            "new-XX": ["new"],
        }
        result = merge_fallbacks(overrides=overrides)
        assert result["pt-BR"] == ["custom-pt"]
        assert result["en-GB"] == ["custom-en"]
        assert result["new-XX"] == ["new"]
        assert len(result) == 76  # 75 defaults + 1 new

    def test_merge_defaults_false_with_empty_overrides(self):
        result = merge_fallbacks(overrides={}, merge_defaults=False)
        assert result == {}

    def test_deep_copy_isolation_on_chain_values(self):
        """Modifying a returned chain must not affect subsequent calls."""
        result1 = merge_fallbacks()
        result1["pt-BR"].append("injected")
        result2 = merge_fallbacks()
        assert "injected" not in result2["pt-BR"]
