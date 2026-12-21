"""Synthetic PowerPoint and Excel files built by hand (zip + XML), so tests need no extra package and no real document."""
import io
import zipfile

REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
NS = ('xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
      'xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006"')


def _para(text):
    return f"<a:p><a:r><a:t>{text}</a:t></a:r></a:p>"


def _rels(items):
    body = "".join(f'<Relationship Id="{i}" Type="{REL}{kind}" Target="{target}"/>' for i, kind, target in items)
    return f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{body}</Relationships>'


def _zip(parts):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, data in parts.items():
            z.writestr(name, data)
    return buf.getvalue()


def _cache(values):
    return "<c:numCache>" + "".join(f'<c:pt idx="{i}"><c:v>{v}</c:v></c:pt>' for i, v in enumerate(values)) + "</c:numCache>"


def pptx(slides, order=None):
    """slides = [{text: [str], table: [[str]], notes: [str], chart: (title, series, xs, ys), picture: (alt, png bytes),
    diagram: [str], twice: str (text held in both halves of an alternate-content block)}].
    order = the slide file numbers (1-based) in presentation order; default is file order."""
    parts, order = {}, order or list(range(1, len(slides) + 1))
    for i, s in enumerate(slides, 1):
        shapes = "".join(f"<p:sp><p:txBody>{_para(t)}</p:txBody></p:sp>" for t in s.get("text", []))
        rels = []
        if s.get("table"):
            rows = "".join("<a:tr>" + "".join(f"<a:tc><a:txBody>{_para(c)}</a:txBody></a:tc>" for c in r) + "</a:tr>"
                           for r in s["table"])
            shapes += f"<p:graphicFrame><a:graphic><a:graphicData><a:tbl>{rows}</a:tbl></a:graphicData></a:graphic></p:graphicFrame>"
        if s.get("twice"):
            sp = f"<p:sp><p:txBody>{_para(s['twice'])}</p:txBody></p:sp>"
            shapes += f"<mc:AlternateContent><mc:Choice>{sp}</mc:Choice><mc:Fallback>{sp}</mc:Fallback></mc:AlternateContent>"
        if s.get("picture"):
            alt, blob = s["picture"]
            shapes += (f'<p:pic><p:nvPicPr><p:cNvPr id="9" name="Picture" descr="{alt}"/></p:nvPicPr>'
                       '<p:blipFill><a:blip r:embed="rIdPic"/></p:blipFill></p:pic>')
            parts[f"ppt/media/image{i}.png"] = blob
            rels.append(("rIdPic", "image", f"../media/image{i}.png"))
        if s.get("notes"):
            parts[f"ppt/notesSlides/notesSlide{i}.xml"] = (
                f"<p:notes {NS}><p:cSld><p:spTree>"
                f'<p:sp><p:nvSpPr><p:nvPr><p:ph type="sldNum"/></p:nvPr></p:nvSpPr><p:txBody>{_para("7")}</p:txBody></p:sp>'
                f'<p:sp><p:nvSpPr><p:nvPr><p:ph type="body" idx="1"/></p:nvPr></p:nvSpPr>'
                f'<p:txBody>{"".join(_para(t) for t in s["notes"])}</p:txBody></p:sp></p:spTree></p:cSld></p:notes>')
            rels.append(("rIdNotes", "notesSlide", f"../notesSlides/notesSlide{i}.xml"))
        if s.get("chart"):
            title, series, xs, ys = s["chart"]
            parts[f"ppt/charts/chart{i}.xml"] = (
                f"<c:chartSpace {NS}><c:chart><c:title><c:tx><c:rich>{_para(title)}</c:rich></c:tx></c:title><c:plotArea>"
                f'<c:barChart><c:ser><c:tx><c:strRef><c:strCache><c:pt idx="0"><c:v>{series}</c:v></c:pt></c:strCache></c:strRef></c:tx>'
                f"<c:cat><c:numRef>{_cache(xs)}</c:numRef></c:cat><c:val><c:numRef>{_cache(ys)}</c:numRef></c:val>"
                "</c:ser></c:barChart></c:plotArea></c:chart></c:chartSpace>")
            rels.append(("rIdChart", "chart", f"../charts/chart{i}.xml"))
        if s.get("diagram"):
            nodes = "".join(f"<dgm:pt><dgm:t>{_para(t)}</dgm:t></dgm:pt>" for t in s["diagram"])
            parts[f"ppt/diagrams/data{i}.xml"] = (
                f'<dgm:dataModel xmlns:dgm="http://schemas.openxmlformats.org/drawingml/2006/diagram" {NS}>'
                f"<dgm:ptLst>{nodes}</dgm:ptLst></dgm:dataModel>")
            rels.append(("rIdDiagram", "diagramData", f"../diagrams/data{i}.xml"))
        parts[f"ppt/slides/slide{i}.xml"] = f"<p:sld {NS}><p:cSld><p:spTree>{shapes}</p:spTree></p:cSld></p:sld>"
        if rels:
            parts[f"ppt/slides/_rels/slide{i}.xml.rels"] = _rels(rels)
    ids = "".join(f'<p:sldId id="{255 + n}" r:id="rId{n}"/>' for n in order)
    parts["ppt/presentation.xml"] = f"<p:presentation {NS}><p:sldIdLst>{ids}</p:sldIdLst></p:presentation>"
    parts["ppt/_rels/presentation.xml.rels"] = _rels([(f"rId{n}", "slide", f"slides/slide{n}.xml") for n in order])
    return _zip(parts)


def _ref(col, row):
    return "ABCDEFGHIJ"[col] + str(row)


def xlsx(sheets):
    """sheets = {name: rows}. A cell is a str (shared string), a number, ("date", serial) shown with a date style,
    ("custom", serial) shown with a custom date style, ("formula", "A1*2") with no calculated value, or None (empty)."""
    shared, parts, listed, rels = [], {}, "", []
    for n, (name, rows) in enumerate(sheets.items(), 1):
        body = ""
        for r, row in enumerate(rows, 1):
            cells = ""
            for c, cell in enumerate(row):
                ref = _ref(c, r)
                if cell is None:
                    continue
                if isinstance(cell, str):
                    shared.append(cell)
                    cells += f'<c r="{ref}" t="s"><v>{len(shared) - 1}</v></c>'
                elif isinstance(cell, tuple) and cell[0] in ("date", "custom"):
                    cells += f'<c r="{ref}" s="{1 if cell[0] == "date" else 2}"><v>{cell[1]}</v></c>'
                elif isinstance(cell, tuple):
                    cells += f'<c r="{ref}"><f>{cell[1]}</f></c>'
                else:
                    cells += f'<c r="{ref}"><v>{cell}</v></c>'
            body += f'<row r="{r}">{cells}</row>'
        parts[f"xl/worksheets/sheet{n}.xml"] = (
            f'<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>{body}</sheetData></worksheet>')
        listed += f'<sheet name="{name}" sheetId="{n}" r:id="rId{n}"/>'
        rels.append((f"rId{n}", "worksheet", f"worksheets/sheet{n}.xml"))
    main = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    parts["xl/workbook.xml"] = f'<workbook {main} xmlns:r="{REL[:-1]}"><sheets>{listed}</sheets></workbook>'
    parts["xl/_rels/workbook.xml.rels"] = _rels(rels)
    parts["xl/sharedStrings.xml"] = f"<sst {main}>" + "".join(f"<si><t>{s}</t></si>" for s in shared) + "</sst>"
    parts["xl/styles.xml"] = (f'<styleSheet {main}><numFmts count="1"><numFmt numFmtId="164" formatCode="dd\\-mmm\\-yy"/></numFmts>'
                              '<cellXfs count="3"><xf numFmtId="0"/><xf numFmtId="14"/><xf numFmtId="164"/></cellXfs></styleSheet>')
    return _zip(parts)
