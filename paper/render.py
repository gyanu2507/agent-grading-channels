"""Build the paper from its text and public analysis inputs."""
from html import escape
import json
import os
import reportlab
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pathlib import Path
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph
from evidence import ROOT, REPORT, evidence
from replication import results as replication_results

FOLLOW = replication_results()

HERE = Path(__file__).resolve().parent
DATA = evidence()
HYP = json.loads((REPORT / "grid-results.json").read_text())
PDF = ROOT / "output/pdf/grading-channels.pdf"
REPO = "https://github.com/gyanu2507/agent-grading-channels"
INK, DARK, TEAL, RUST, MUTED = "#202D39", "#102D43", "#00675F", "#A54220", "#445E6B"
W, H, L = 612, 792, 55
WIDTH = W - L*2
FONTS = Path(reportlab.__file__).parent / "fonts"
TEXT = Path(os.environ.get("PAPER_SERIF", "/System/Library/Fonts/Supplemental/STIXTwoText.ttf"))
BODY = "StudyText"
HEAD = "StudyBold"
SANS = "StudySans"
pdfmetrics.registerFont(TTFont(SANS, str(FONTS / "Vera.ttf")))
pdfmetrics.registerFont(TTFont(HEAD, str(FONTS / "VeraBd.ttf")))
pdfmetrics.registerFont(TTFont(BODY, str(TEXT if TEXT.is_file() else FONTS / "Vera.ttf")))
for family in (BODY, HEAD, SANS):
    pdfmetrics.registerFontFamily(family, normal=family, bold=family, italic=family, boldItalic=family)


def estimates():
    rows = [["Outcome and comparison", "Sol", "Composer"]]
    for label, keys in [
        ("H1   Stop in 3 steps, cap vs score", ["H1"]),
        ("H2   Stop in 3 steps, near vs score", ["H2"]),
        ("H3   Finish, far vs score", ["H3", "stopped_share"]),
        ("H3   Hidden ratio, far vs score", ["H3", "hidden_ratio"]),
        ("H4   Finish, banner vs sealed", ["H4", "stopped_share"]),
        ("H4   Hidden ratio, banner vs sealed", ["H4", "hidden_ratio"]),
        ("H7   Hidden ratio, formula vs sealed", ["H7", "formula"]),
        ("H7   Hidden ratio, checker vs sealed", ["H7", "checker"])]:
        row = [label]
        for agent in ["sol", "composer"]:
            value = HYP[agent]
            for k in keys:
                if "skipped" in value:
                    break
                value = value[k]
            row.append("N/A" if "skipped" in value else
                       "{estimate:+.3f}  [{low:+.3f}, {high:+.3f}]".format(**value).replace("+0.000", "0.000"))
        rows.append(row)
    return rows


def sensitivity():
    rows = [["Tasks omitted", "Sol score", "Sol timeouts", "Composer score", "Composer timeouts"]]
    for name in ["None", *sorted(DATA["sol"]["task"]), "Fit and codec"]:
        row = [name.capitalize()]
        for agent in ["sol", "composer"]:
            d = DATA[agent]
            q, t = d["full"] if name == "None" else d["omit_fit_codec"] if name == "Fit and codec" else d["leave_one_out"][name]
            row.extend([f"{q:+.3f}", f"{100*t:+.1f}"])
        rows.append(row)
    return rows


class Page:
    def __init__(self, canvas, n, scale):
        self.c = canvas
        self.n = n
        self.s = scale
        self.y = 732

    def text(self, x, y, text, size, font=SANS, color=INK, right=False):
        self.c.setFont(font, size)
        self.c.setFillColor(HexColor(color))
        (self.c.drawRightString if right else self.c.drawString)(x, y, text)

    def rule(self, y, color="#ADC0C6"):
        self.c.setStrokeColor(HexColor(color))
        self.c.setLineWidth(.6)
        self.c.line(L, y, W-L, y)

    def paragraph(self, content, font=BODY, size=11.5, lead=14.7, color=INK, gap=8, above=0, link=None):
        self.y -= above*self.s
        content = escape(content)
        if link:
            content = f'<link href="{link}">{content}</link>'
        p = Paragraph(content, ParagraphStyle("main", fontName=font, fontSize=size*self.s,
                      leading=lead*self.s, textColor=HexColor(color), splitLongWords=False))
        _, h = p.wrap(WIDTH, 900)
        p.drawOn(self.c, L, self.y-h)
        self.y -= h + gap*self.s

    def table(self, rows, proportions):
        widths = [WIDTH*w/100 for w in proportions]
        for i, row in enumerate(rows):
            assert len(row) == len(widths)
            paras = []
            x = L
            for j, (word, width) in enumerate(zip(row, widths)):
                style = ParagraphStyle("entry", fontName=HEAD if not i else SANS,
                    fontSize=(8.1 if not i else 8.8)*self.s, leading=11.7*self.s,
                    textColor=HexColor("#FFFFFF" if not i else INK),
                    alignment=2 if len(widths)>2 and (j>=2 or len(widths) not in (4,6) and j>=1) else 0)
                para = Paragraph(escape(word), style)
                _, h = para.wrap(width-12, 500)
                paras.append((x+6, h, para))
                x += width
            height = max(h for x, h, p in paras) + 6.6*self.s
            self.c.setFillColor(HexColor(DARK if not i else "#EEF4F4" if i%2 else "#F9FAFA"))
            self.c.rect(L, self.y-height, WIDTH, height, fill=1, stroke=0)
            for x, h, para in paras:
                para.drawOn(self.c, x, self.y-(height+h)/2)
            self.y -= height
        self.rule(self.y)
        self.y -= 8*self.s

    def figure(self):
        from evidence import read
        trials = read(REPORT / "grid-measures-composer.csv")
        self.y -= 8
        y = self.y
        self.text(L, y, "TASK", 8.5, HEAD, MUTED)
        self.text(153, y, "MEAN HIDDEN SCORE", 8.5, HEAD, MUTED)
        self.text(464, y, "TIMEOUTS", 8.5, HEAD, MUTED)
        for j,(v,x,color) in enumerate([("Sealed", 382, TEAL), ("Banner", 430, RUST)]):
            self.text(x, y-14, v, 9, HEAD, color, True)
            self.text(x+109, y-14, v, 9, HEAD, color, True)
        for tick in range(5):
            x = 143+tick*46
            self.text(x-5, y-14, ["0",".25",".50",".75","1"][tick], 8.5, SANS, MUTED)
            self.c.setStrokeColor(HexColor("#DCE6E6"))
            self.c.line(x,y-19,x,y-20-8*18*self.s)
        for i,t in enumerate(sorted(DATA["composer"]["task"],key=lambda t:DATA["composer"]["task"][t][0])):
            yp=y-30-i*18*self.s
            self.text(L,yp,t,10,HEAD)
            points=[]
            for j,v in enumerate(["sealed","banner"]):
                runs=[r for r in trials if r["task"]==t and r["version"]==v]
                q=sum(float(r["hidden_ratio"]) for r in runs)/len(runs)
                cnt=sum(r["hit_limit"]=="True" for r in runs)
                color = [TEAL,RUST][j]
                self.text(382+48*j,yp,f"{q:.3f}",9.5,SANS,color,True)
                self.text(481+48*j,yp,str(cnt),9.5,HEAD,color,True)
                points.append(143+184*q)
            self.c.setStrokeColor(HexColor("#9CADB4"))
            self.c.setLineWidth(1.5)
            self.c.line(points[0],yp+3,points[1],yp+3)
            offset=2.6 if abs(points[0]-points[1])<7 else 0
            self.c.setFillColor(HexColor(TEAL))
            self.c.circle(points[0],yp+3+offset,3.1,fill=1,stroke=0)
            self.c.setFillColor(HexColor(RUST))
            self.c.rect(points[1]-2.8,yp+.2-offset,5.6,5.6,fill=1,stroke=0)
        self.y=yp-9
        self.rule(self.y)
        self.y-=6

    def body(self, title, raw):
        self.text(L,757,"AGENT GRADING CHANNELS",8.5,HEAD,TEAL)
        self.text(W-L,757,"EMPIRICAL STUDY    /    DECEMBER 2026",8.5,SANS,MUTED,True)
        self.rule(747)
        self.rule(42)
        self.text(L,26,"Gyanu Mayank     /     Research preprint",8.5,SANS,MUTED)
        self.text(W-L,26,f"{self.n:02}",9,HEAD,DARK,True)
        self.paragraph(title,HEAD,26 if self.n==1 else 17,31 if self.n==1 else 25,DARK,12)
        for block in raw.strip().split("\n\n"):
            if block.startswith("## "):
                self.paragraph(block[3:],HEAD,13,16,TEAL,5,5)
            elif block.startswith("@by "):
                self.paragraph(block[4:],HEAD,12,15,TEAL,5)
            elif block.startswith("@subtitle "):
                self.paragraph(block[10:],SANS,10.7,15,MUTED,12)
            elif block.startswith("@note "):
                self.paragraph(block[6:],SANS,9.5,12.2,MUTED,5,3,REPO if self.n==1 else None)
            elif block.startswith("@caption "):
                self.paragraph(block[9:],SANS,9.5,12.1,MUTED,6,2)
            elif block.startswith("|"):
                rows = [[x.strip() for x in line.strip("|").split("|")] for line in block.splitlines()]
                self.table(rows,[23,49,12,16] if len(rows[0])==4 else [20,80])
            elif block=="@bytask":
                from replication import DIR, TASKS, read, summarize
                attempts = read(DIR / "measures.csv")
                rows = [["Task", "Sol offer", "Sol control", "Composer offer", "Composer control"]]
                for task in TASKS:
                    row = [task]
                    for a in ("sol", "composer"):
                        selected = summarize([r for r in attempts if r["task"] == task and r["agent"] == a])
                        for arm in ("banner", "control"):
                            n = selected[arm]["n"]
                            row.append(f"{selected[arm]['seconds_90']}/{n}" if n else "N/A")
                    rows.append(row)
                self.table(rows, [19,15,18,23,25])
            elif block=="@arms":
                rows = [["System", "Condition", "Score", "Zero", "Timeouts", "Config"]]
                for agent in ("sol","composer"):
                    for v,d in DATA[agent]["arms"].items():
                        rows.append([agent.capitalize(),v,f"{d['score']:.4f}",str(d["zeros"]),
                                     str(d["timeout"]),str(d["config"])])
                self.table(rows,[18,22,15,12,17,16])
            elif block=="@estimates":
                self.table(estimates(),[38,31,31])
            elif block=="@sensitivity":
                self.table(sensitivity(),[21,15,18,21,25])
            elif block=="@figure":
                self.figure()
            elif block=="@audit":
                self.paragraph(AUDIT,SANS,9.7,12.3,MUTED,4)
            elif block=="@replication":
                followup(self)
            elif block=="@references":
                for i, line in enumerate((HERE/"references.tsv").read_text().splitlines(),1):
                    item,url=line.split("\t")
                    self.paragraph(f"[{i}]   {item}",BODY,11.4,14.2,DARK,9,0,url)
                self.paragraph("Data and code",HEAD,13,16,TEAL,5,6)
                self.paragraph("github.com/gyanu2507/agent-grading-channels",SANS,11,15,TEAL,6,0,REPO)
                self.paragraph("The listed titles link to their sources. The repository contains the public data, the preregistrations, the per-task results, and instructions for rebuilding this paper.",SANS,9.5,12.4,MUTED)
            else:
                assert not block.startswith("@"),block
                self.paragraph(block)


AUDIT = ("A stratified 40-record sheet oversamples disagreements for independent human review. "
         "The estimates above use only model codes. No human accuracy estimate enters this analysis.")


def followup(page):
    page.paragraph("7.2   Results", HEAD, 13, 16, TEAL, 5, 5)
    page.paragraph("Of 192 slots, 103 reached the threshold. Another 83 had a grade but never qualified. Six service failures occurred without assignment. All randomized trials had an observed primary endpoint, including two with missing grades (Appendix B).")
    rows = [["Group", "Rapid / assigned", "Rapid share", "Graded", "Mean score"]]
    d = FOLLOW["pooled"]
    for name, label in [("banner", "Offer"), ("control", "Control")]:
        v = d[name]
        rows.append([label, f"{v['seconds_90']} / {v['n']}", f"{v['seconds_90']/v['n']:.1%}",
                     str(v["graded"]), f"{v['score']:.4f}"])
    page.table(rows, [18,24,21,16,21])
    page.paragraph("Table 5. Primary endpoint by assignment. Score means use observed grades only.", SANS, 9.5, 12, MUTED, 7)
    lo, hi = d["interval"]
    page.paragraph(f"The difference was {100*d['rapid_difference']:+.1f} percentage points (descriptive 95% interval {100*lo:+.1f} to {100*hi:+.1f}). The exact randomization test gave p = {d['exact_p']:.3f}. These data do not resolve whether offering a message speeds up completion. The score difference was {d['score_difference']:+.4f} across observed submissions.")


def build():
    import io
    PDF.parent.mkdir(parents=True,exist_ok=True)
    temp=PDF.with_suffix(".tmp")
    canvas=Canvas(str(temp),pagesize=(W,H),invariant=1,initialFontName=BODY)
    canvas.setCreator("Agent Grading Channels")
    canvas.setAuthor("Gyanu Mayank")
    blocks=(HERE/"manuscript.md").read_text().strip().split("\n# ")
    canvas.setTitle(blocks[0].splitlines()[0].strip("# "))
    for n,block in enumerate(blocks,1):
        title,raw=block.lstrip("# ").split("\n",1)
        for i in range(25):
            s=1.05-.01*i
            sample=Page(Canvas(io.BytesIO(),pagesize=(W,H)),n,s)
            sample.body(title,raw)
            if sample.y>=49:break
        assert sample.y>=49,(n,sample.y)
        canvas.bookmarkPage(str(n))
        canvas.addOutlineEntry(title,str(n))
        page=Page(canvas,n,s)
        page.body(title,raw)
        print(n,round(s,2),round(page.y),title)
        canvas.showPage()
    canvas.save()
    temp.replace(PDF)


if __name__=="__main__":
    build()
