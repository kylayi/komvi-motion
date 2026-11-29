"""Membangun report/laporan.pdf dari report/laporan.md (pandoc -> HTML -> Chromium/Playwright)."""
import csv
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def metrics_rows():
    out = []
    for r in csv.DictReader(open(os.path.join(ROOT, "results", "metrics.csv"))):
        f = lambda k, d=3: f"{float(r[k]):.{d}f}".replace(".", ",")  # noqa: E731
        out.append(f"| {r['video'].split('_')[0]} | {r['detector']} | {r['tracker']} | {f('precision')} | "
                   f"{f('recall')} | {f('f1')} | {f('position_error', 1)} | {f('track_recall', 2)} | "
                   f"{r['id_switches']} | {r['n_track_ids']} | {f('speed_error', 0)} | {f('fps', 0)} |")
    return "\n".join(out)


def main():
    md = open(os.path.join(HERE, "laporan.md"), encoding="utf-8").read()
    md = md.replace("$METRICS_ROWS$", metrics_rows())
    tmp_md = os.path.join(HERE, "_build.md")
    html = os.path.join(HERE, "_build.html")
    open(tmp_md, "w", encoding="utf-8").write(md)
    subprocess.run(["pandoc", tmp_md, "-s", "--mathml", "--embed-resources", "--resource-path", HERE,
                    "--css", os.path.join(HERE, "style.css"), "-o", html], check=True, cwd=HERE)
    js = f"""
const {{chromium}} = require('playwright');
(async () => {{
  const b = await chromium.launch(); const p = await b.newPage();
  await p.goto('file://{html}', {{waitUntil: 'networkidle'}});
  await p.pdf({{path: '{os.path.join(HERE, "laporan.pdf")}', format: 'A4', printBackground: true,
    displayHeaderFooter: true, headerTemplate: '<span></span>',
    footerTemplate: '<div style="font-family:Liberation Serif,serif;font-size:10px;width:100%;text-align:center"><span class=pageNumber></span></div>',
    margin: {{top: '22mm', bottom: '20mm', left: '25mm', right: '22mm'}}}});
  await b.close();
}})();"""
    subprocess.run(["node", "-e", js], check=True)
    os.remove(tmp_md)
    os.remove(html)
    print("->", os.path.join(HERE, "laporan.pdf"))


if __name__ == "__main__":
    main()
