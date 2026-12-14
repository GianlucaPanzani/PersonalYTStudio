import re
from studio.core import StudioError
from studio.llm import Graphic

COLORS = {"giall": "yellow", "bianc": "white", "cian": "cyan", "arancion": "orange",
          "verd": "green", "ross": "red"}


def interpret(title="", prompt="", model=None):
    brief = Graphic(color="auto", position="left", emphasis="strong", headline=title or "")
    warnings = []
    if not prompt:
        return brief, warnings
    if model is not None:
        try:
            brief = model.generate(Graphic, {"prompt": prompt, "title": title or ""})
        except StudioError:
            warnings.append("Modello non disponibile. Controlla le opzioni interpretate localmente.")
    else:
        warnings.append("Interpretazione locale limitata a colore, lato, enfasi e scritta tra virgolette.")
    options = brief.model_dump()
    quoted = re.search(r'["«“]([^"»”]{1,100})["»”]', prompt)
    if quoted:
        options["headline"] = quoted[1]
        prompt = prompt.replace(quoted[0], "")
    prompt = prompt.casefold()
    if "senza testo" in prompt:
        options["headline"] = ""
    if "grassetto" in prompt:
        options["emphasis"] = "strong"
    for side, value in (("sinistra", "left"), ("destra", "right")):
        if side in prompt:
            options["position"] = value
    for stem, color in COLORS.items():
        if re.search(r"\b" + stem + r"[aoei]\b", prompt):
            options["color"] = color
    return Graphic(**options), warnings
