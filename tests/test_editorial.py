import pytest
from studio.core import StudioError, Transcript
from studio.editorial import generate, clipboard, intervals, timestamp, regenerate_titles
from studio.editorial.chunking import chunks
from studio.llm import Summary, Overview, Selection, Description, Titles


def transcript(n=3, text="Importiamo il CSV"):
    return Transcript(asset_id="v", version="a", language="it", model="small",
                      segments=[dict(id=f"s{i}", start_ms=i*10000+200, end_ms=i*10000+9000,
                                     text=text) for i in range(n)])


class Model:
    def generate(self, schema, data, **kwargs):
        ids = [row["segment_id"] for row in data["segments"]]
        items = [dict(segment_id=i, text=f"Parte {i}") for i in ids]
        if schema == Summary:
            body = {"points": items[:1]}
        elif schema == Overview:
            body = dict(topic="Importare il CSV", goal="Leggere le righe",
                        points=items[:5], conclusion="File caricato")
        elif schema == Selection:
            body = {"chapters": items[::-1]}
        elif schema == Description:
            body = {"summary": items[:1]}
        else:
            body = {"titles": [dict(segment_id=ids[0], text=t)
                               for t in ["CSV", "csv!", "a"*101, "CSV con Python e pandas"]]}
        return schema.model_validate(body, context={"ids": ids})


@pytest.mark.parametrize("duration,valid", [(29000, False), (30000, True), (31000, True)])
def test_duration(duration, valid):
    draft = generate(Model(), transcript(), duration)
    assert bool(draft.chapters) == valid
    if valid:
        assert intervals(draft, duration)[-1] == (20000, duration, "Parte s2")
        assert "00:00 Parte s0\n00:10 Parte s1\n00:20 Parte s2" in clipboard(draft, duration)


def test_short_end():
    draft = generate(Model(), transcript(4), 39000)
    assert len(draft.chapters) == 3
    assert intervals(draft, 39000)[-1][1] == 39000


def test_regenerate():
    t = transcript()
    draft = generate(Model(), t, 30000)
    assert len(draft.titles) == 2 and "pandas" in " ".join(draft.warnings)
    draft.summary = "Descrizione dell'autore"
    new = regenerate_titles(Model(), t, draft)
    assert new.summary == draft.summary and new.chapters == draft.chapters


def test_manual():
    draft = generate(Model(), transcript(), 30000)
    draft.chapters[1].start_ms = 9000
    with pytest.raises(StudioError):
        clipboard(draft, 30000)


def test_hour():
    assert timestamp(3599999) == "59:59" and timestamp(3600000) == "01:00:00"


def test_long():
    draft = generate(Model(), transcript(35, "à"*500), 350000)
    assert len(draft.chapters) > 3


def test_empty():
    with pytest.raises(StudioError):
        generate(Model(), transcript(0), 30000)


def test_too_large():
    with pytest.raises(StudioError):
        list(chunks([{"text": "a"*6000}]))


def test_pauses_when_model_omits_chapters():
    from studio.editorial import build_chapters
    t = transcript(5)
    for i, segment in enumerate(t.segments):
        segment.start_ms = i*60000
        segment.end_ms = i*60000+8000
        segment.text = f"Argomento {i}"
    chapters, notes = build_chapters([], t.segments, 300000)
    assert [c.start_ms for c in chapters] == [0,60000,120000,180000,240000]
    assert notes and chapters[-1].label == "Argomento 4"


def test_continuous_speech_no_fake_chapters():
    from studio.editorial import build_chapters
    assert not build_chapters([], transcript(4).segments, 40000)[0]


def test_summary_punctuation():
    from types import SimpleNamespace
    from studio.editorial.generate import join_summary
    items = [SimpleNamespace(text=t) for t in ("Apriamo il file", "Apriamo il file.", "Pronti?")]
    assert join_summary(items) == "Apriamo il file. Pronti?"


@pytest.mark.parametrize("sep", ["\n", "\r\n"])
def test_clipboard_windows(sep):
    draft = generate(Model(), transcript(), 30000)
    draft.summary = f"Caffè{sep}L'ultima città"
    assert clipboard(draft, 30000).startswith("Caffè\nL'ultima città\n\n00:00 ")


def test_separate_prompts_and_original_times():
    calls = []

    class Recording(Model):
        def generate(self, schema, data, **kwargs):
            calls.append((schema, data))
            return super().generate(schema, data, **kwargs)

    generate(Recording(), transcript(), 30000)
    assert [s for s, _ in calls] == [Overview, Titles, Description, Selection]
    for _, data in calls[1:3]:
        assert data["topic"] == "Importare il CSV"
        assert data["conclusion"] == "File caricato"
    timeline = calls[-1][1]
    assert timeline["topics"] == ["Parte s0", "Parte s1", "Parte s2"]
    assert [s["start_ms"] for s in timeline["segments"]] == [200, 10200, 20200]


def test_short_video_skips_chapter_prompt():
    class Short(Model):
        def generate(self, schema, data, **kwargs):
            assert schema != Selection
            return super().generate(schema, data, **kwargs)

    assert not generate(Short(), transcript(1), 9000).chapters
