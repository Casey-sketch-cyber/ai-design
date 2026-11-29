from dielinediff.methods.v3_step2_prompt import K1_TERMS, step2_k1_negative_settings


def test_match_words_case_insensitively_without_matching_substrings():
    brief = {"front_prompt": "A BORDER around a cardamom cluster",
             "side_prompt": "Collage and inSet Picture", "top_prompt": "rectangles"}
    settings = {"negative_additions": ", ".join(K1_TERMS), "style": "flat illustration"}
    adjusted, removed = step2_k1_negative_settings(brief, settings)
    assert removed == ("border", "inset picture", "collage")
    assert adjusted == {**settings, "negative_additions": ", ".join(t for t in K1_TERMS if t not in removed)}
    assert settings["negative_additions"] == ", ".join(K1_TERMS)


def test_no_matches_preserve_the_original_settings_object():
    brief = {"front_prompt": "mountains", "side_prompt": "a woven sky", "top_prompt": "leaf"}
    settings = {"negative_additions": ", ".join(K1_TERMS)}
    assert step2_k1_negative_settings(brief, settings) == (settings, ())
    assert step2_k1_negative_settings(brief, settings)[0] is settings
