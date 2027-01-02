from io import BytesIO
import os
from zipfile import ZipFile
from playwright.sync_api import sync_playwright, expect


def smoke(page, base):
    sample = "Notebook Ω 漢"
    buf = BytesIO()
    with ZipFile(buf, "w") as doc:
        doc.writestr("word/document.xml", '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>'+sample+'</w:t></w:r></w:p></w:body></w:document>')
    page.goto(base)
    page.locator("#file").set_input_files({"name":"test.docx", "mimeType":"application/vnd.openxmlformats-officedocument.wordprocessingml.document", "buffer":buf.getvalue()})
    expect(page.locator("#text")).to_have_value(sample, timeout=60000)
    with page.expect_response("**/api/encode", timeout=60000) as event:
        page.locator("#encode").click()
    assert event.value.status == 200 and "no-store" in event.value.headers["cache-control"]
    with page.expect_download() as dl:
        page.locator("#save").click()
    png = dl.value.path().read_bytes()
    page.locator("#text").fill("")
    page.locator("#upload").set_input_files({"name":"verified.png", "mimeType":"image/png", "buffer":png})
    expect(page.locator("#status")).to_contain_text("Decoded successfully", timeout=60000)
    expect(page.locator("#text")).to_have_value(sample)


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-sandbox"])
        smoke(browser.new_page(), os.getenv("APP_URL","http://api:8000"))
        browser.close()
