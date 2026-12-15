"""Esecuzione esplicita con YT_BROWSER=chromium oppure webkit."""
import os
import shutil
import socket
import subprocess

import pytest


@pytest.mark.skipif(not os.getenv("YT_BROWSER"), reason="Browser opzionale")
def test_workspace(tmp_path, live_server):
    from playwright.sync_api import sync_playwright, expect
    root = tmp_path / "YT"
    folder = root / "Videos/Screen"
    folder.mkdir(parents=True)
    (root/"Music").mkdir()
    links = root / "Links"
    links.mkdir()
    destination = "https://example.invalid/guide?q=1&lang=it"
    (links / "Guida.url").write_text("[InternetShortcut]\nURL="+destination)
    (links / "Errore.url").write_text("[InternetShortcut]\nURL=file:///invalid")
    first = folder / "01 - Montaggio video.mp4"
    subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","testsrc2=s=960x540:r=3:d=3",
                    "-c:v","libx264","-preset","ultrafast","-pix_fmt","yuv420p",str(first)],check=True)
    shutil.copy(first,folder/"02 - Seconda parte.mp4")
    uploaded = root / "Videos/Uploaded"
    uploaded.mkdir()
    shutil.copy(first, uploaded / "Pubblicato.mp4")
    with socket.socket() as sock:
        if sock.connect_ex(("127.0.0.1",8765))==0:
            pytest.skip("Porta in uso")
    with live_server(root) as client:
        origin = str(client.base_url)
        with sync_playwright() as pw:
            engine=os.environ["YT_BROWSER"]
            launch={}
            if os.getenv("YT_BROWSER_BIN"):
                launch["executable_path"]=os.environ["YT_BROWSER_BIN"]
            browser=getattr(pw,engine).launch(**launch)
            page=browser.new_page(viewport={"width":1440,"height":920},
                                  device_scale_factor=1.25 if os.name == "nt" else 1)
            # Verificare il testo senza sovrascrivere gli appunti dell'utente.
            page.add_init_script("""Object.defineProperty(navigator, 'clipboard', {
                value: {writeText: async value => {window.copiedText = value}}
            })""")
            errors=[]
            page.on("pageerror",lambda e: errors.append(str(e)))
            page.set_default_timeout(10000)
            page.goto(origin)
            expect(page.locator("#filename")).to_have_text(first.name)
            if os.name == "nt" and engine == "chromium":
                expect(page.locator("#media")).to_have_js_property("duration", 3)
                page.locator("#media").evaluate("video => video.currentTime = 1.5")
                expect(page.locator("#time")).to_have_text("00:01")
            page.fill("#title","Guida al montaggio")
            page.fill("#summary","Caffè e città\nSeconda riga")
            page.click("#add")
            page.fill(".chapter > input","Introduzione")
            page.click(".chapter button:last-child")
            page.locator(".file").nth(1).click()
            expect(page.locator("#title")).to_have_value("")
            page.locator(".file").first.click()
            expect(page.locator("#summary")).to_have_value("Caffè e città\nSeconda riga")
            page.click("#copy")
            expect(page.locator("#toast")).to_contain_text("Copiato")
            assert page.evaluate("window.copiedText") == "Caffè e città\nSeconda riga"
            page.click("#imagesTab")
            expect(page.locator("#headline")).to_have_value("Guida al montaggio")
            page.fill("#headline","Video")
            page.click("summary")
            page.select_option("#color","cyan")
            page.click("#make")
            save=page.locator("#selected button")
            expect(save).to_be_visible(timeout=45000)
            save.click()
            page.click("#yes")
            target=root/"Images/Miniatures/01 - Montaggio video.jpg"
            expect(page.locator("#toast")).to_contain_text("Salvata")
            assert target.is_file()
            save.click()
            expect(page.locator(".compare img")).to_have_count(2)
            previous = target.stat().st_ino
            with page.expect_response(lambda r: r.url.endswith("/save") and r.request.method == "POST") as saved:
                page.click("#yes")
            assert saved.value.status == 200 and target.stat().st_ino != previous
            page.click("#textsTab")
            page.fill("#filter","Seconda")
            expect(page.locator(".file")).to_have_count(1)
            page.fill("#filter","")
            for width in [1440,390]:
                page.set_viewport_size({"width":width,"height":900})
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                if os.getenv("YT_SCREEN"):
                    page.screenshot(path=os.environ["YT_SCREEN"]+str(width)+".png",full_page=True)
            page.get_by_role("button", name="Video pubblicati").click()
            expect(page.locator("#list .file")).to_have_count(1)
            page.locator("#list .file").click()
            expect(page.locator("#filename")).to_have_text("Pubblicato.mp4")
            page.context.route("https://example.invalid/**",
                               lambda route: route.fulfill(content_type="text/html", body="<title>Guida</title>"))
            page.get_by_role("button", name="Collegamenti").click()
            expect(page.locator("#list .shortcut")).to_have_count(2)
            expect(page.locator("#list a")).to_have_count(1)
            expect(page.locator("#list a")).to_contain_text("example.invalid")
            expect(page.locator("#list [aria-disabled=true]")).to_contain_text("non valido")
            with page.context.expect_page(timeout=10000) as opened:
                page.get_by_role("link", name="Guida", exact=False).click()
            tab = opened.value
            expect(tab).to_have_title("Guida")
            assert tab.url == destination
            assert tab.evaluate("window.opener === null && !document.referrer")
            tab.close()
            expect(page.locator("#filename")).to_have_text("Pubblicato.mp4")
            assert not errors,errors
            browser.close()


@pytest.mark.skipif(not os.getenv("YT_BROWSER"), reason="Browser opzionale")
def test_editorial_progress(tmp_path, live_server):
    from playwright.sync_api import sync_playwright, expect
    root = tmp_path / "YT"
    folder = root / "Videos/Screen"
    folder.mkdir(parents=True)
    (folder / "test.mp4").touch()
    with socket.socket() as sock:
        if sock.connect_ex(("127.0.0.1",8765)) == 0:
            pytest.skip("Porta in uso")

    calls = []
    draft = dict(titles=["Nuovo titolo"], summary="Nuova descrizione", chapters=[], warnings=[])

    def start(route):
        calls.append(route.request.post_data_json)
        route.fulfill(json=dict(id="demo", state="running", stage="trascrizione", progress=.42))

    def status(route):
        route.fulfill(json=dict(id="demo", state="succeeded", result={"draft": draft}))

    with live_server(root) as client, sync_playwright() as pw:
        browser = getattr(pw, os.environ["YT_BROWSER"]).launch(executable_path=os.getenv("YT_BROWSER_BIN"))
        page = browser.new_page(viewport={"width":390, "height":900})
        page.route("**/api/v1/health", lambda r: r.fulfill(json={
            "token":"test", "components":{"features":{"editorial":True, "thumbnails":False}}}))
        page.route("**/api/v1/jobs", start)
        page.route("**/api/v1/jobs/demo", status)
        page.goto(str(client.base_url))
        expect(page.locator("#filename")).to_have_text("test.mp4")
        page.fill("#title", "Scelta manuale")
        page.fill("#summary", "Vecchia descrizione")
        page.select_option("#part", "description")
        page.click("#generate")
        page.click("#yes")
        expect(page.locator("#steps strong")).to_have_text("42%")
        expect(page.locator("#steps li")).to_have_count(4)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        expect(page.locator("#summary")).to_have_value("Nuova descrizione")
        expect(page.locator("#title")).to_have_value("Scelta manuale")
        expect(page.locator("#steps")).to_be_hidden()
        assert calls[0]["part"] == "description" and calls[0]["refresh"]
        browser.close()
