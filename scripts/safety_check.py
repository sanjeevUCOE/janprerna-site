"""Fails if the website's payment or contact details change, or if it loads scripts from outside sites.
If you change one of these on purpose, update EXPECTED below in the same commit."""
import re, sys, pathlib
html = pathlib.Path("www/index.html").read_text()
EXPECTED = {
    'const UPI_ID="8789136304@axl"': "UPI ID",
    'const UPI_NAME="AJAY KUMAR SINGH"': "UPI name",
    'const WA_NUMBER="917292918444"': "WhatsApp number for receipts",
    'const VOL_WA="918789136304"': "WhatsApp number for volunteers",
    "Content-Security-Policy": "security policy",
}
bad = [f"{name} changed or missing" for text, name in EXPECTED.items() if text not in html]
for src in re.findall(r'<script[^>]+src="([^"]+)"', html):
    if src.startswith(("http:", "https:", "//")):
        bad.append(f"outside script added: {src}")
if re.search(r"<iframe[^>]+src=\"https?://(?!www\.youtube(-nocookie)?\.com)", html):
    bad.append("unexpected embedded page (iframe)")
if bad:
    print("SAFETY CHECK FAILED:\n- " + "\n- ".join(bad)); sys.exit(1)
print("Website safety check passed")
