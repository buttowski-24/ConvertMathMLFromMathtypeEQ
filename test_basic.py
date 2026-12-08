from MathmlConversion import (
    extract_mathml_comment_block,
    repair_merged_tags,
    clean_mathml,
    build_combined,
    is_well_formed,
    extract_mathtype_from_eps,
    main,
)

# A tiny fake EPS: the MathML sits in % comment lines,
# and one tag is broken across two lines like MathType does.
SAMPLE_EPS = (
    "%MathType!MathML!Default!\n"
    "%<math><m\n"
    "%i>x</mi></math>\n"
    "%MathType@End\n"
)


def make_eps(mathml_lines):
    body = "".join(f"%{line}\n" for line in mathml_lines)
    return "%MathType!MathML!Default!\n" + body + "%MathType@End\n"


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


# --- New tests for the bugs found ---------------------------------------------

def test_valid_closing_mover_tag_is_not_corrupted():
    xml = "<math><mover accent='true'><mi>x</mi><mo>^</mo></mover></math>"
    assert repair_merged_tags(xml) == xml
    assert is_well_formed(build_combined(xml)) is None


def test_space_inside_mtext_is_kept():
    xml = "<math><mi>a</mi><mtext> </mtext><mi>b</mi></math>"
    assert build_combined(xml) == xml


def test_merged_tag_and_attribute_with_longer_tag_name():
    assert repair_merged_tags("<moveraccent='true'>") == "<mover accent='true'>"


def test_output_is_well_formed_for_a_typical_equation():
    eps = make_eps([
        "<math display='block'><mrow><mi>x</mi><mo>=</mo>",
        "<mfrac><mrow><mo>-</mo><mi>b</mi></mrow><mn>2</mn></mfrac></mrow></math>",
    ])
    block = extract_mathml_comment_block(eps)
    assert is_well_formed(build_combined(block)) is None


# --- Tests built from real MathType EPS output --------------------------------
# MathType wraps the comment at ~51 characters (mid-token) and strips every
# space from the markup, so tags and attributes arrive glued together.

REAL_MTABLE_EPS = (
    "%MathType!MathML!1!1!+-\n"
    "%<?xmlversion=\"1.0\"?><!--MathType@Translator@5@5@Ma\n"
    "%thML2(Clipboard).tdl@MathML2.0(Clipboard)@--><math\n"
    "%display='block'xmlns='http://www.w3.org/1998/Math/\n"
    "%MathML'><mrow><mtableequalrows='true'equalcolumns=\n"
    "%'true'><mtr><mtd><mrow><mi>R</mi><mo>=</mo><mi>S</\n"
    "%mi><mostretchy='false'>(</mo><mi>x</mi><mi>y</mi><\n"
    "%mostretchy='false'>)</mo></mrow></mtd></mtr></mtable\n"
    "%></mrow></math><!--MathType@End@5@5@-->!\n"
)

REAL_FRACTION_EPS = (
    "%MathType!MathML!1!1!+-\n"
    "%<?xmlversion=\"1.0\"?><!--MathType@Translator@5@5@Ma\n"
    "%thML2(Clipboard).tdl@MathML2.0(Clipboard)@--><math\n"
    "%xmlns='http://www.w3.org/1998/Math/MathML'><mrow><\n"
    "%msub><mi>r</mi><mrow><mi>x</mi><mi>y</mi></mrow></\n"
    "%msub><mo>=</mo><mfrac><mrow><mi>&#x03A3;</mi><mfen\n"
    "%ced><mrow><mi>x</mi><mi>y</mi></mrow></mfenced></m\n"
    "%row></mfrac></mrow></math><!--MathType@End@5@5@-->!\n"
)


def test_real_mtable_glued_tag_and_attributes_are_repaired():
    out = build_combined(extract_mathml_comment_block(REAL_MTABLE_EPS))
    assert is_well_formed(out) is None
    assert "<mtable equalrows='true' equalcolumns='true'>" in out
    assert out.count("<mo stretchy='false'>") == 2
    assert out.startswith("<math display='block'>")


def test_real_equation_wrapped_mid_tag_is_joined_correctly():
    out = build_combined(extract_mathml_comment_block(REAL_FRACTION_EPS))
    assert is_well_formed(out) is None
    assert "<mfenced>" in out and "</mfenced>" in out
    assert out.startswith("<math>")  # xmlns removed, no stray space


def test_glued_attribute_after_quoted_value_gets_a_space():
    assert repair_merged_tags("<mtableequalrows='true'equalcolumns='true'>") == \
        "<mtable equalrows='true' equalcolumns='true'>"


REAL_MFENCED_EPS = (
    "%MathType!MathML!1!1!+-\n"
    "%<?xmlversion=\"1.0\"?><!--MathType@Translator@5@5@Ma\n"
    "%thML2(Clipboard).tdl@MathML2.0(Clipboard)@--><math\n"
    "%xmlns='http://www.w3.org/1998/Math/MathML'><mrow><\n"
    "%mi>x</mi><mfencedclose=\"]\"ope\n"
    "%n=\"[\"><mi>p</mi></mfenced></mrow></math><!--MathType@End@5@5@-->!\n"
)

REAL_MOVER_EPS = (
    "%MathType!MathML!1!1!+-\n"
    "%<?xmlversion=\"1.0\"?><!--MathType@Translator@5@5@Ma\n"
    "%thML2(Clipboard).tdl@MathML2.0(Clipboard)@--><math\n"
    "%xmlns='http://www.w3.org/1998/Math/MathML'><mrow><\n"
    "%moveraccent='true'><mi>p</\n"
    "%mi><mo>&#x00AF;</mo></mover></mrow></math><!--MathType@End@5@5@-->!\n"
)


def test_real_mfenced_with_double_quoted_attributes():
    out = build_combined(extract_mathml_comment_block(REAL_MFENCED_EPS))
    assert is_well_formed(out) is None
    assert '<mfenced close="]" open="[">' in out


def test_real_mover_glued_to_accent_attribute():
    out = build_combined(extract_mathml_comment_block(REAL_MOVER_EPS))
    assert is_well_formed(out) is None
    assert "<mover accent='true'>" in out
    assert "</mover>" in out  # closing tag untouched


# --- Command-line behaviour ---------------------------------------------------

def test_cli_converts_folder_and_reports_counts(tmp_path, capsys):
    (tmp_path / "Eqn1.eps").write_text(SAMPLE_EPS, encoding="latin-1")
    (tmp_path / "Plain.eps").write_text("%!PS-Adobe\n%no math", encoding="latin-1")

    assert main([str(tmp_path)]) == 0

    assert (tmp_path / "Eqn1.extracted.mathml.xml").exists()
    out = capsys.readouterr().out
    assert "Converted : 1" in out
    assert "No MathML : 1" in out


def test_cli_skips_subfolders_unless_recursive(tmp_path):
    sub = tmp_path / "chapter1"
    sub.mkdir()
    (sub / "Eqn1.eps").write_text(SAMPLE_EPS, encoding="latin-1")

    assert main([str(tmp_path)]) == 1  # nothing in the top folder
    assert not (sub / "Eqn1.extracted.mathml.xml").exists()

    assert main([str(tmp_path), "--recursive"]) == 0
    assert (sub / "Eqn1.extracted.mathml.xml").exists()


def test_cli_reports_missing_folder(tmp_path):
    assert main([str(tmp_path / "does_not_exist")]) == 2
