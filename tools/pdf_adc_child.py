"""The child process that reads an aerodrome chart (ADC) on ONE owned copy (SOG-0932, 1 January 2027): what the child of the approach charts reads (`pdf_iac_child.py`: the graticule labels of its plan, `iac_graticule.read`) and,
for the same page, the runways that its plan draws (`vac_plan_facts.read_adc_page`: the pavement as a mid grey flat, the number printed over each end, the graphic scale and the north arrow when there are some).
Launched by `tools/pdf_guard.py` only (`python -I`, an empty temporary folder, a cleaned environment, time and memory bounded by its parent), never by a page and never on a path that comes from a page. The same two
forms as `pdf_iac_child.py`, each writing ONE JSON file. The text of a page is the JSON of the child of the approach charts with a key `plan` added when at least one runway was read; the plans have their own budget of
time, and a page whose plan cannot be read keeps its graticule. The answer is an UNTRUSTED input: the parent revalidates it field by field (`tools/aero_chart_local.py`). It opens no network and no file other than the PDF and its output."""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pdf_iac_child as C  # noqa: E402

PLAN_SECONDS = 20.0      # the plans of the pages of ONE PDF take this long at most (the child has pdf_guard.TIMEOUT for all of them)
PLAN_CHARS = 4000        # the facts of one plan (vac_plan_facts: at most MAX_AXES axes of two ends)
READ_ONE = C.read_one


def read_one(PdfReader, path, max_chars):
    total, texts = READ_ONE(PdfReader, path, max_chars)
    if str(HERE / 'report-vfr') not in sys.path:
        sys.path.insert(0, str(HERE / 'report-vfr'))
    out, deadline = [], time.monotonic() + PLAN_SECONDS
    try:
        import pdfplumber
        import vac_auto
        import vac_plan_facts
        reader = PdfReader(path)
        with pdfplumber.open(path) as pdf:
            for number, text in enumerate(texts, 1):
                if text and time.monotonic() < deadline:
                    try:
                        page = pdf.pages[number - 1]
                        _text, records = vac_auto.text_records(reader.pages[number - 1], page.height)
                        plan = vac_plan_facts.read_adc_page(page, records)
                        doc = json.loads(text)
                        if plan.get('axes') and len(json.dumps(plan, allow_nan=False, separators=(',', ':'))) <= PLAN_CHARS:
                            doc['plan'] = plan
                            more = json.dumps(doc, allow_nan=False)
                            text = more if len(more) <= max_chars else text
                    except Exception:      # noqa: BLE001  (a page whose plan cannot be read keeps its graticule)
                        pass
                out.append(text)
    except Exception:      # noqa: BLE001  (no pdfplumber, an unreadable file: the graticules stand)
        return total, texts
    return total, out


if __name__ == '__main__':
    C.read_one = read_one
    C.main()
