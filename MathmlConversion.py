import argparse
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Optional, Tuple

# --- Known MathML names, used so repairs never touch a valid tag --------------
MATHML_TAGS = {
    "math", "mi", "mn", "mo", "mtext", "mspace", "ms", "mglyph", "mrow",
    "mfrac", "msqrt", "mroot", "mstyle", "merror", "mpadded", "mphantom",
    "mfenced", "menclose", "msub", "msup", "msubsup", "munder", "mover",
    "munderover", "mmultiscripts", "mprescripts", "none", "mtable", "mtr",
    "mtd", "mlabeledtr", "maligngroup", "malignmark", "maction",
    "semantics", "annotation",
}
# Elements whose text content is meaningful, spaces inside them must stay.
TOKEN_TAGS = ("mtext", "mi", "mn", "mo", "ms")


def read_eps_text(path: Path) -> str:
    """Read EPS as raw text preserving 8-bit bytes."""
    return path.read_text(encoding="latin-1", errors="ignore")


def extract_mathml_comment_block(text: str) -> Optional[str]:
    """
    Extract MathML from EPS even when tags are broken across lines.
    """
    # Remove % prefixes
    cleaned = re.sub(r"(?m)^\s*%+\s?", "", text)

    # Remove all newlines (MathType breaks tags mid-word)
    cleaned = cleaned.replace("\r", "").replace("\n", "")

    # The MathML always appears between MathType!MathML and MathType@End
    m = re.search(r"MathType!MathML!.*?(<math.*?</math>).*?MathType@End", cleaned,
                  flags=re.IGNORECASE | re.DOTALL)
    if m:
        return m.group(1)

    # Fallback: any math block
    m2 = re.search(r"(<math.*?</math>)", cleaned, flags=re.IGNORECASE | re.DOTALL)
    if m2:
        return m2.group(1)

    return None


def _drop_gap_whitespace(xml: str) -> str:
    """
    Remove whitespace-only gaps between tags, but keep one space when the
    gap sits directly inside a token element like <mtext> </mtext>.
    """
    token_open = re.compile(r"<(?:%s)(?:\s[^>]*)?>$" % "|".join(TOKEN_TAGS), re.I)

    def repl(m: "re.Match[str]") -> str:
        tag = m.group(1)
        keep = token_open.match(tag) and not tag.endswith("/>")
        return tag + (" " if keep else "")

    return re.sub(r"(<[^>]+>)\s+(?=<)", repl, xml)


def uncomment_and_join(block: str) -> str:
    """Remove % prefixes and normalize whitespace."""
    s = re.sub(r"(?m)^\s*%+\s?", "", block)
    s = re.sub(r"[\r\n]+", " ", s)
    s = _drop_gap_whitespace(s)
    s = re.sub(r"[ \t]{2,}", " ", s)
    return s.strip()


def _split_merged(token: str) -> Optional[Tuple[str, str]]:
    """
    MathType strips every space from the markup, so a tag name and its first
    attribute arrive glued together: 'mostretchy' -> ('mo', 'stretchy'),
    'mtableequalrows' -> ('mtable', 'equalrows'). The longest known tag that
    the token starts with is the tag; the rest is the attribute name.
    """
    for i in range(len(token) - 1, 0, -1):
        if token[:i].lower() in MATHML_TAGS:
            return token[:i], token[i:]
    return None


def repair_merged_tags(xml: str) -> str:
    """
    Undo the glued-together tags and attributes MathType produces:
      <mostretchy='false'>                 -> <mo stretchy='false'>
      <mtableequalrows='true'equalcolumns='true'>
                                           -> <mtable equalrows='true' equalcolumns='true'>
    Valid tags (including </mover>) are never touched.
    """

    def fix_name(m: "re.Match[str]") -> str:
        token = m.group(1)
        if token.lower() in MATHML_TAGS:
            return m.group(0)
        parts = _split_merged(token)
        return f"<{parts[0]} {parts[1]}" if parts else m.group(0)

    def fix_start_tag(m: "re.Match[str]") -> str:
        tag = m.group(0)
        # tag name glued to its first attribute
        tag = re.sub(r"^<([A-Za-z]+)(?=\s*[:=])", fix_name, tag)
        # a finished quoted value glued to the next attribute name
        tag = re.sub(r"""(=\s*(?:'[^']*'|"[^"]*"))(?=[A-Za-z])""", r"\1 ", tag)
        return tag

    def fix_close(m: "re.Match[str]") -> str:
        token = m.group(1)
        if token.lower() in MATHML_TAGS:
            return m.group(0)  # a valid closing tag such as </mover>
        parts = _split_merged(token)
        return f"</{parts[0]}>" if parts else m.group(0)

    xml = re.sub(r"<[A-Za-z][^>]*>", fix_start_tag, xml)
    xml = re.sub(r"</([A-Za-z]+)>", fix_close, xml)
    return xml


def clean_mathml(mathml: str) -> str:
    mathml = re.sub(r"<\?xml[^>]*\?>", "", mathml)
    mathml = re.sub(r"<!--.*?-->", "", mathml, flags=re.DOTALL)
    mathml = re.sub(r"xmlns=['\"]http://www\.w3\.org/1998/Math/MathML['\"]", "", mathml)
    mathml = re.sub(r"<mathdisplay", "<math display", mathml, flags=re.IGNORECASE)
    mathml = re.sub(r"(<[A-Za-z][^>]*?)\s+(/?>)", r"\1\2", mathml)  # '<math >' -> '<math>'
    mathml = _drop_gap_whitespace(mathml)
    mathml = re.sub(r"\s{2,}", " ", mathml)
    return mathml.strip()


def build_combined(mathml: Optional[str]) -> Optional[str]:
    """Prepare clean MathML."""
    if not mathml:
        return None
    mathml_clean = uncomment_and_join(mathml)
    mathml_clean = repair_merged_tags(mathml_clean)
    mathml_clean = clean_mathml(mathml_clean)
    if not re.search(r"<math", mathml_clean, re.I):
        mathml_clean = f"<math>{mathml_clean}</math>"
    return mathml_clean


def is_well_formed(xml: str) -> Optional[str]:
    """Return None if the XML parses, otherwise the parser's error message."""
    try:
        ET.fromstring(xml)
        return None
    except ET.ParseError as e:
        return str(e)


def extract_mathtype_from_eps(eps_path: str) -> Tuple[Optional[str], None]:
    """Extracts and cleans MathML from an EPS file."""
    p = Path(eps_path)
    txt = read_eps_text(p)
    mathml_block = extract_mathml_comment_block(txt)
    combined = build_combined(mathml_block)

    if combined:
        out = p.with_suffix(".extracted.mathml.xml")
        out.write_text(combined, encoding="utf-8")
        print(f"✅ Saved clean MathML to: {out}")
        problem = is_well_formed(combined)
        if problem:
            print(f"⚠️  Output is not well-formed XML ({problem}). Check this file.")
    else:
        print("❌ No MathType data found in EPS (no <math> tag detected).")

    return mathml_block, None


def main(argv=None) -> int:
    """Convert every EPS file in a folder. Returns a process exit code."""
    parser = argparse.ArgumentParser(
        description="Extract clean MathML from MathType EPS files."
    )
    parser.add_argument("folder", help="folder containing the .eps files")
    parser.add_argument(
        "-r", "--recursive", action="store_true", help="include subfolders"
    )
    args = parser.parse_args(argv)

    root = Path(args.folder)
    if not root.is_dir():
        print(f"❌ Folder not found: {root}")
        return 2

    pattern = root.rglob("*.eps") if args.recursive else root.glob("*.eps")
    eps_files = sorted(pattern)
    if not eps_files:
        print("No EPS files found in folder.")
        return 1

    print(f"Found {len(eps_files)} EPS files. Processing...\n")

    success = 0
    failed = 0

    for eps_file in eps_files:
        print(f"→ {eps_file.name}")
        mathml_block, _ = extract_mathtype_from_eps(str(eps_file))
        if mathml_block:
            success += 1
        else:
            failed += 1

    print("\n===== Batch Complete =====")
    print(f"✅ Converted : {success}")
    print(f"❌ No MathML : {failed}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
