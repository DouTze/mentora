"""Self-made PDF fixtures for symbol and media evidence (R5). Run from backend/:

    .venv/bin/python evals/reading/pdf/make_fixtures.py

symbols.pdf — a paragraph with a bold vector w (Times-Bold), an italic scalar x with a superscript 2, and Symbol-font
             glyphs (← − η ∇) that the page draws but whose text layer is lost: their ToUnicode map sends them to
             private-use code points (U+F0xx), as in PDFs exported from Word; a second paragraph with no math; a
             heading-like short line.
figure.pdf  — an image, its caption ("Figure 1: …") right below, and a paragraph that refers to it.
The files are small and kept in the repository so the tests do not depend on PDF generation."""
from pathlib import Path

import pymupdf

HERE = Path(__file__).resolve().parent


# Symbol-font code and advance width (1/1000 em, from the Symbol AFM) of each glyph the fixture draws in that font
SYMBOL = {" ": (0x20, 250), "←": (0xAC, 987), "−": (0x2D, 549), "η": (0x68, 603), "∇": (0xD1, 713)}


def run(page, x, y, parts):
    for text, font, size, rise in parts:
        if font == "symb":
            # PyMuPDF encodes text as WinAnsi; the Latin-1 character with the Symbol code puts that code in the stream
            page.insert_text((x, y + rise), "".join(chr(SYMBOL[c][0]) for c in text), fontname=font, fontsize=size)
            x += sum(SYMBOL[c][1] for c in text) * size / 1000
        else:
            page.insert_text((x, y + rise), text, fontname=font, fontsize=size)
            x += pymupdf.get_text_length(text, fontname=font, fontsize=size)
    return x


def lose_symbol_text(doc, page):
    """Make the Symbol font draw with its own encoding and map its glyphs to private-use code points in the text
    layer, so the page shows ← − η ∇ while text extraction cannot tell what they are."""
    for xref, *_rest in page.get_fonts(full=True):
        if doc.xref_get_key(xref, "BaseFont")[1] != "/Symbol":
            continue
        doc.xref_set_key(xref, "Encoding", "null")
        chars = "".join(f"<{code:02X}> <{0x20 if ch == ' ' else 0xF000 + code:04X}>\n" for ch, (code, _) in SYMBOL.items())
        cmap = ("/CIDInit /ProcSet findresource begin\n12 dict begin\nbegincmap\n"
                "/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def\n"
                "/CMapName /Adobe-Identity-UCS def\n/CMapType 2 def\n"
                "1 begincodespacerange\n<00> <FF>\nendcodespacerange\n"
                f"{len(SYMBOL)} beginbfchar\n{chars}endbfchar\n"
                "endcmap\nCMapName currentdict /CMapResource defineresource pop\nend\nend\n")
        tu = doc.get_new_xref()
        doc.update_object(tu, "<<>>")
        doc.update_stream(tu, cmap.encode("ascii"))
        doc.xref_set_key(xref, "ToUnicode", f"{tu} 0 R")


def symbols() -> bytes:
    doc = pymupdf.open()
    page = doc.new_page(width=480, height=360)
    page.insert_text((40, 50), "Gradient descent", fontname="hebo", fontsize=14)
    run(page, 40, 90, [("The weight vector ", "tiro", 12, 0), ("w", "tibo", 12, 0), (" is updated as ", "tiro", 12, 0),
                       ("w", "tibo", 12, 0), (" ← ", "symb", 12, 0), ("w", "tibo", 12, 0), (" − ", "symb", 12, 0),
                       ("η∇", "symb", 12, 0), ("L", "tiit", 12, 0), (".", "tiro", 12, 0)])
    run(page, 40, 106, [("The scalar ", "tiro", 12, 0), ("x", "tiit", 12, 0), ("2", "tiro", 8, -4),
                        (" is the squared input.", "tiro", 12, 0)])
    page.insert_text((40, 160), "This paragraph explains the idea in words only, without any formula.", fontname="tiro", fontsize=12)
    lose_symbol_text(doc, page)
    return doc.tobytes()


def figure() -> bytes:
    doc = pymupdf.open()
    page = doc.new_page(width=480, height=420)
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 120, 60), False)
    pix.clear_with(200)
    page.insert_image(pymupdf.Rect(60, 40, 300, 160), pixmap=pix)
    page.insert_text((60, 180), "Figure 1: Training loss over epochs.", fontname="tiro", fontsize=11)
    page.insert_text((60, 230), "As the figure shows, the loss drops quickly at first and then levels off.",
                     fontname="tiro", fontsize=12)
    return doc.tobytes()


if __name__ == "__main__":
    (HERE / "symbols.pdf").write_bytes(symbols())
    (HERE / "figure.pdf").write_bytes(figure())
    print("written", sorted(p.name for p in HERE.glob("*.pdf")))
