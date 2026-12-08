# ConvertMathMLFromMathtypeEQ

# ConvertMathMLFromMathtypeEQ

[![CI](https://github.com/buttowski-24/ConvertMathMLFromMathtypeEQ/actions/workflows/ci.yml/badge.svg)](https://github.com/buttowski-24/ConvertMathMLFromMathtypeEQ/actions/workflows/ci.yml)

A Python tool that pulls MathML out of EPS equation files exported by MathType and saves it as clean, valid XML.

## Why it exists

MathType embeds each equation's MathML inside the EPS file as PostScript comments. That text can't be used as it is:

- It is hard-wrapped at about 51 characters, cutting tags in the middle (`<m` / `i>`).
- MathType strips every space from the markup, so tags and attributes arrive glued together: `<mtable equalrows='true' equalcolumns='true'>` becomes `<mtableequalrows='true'equalcolumns='true'>`.
- It carries an XML declaration, translator comments, and a namespace that need removing.

The tool joins the wrapped lines, repairs the glued tags and attributes, strips the extras, and writes one `.extracted.mathml.xml` file next to each EPS.

## Usage

```
python MathmlConversion.py
```

Set the folder to process in the `__main__` block at the bottom of the script (`root = Path(...)`), and set `recursive = True` to include subfolders. For a single file:

```python
from MathmlConversion import extract_mathtype_from_eps

extract_mathtype_from_eps("Eqn1.eps")   # writes Eqn1.extracted.mathml.xml
```

After each file the tool checks that the output is well-formed XML and prints a warning if it isn't. A batch run ends with a count of converted files and files with no MathML.

## What the repair handles

- Tag names glued to their first attribute (`<mostretchy=...>`, `<moveraccent=...>`)
- Attributes glued together after a quoted value (`'true'equalcolumns=`)
- Single- and double-quoted attributes (`<mfenced close="]" open="[">`)
- Valid closing tags such as `</mover>` are never altered
- Spaces inside `<mtext>` are kept

## Tests

```
pip install pytest flake8
flake8 . --select=E9,F63,F7,F82 --show-source
pytest
```

The test suite includes real MathType EPS samples (nested tables, fractions, fences, accents). Every push runs flake8 and pytest on GitHub Actions.

## Known limits

- If an attribute value contained a space (for example `columnalign='center left'`), MathType removes it and it can't be restored reliably.
- Tag repair relies on a list of standard MathML element names. An unusual element is left as it is, and the well-formed check warns if the result is invalid.
