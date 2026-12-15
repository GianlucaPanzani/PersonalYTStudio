from studio.core import Transcript, Segment
from studio.editorial.prompt import compose


def sample():
    return Transcript(asset_id="a", version="v", language="it", model="test", segments=[
        Segment(id="1", start_ms=750, end_ms=2500, text="È un\ntest con $images."),
        Segment(id="2", start_ms=3612000, end_ms=3615000, text="Fine."),
    ])


def test_prompt():
    text = compose(sample(), 3616000, "Mostra $transcript")
    assert "[00:00] È un test con $images.\n[60:12] Fine." in text
    assert "Mostra $transcript" in text and "Durata: 60:16" in text
    assert "Nessuna immagine allegata." in text
    assert text.index("# Titoli") < text.index("# Descrizioni") < text.index("# Miniature")
