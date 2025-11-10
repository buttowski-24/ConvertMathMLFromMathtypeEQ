import re
from pathlib import Path
from typing import Optional, Tuple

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

def uncomment_and_join(block: str) -> str:
    """Remove % prefixes and normalize whitespace."""
    s = re.sub(r"(?m)^\s*%+\s?", "", block)
    s = re.sub(r"[\r\n]+", " ", s)
    s = re.sub(r">\s+<", "><", s)
    s = re.sub(r"[ \t]{2,}", " ", s)
    return s.strip()

def repair_merged_tags(xml: str) -> str:
    """Fix merged tag patterns like <mostretchy='false'>."""
    xml = re.sub(r"<(mo)([a-zA-Z]+)(\s*[:=])", r"<\1 \2\3", xml)
    xml = re.sub(r"</(mo)([a-zA-Z]+)>", r"</\1>", xml)
    xml = re.sub(r"<(m(?:i|n|o|row|frac|text|style|under|over|sup|sub|annotation))([a-zA-Z]+)(\s*[:=])", r"<\1 \2\3", xml)
    xml = re.sub(r"</(m(?:i|n|o|row|frac|text|annotation))([a-zA-Z]+)>", r"</\1>", xml)
    return xml

def clean_mathml(mathml: str) -> str:
    mathml = re.sub(r"<\?xml[^>]*\?>", "", mathml)
    mathml = re.sub(r"<!--.*?-->", "", mathml, flags=re.DOTALL)
    mathml = re.sub(r"xmlns=['\"]http://www\.w3\.org/1998/Math/MathML['\"]", "", mathml)
    mathml = re.sub(r"<mathdisplay", "<math display", mathml, flags=re.IGNORECASE)
    mathml = re.sub(r">\s+<", "><", mathml)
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
    else:
        print("❌ No MathType data found in EPS (no <math> tag detected).")

    return mathml_block, None

# Example
# if __name__ == "__main__":
#     eps_file = r"D:\SathishS\MathType\eps_output\Eqn1.eps"  # change this path
#     mathml_block, _ = extract_mathtype_from_eps(eps_file)
#     if mathml_block:
#         print("Preview:\n", mathml_block[:400])
if __name__ == "__main__":
    root = Path(r"D:\SathishS\MathType\eps_output")  # <== change folder if needed

    # Set this to True if you want to include subfolders
    recursive = False

    eps_files = list(root.rglob("*.eps") if recursive else root.glob("*.eps"))

    if not eps_files:
        print("No EPS files found in folder.")
        raise SystemExit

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
