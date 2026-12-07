from MathmlCoversion import (
    extract_mathml_comment_block,
    repair_merged_tags,
    clean_mathml,
    extract_mathtype_from_eps,
)

# A tiny fake EPS: the MathML sits in % comment lines,
# and one tag is broken across two lines like MathType does.
SAMPLE_EPS = (
    "%MathType!MathML!Default!\n"
    "%<math><m\n"
    "%i>x</mi></math>\n"
    "%MathType@End\n"
)


def test_extracts_mathml_even_when_tag_is_broken_across_lines():
    result = extract_mathml_comment_block(SAMPLE_EPS)
    assert result == "<math><mi>x</mi></math>"


def test_returns_none_when_there_is_no_mathml():
    assert extract_mathml_comment_block("%!PS-Adobe\n%no math here") is None


def test_repairs_merged_tag():
    assert repair_merged_tags("<mostretchy='false'>+</mo>") == "<mo stretchy='false'>+</mo>"


def test_clean_mathml_removes_xml_declaration_and_extra_spaces():
    dirty = "<?xml version='1.0'?><math display='block'>  <mi>x</mi>  </math>"
    assert clean_mathml(dirty) == "<math display='block'><mi>x</mi></math>"


def test_full_file_run_writes_clean_output(tmp_path):
    eps = tmp_path / "Eqn1.eps"
    eps.write_text(SAMPLE_EPS, encoding="latin-1")

    extract_mathtype_from_eps(str(eps))

    output = tmp_path / "Eqn1.extracted.mathml.xml"
    assert output.read_text(encoding="utf-8") == "<math><mi>x</mi></math>"
