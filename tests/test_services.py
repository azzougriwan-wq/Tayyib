#!/usr/bin/env python3
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from check_services import DISABLED, service_errors, legal_errors

cfg = (ROOT / "www/config.js").read_text(encoding="utf-8")
assert service_errors(cfg) == [], service_errors(cfg)
for field in DISABLED:
    import re
    bad = re.sub(r"\b" + field + r"\s*:\s*''", field + ": 'test-value'", cfg, count=1)
    assert bad != cfg and any(field in x for x in service_errors(bad)), field
    assert service_errors(cfg + "\n" + field + ": ''"), field
    missing = re.sub(r"\b" + field + r"\s*:", "unknownField:", cfg, count=1)
    assert service_errors(missing), field
with tempfile.TemporaryDirectory() as d:
    p = Path(d)
    assert legal_errors(p)
    (p / "config.js").write_text(cfg, encoding="utf-8")
    (p / "mentions-legales.html").write_text('<p class="todo">[éditeur]</p>', encoding="utf-8")
    (p / "confidentialite.html").write_text("<p>Test</p>", encoding="utf-8")
    assert any("mentions-legales" in x for x in legal_errors(p))
    (p / "mentions-legales.html").write_text("<p>Test</p>", encoding="utf-8")
    assert not legal_errors(p), legal_errors(p)
    (p / "confidentialite.html").write_text('<p><span class="todo">[durée]</span></p>', encoding="utf-8")
    assert any("confidentialite" in x for x in legal_errors(p))
print("Garde-fous services facultatifs et documents juridiques : OK")
