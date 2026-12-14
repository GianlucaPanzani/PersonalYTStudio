import asyncio
from io import BytesIO

import httpx
import pytest
from PIL import Image

from studio.api import create_app
from studio.api.app import ORIGIN, PREFIX
from studio.core import Settings
from studio.jobs import Jobs, Pipeline
from studio.library import Catalog


@pytest.fixture
def api(tmp_path):
    folder = tmp_path / "YT/Videos/Screen"
    folder.mkdir(parents=True)
    (folder/"a.mp4").write_bytes(b"0123456789")
    s = Settings(yt_root=tmp_path/"YT", cache_base=tmp_path/"cache")
    cat = Catalog(s)
    jobs = Jobs(Pipeline(s,cat,None,None))
    app = create_app(cat, jobs, lambda:{"ok": True})

    def call(method, path, *, headers=None, auth=True, **options):
        extra = {"Origin":ORIGIN,"X-Studio-Token":app.state.token} if auth else {}
        async def send():
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url=ORIGIN) as client:
                return await client.request(method,PREFIX+path,headers={**extra,**(headers or {})},**options)
        return asyncio.run(send())
    yield call,cat.list_children(cat.list_children()[0].id)[0]
    jobs.close()


@pytest.mark.parametrize("header,code,data",[
    (None,200,b"0123456789"),("bytes=3-5",206,b"345"),("bytes=-3",206,b"789"),
    ("bytes=7-",206,b"789"),("bytes=0-50",206,b"0123456789"),
    ("bytes=10-",416,b""),("bytes=5-3",416,b""),("bytes=0-3,5-9",416,b"")])
def test_range(api,header,code,data):
    call,asset=api
    r=call("GET",f"/assets/{asset.id}/content",headers={"Range":header} if header else {})
    assert (r.status_code,r.content)==(code,data)
    assert r.headers["accept-ranges"]=="bytes"
    if code==206:
        assert int(r.headers["content-length"])==len(data)
        assert r.headers["content-range"].endswith("/10")


def test_head(api):
    call,a=api
    r=call("HEAD",f"/assets/{a.id}/content")
    assert r.content==b"" and r.headers["content-length"]=="10"


def test_access(api):
    call,a=api
    assert call("GET","/health",auth=False).json()["token"]
    assert call("GET","/health",headers={"Host":"x.test"}).status_code==403
    assert call("POST","/jobs",headers={"Origin":"http://x.test"}).status_code==403
    assert call("DELETE","/cache?confirm=true",auth=False).status_code==403
    assert call("DELETE","/cache").status_code==422
    assert call("DELETE","/cache?confirm=true").status_code==200


def test_catalog(api,tmp_path):
    call,a=api
    r=call("GET","/assets?limit=1")
    assert str(tmp_path) not in r.text and r.json()["missing"]
    parent=r.json()["items"][0]["id"]
    assert call("GET","/assets?parent_id="+parent).json()["items"][0]["id"]==a.id
    assert call("GET","/assets/unknown").status_code==404


def test_draft(api):
    call,_=api
    body={"duration_ms":30000,"draft":{"titles":["Titolo"],"summary":"Prova","chapters":[]}}
    assert call("POST","/draft/validate",json=body).json()["clipboard"]=="Prova"
    body["draft"]["titles"]=["x"*101]
    assert call("POST","/draft/validate",json=body).status_code==422


def test_upload(api):
    call,_=api
    out=BytesIO()
    Image.new("RGB",(20,20)).save(out,"PNG")
    r=call("POST","/references",files={"file":("a.png",out.getvalue(),"image/png")})
    assert r.status_code==201 and r.json()["id"].startswith("ref-")
    assert call("POST","/references",files={"file":("a.png",b"bad")}).status_code==422


def test_jobs(api):
    call,a=api
    r=call("POST","/jobs",json={"asset_id":a.id,"version":a.version,"task":"thumbnails"})
    assert r.status_code==202
    path="/jobs/"+r.json()["id"]
    assert call("GET",path).status_code==200
    assert call("POST",path+"/cancel").status_code==200
    assert call("GET","/candidates/fake/preview").status_code==404
    assert call("POST","/candidates/fake/save",json={"asset_id":a.id,"version":a.version}).status_code==404


def test_disconnect_releases_file(tmp_path):
    from studio.api.assets import AssetStream

    folder = tmp_path / "Music"
    folder.mkdir()
    path = folder / "registrazione.mp3"
    path.write_bytes(b"0123456789")
    cat = Catalog(Settings(yt_root=tmp_path))
    asset = cat.list_children(cat.list_children()[0].id)[0]

    def chunks():
        with cat.open_file(asset.id, asset.version) as stream:
            yield stream.read(2)
            pytest.fail("Lettura dopo disconnessione")

    async def disconnected(message):
        if message["type"] == "http.response.body":
            raise ConnectionResetError

    response = AssetStream(chunks())
    with pytest.raises(ConnectionResetError):
        asyncio.run(response.stream_response(disconnected))
    path.rename(path.with_suffix(".old"))


def test_web_shortcuts(api, tmp_path):
    call, _ = api
    folder = tmp_path / "YT/Links"
    folder.mkdir()
    (folder / "Prova.url").write_bytes(b"[InternetShortcut]\r\nURL=https://example.org/page\r\n")
    root = next(a for a in call("GET", "/assets").json()["items"] if a["relative_path"] == "Links")
    item, = call("GET", "/assets?parent_id="+root["id"]).json()["items"]
    assert item["kind"] == "link" and item["href"] == "https://example.org/page"
    assert call("GET", f"/assets/{item['id']}/content").status_code == 422
