"""Portuguese texts. English is the source language."""
from qgis.PyQt.QtCore import QLocale
from qgis.core import QgsSettings

PT = {
    "Open IIIF map…": "Abrir mapa IIIF…",
    "1. Open a map": "1. Abrir um mapa",
    "2. Export points": "2. Exportar pontos",
    "IIIF address": "Endereço IIIF",
    "Manifest, info.json or Georeference Annotation": "Manifesto, info.json ou anotação de georreferenciação",
    "Load": "Carregar",
    "Maps": "Mapas",
    "Search Allmaps for existing points": "Procurar pontos já existentes no Allmaps",
    "Sends the IIIF addresses of the listed maps to annotations.allmaps.org":
        "Envia os endereços IIIF dos mapas da lista para annotations.allmaps.org",
    "Folder": "Pasta",
    "Longest side": "Lado maior",
    " px": " px",
    "Download map": "Descarregar mapa",
    "Add to project": "Adicionar ao projeto",
    "Only for maps that already have points. Search Allmaps to find them.":
        "Só para mapas que já têm pontos. Procura-os no Allmaps.",
    "Map added to the project.": "Mapa adicionado ao projeto.",
    "Map added to the project. QGIS does not have the transformation chosen in Allmaps, so Polynomial 1 was used.":
        "Mapa adicionado ao projeto. O QGIS não tem a transformação escolhida no Allmaps, por isso foi usada a Polinomial 1.",
    "The map could not be georeferenced with these points.":
        "Não foi possível georreferenciar o mapa com estes pontos.",
    "This transformation needs at least {} points; the map has {}.":
        "Esta transformação precisa de pelo menos {} pontos; o mapa tem {}.",
    "Cancelled.": "Cancelado.",
    "Points file": "Ficheiro de pontos",
    "Points saved in the Georeferencer": "Pontos guardados no Georreferenciador",
    "Transformation": "Transformação",
    "Polynomial 1": "Polinomial 1",
    "Polynomial 2": "Polinomial 2",
    "Polynomial 3": "Polinomial 3",
    "Thin Plate Spline": "Thin Plate Spline",
    "Export annotation…": "Exportar anotação…",
    "In the Georeferencer, use File > Save GCP Points as, and keep the suggested name.":
        "No Georreferenciador, usa Ficheiro > Guardar pontos GCP como, e mantém o nome sugerido.",
    "Working…": "A trabalhar…",
    "{} ({} points)": "{} ({} pontos)",
    "{} maps found.": "{} mapas encontrados.",
    "1 map found.": "1 mapa encontrado.",
    "Allmaps has no points for these maps.": "O Allmaps não tem pontos para estes mapas.",
    "Map saved, with {} points. Its path was copied. Open it in Layer > Georeferencer; the points load on their own.":
        "Mapa guardado, com {} pontos. O caminho foi copiado. Abre-o em Camada > Georreferenciador; os pontos carregam sozinhos.",
    "Map saved. Its path was copied. Open it in Layer > Georeferencer.":
        "Mapa guardado. O caminho foi copiado. Abre-o em Camada > Georreferenciador.",
    "Annotation saved with {} points.": "Anotação guardada com {} pontos.",
    "Choose a folder first.": "Escolhe primeiro uma pasta.",
    "Choose a map from the list.": "Escolhe um mapa da lista.",
    "The downloaded file is not an image that QGIS can read.":
        "O ficheiro descarregado não é uma imagem que o QGIS consiga ler.",
    "This manifest has no IIIF images.": "Este manifesto não tem imagens IIIF.",
    "This annotation does not say which image it belongs to.":
        "Esta anotação não indica a que imagem pertence.",
    "No georeferenced maps were found.": "Não foram encontrados mapas georreferenciados.",
    "This is a collection. Open one of its manifests instead.":
        "Isto é uma coleção. Abre antes um dos seus manifestos.",
    "This address did not return a IIIF document.": "Este endereço não devolveu um documento IIIF.",
    "Enter an address that starts with http:// or https://.":
        "Escreve um endereço que comece por http:// ou https://.",
    "Could not open {}: {}": "Não foi possível abrir {}: {}",
    "The points file could not be read.": "Não foi possível ler o ficheiro de pontos.",
    "The points file has no coordinate system. Save the points again in the Georeferencer.":
        "O ficheiro de pontos não tem sistema de coordenadas. Guarda de novo os pontos no Georreferenciador.",
    "The map information (.iiif.json) is not next to the points file. Download the map with this plugin first.":
        "A informação do mapa (.iiif.json) não está junto do ficheiro de pontos. Descarrega primeiro o mapa com este plugin.",
    "This transformation needs at least {} points; the file has {}.":
        "Esta transformação precisa de pelo menos {} pontos; o ficheiro tem {}.",
}


def _portuguese():
    name = QgsSettings().value("locale/userLocale", "") or QLocale.system().name()
    return str(name).lower().startswith("pt")


def tr(text, *args):
    text = PT.get(text, text) if _portuguese() else text
    return text.format(*args) if args else text
