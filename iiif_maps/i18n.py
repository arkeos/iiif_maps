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
    "Working…": "A trabalhar…",
    "{} ({} points)": "{} ({} pontos)",
    "{} maps found.": "{} mapas encontrados.",
    "1 map found.": "1 mapa encontrado.",
    "Allmaps has no points for these maps.": "O Allmaps não tem pontos para estes mapas.",
    "Choose a folder first.": "Escolhe primeiro uma pasta.",
    "Choose a map from the list.": "Escolhe um mapa da lista.",
    "The downloaded file is not an image that QGIS can read.":
        "O ficheiro descarregado não é uma imagem que o QGIS consiga ler.",
    "This manifest has no IIIF images.": "Este manifesto não tem imagens IIIF.",
    "This annotation does not say which image it belongs to.":
        "Esta anotação não indica a que imagem pertence.",
    "No georeferenced maps were found.": "Não foram encontrados mapas georreferenciados.",
    "This collection has no manifests.": "Esta coleção não tem manifestos.",
    "This is a collection with {} entries. Open one to see its maps.":
        "Isto é uma coleção com {} entradas. Abre uma para veres os seus mapas.",
    "Open": "Abrir",
    "Back to the collection": "Voltar à coleção",
    "View online": "Ver online",
    "Allmaps cannot show this map online.": "O Allmaps não consegue mostrar este mapa online.",
    "Online map added to the project. It needs an internet connection.":
        "Mapa online adicionado ao projeto. Precisa de ligação à internet.",
    "Add to project needs about {} GB of memory at this size.":
        "Com este tamanho, Adicionar ao projeto precisa de cerca de {} GB de memória.",
    "Error of the points": "Erro dos pontos",
    "Save the points in the Georeferencer to see their error.":
        "Guarda os pontos no Georreferenciador para veres o erro.",
    "{} on average. Largest: {}. The numbers are the IDs in the Georeferencer.":
        "{} em média. Maiores: {}. Os números são os ID do Georreferenciador.",
    "point {} ({})": "ponto {} ({})",
    "Enter an address that starts with http:// or https://.":
        "Escreve um endereço que comece por http:// ou https://.",
    "The points file could not be read.": "Não foi possível ler o ficheiro de pontos.",
    "The points file has no coordinate system. Save the points again in the Georeferencer.":
        "O ficheiro de pontos não tem sistema de coordenadas. Guarda de novo os pontos no Georreferenciador.",
    "The map information (.iiif.json) is not next to the points file. Download the map with this plugin first.":
        "A informação do mapa (.iiif.json) não está junto do ficheiro de pontos. Descarrega primeiro o mapa com este plugin.",
    "This transformation needs at least {} points; the file has {}.":
        "Esta transformação precisa de pelo menos {} pontos; o ficheiro tem {}.",
    "This address did not return a IIIF document. On the library's page, look for the IIIF or manifest link.":
        "Este endereço não devolveu um documento IIIF. Na página da biblioteca, procura a ligação IIIF ou manifesto.",
    "{} does not allow access to this address.": "{} não permite o acesso a este endereço.",
    "{} does not let QGIS open this address. If it opens in your browser, save the page there as a .json file and choose it with File….":
        "{} não deixa o QGIS abrir este endereço. Se ele abrir no teu navegador, guarda lá a página como ficheiro .json e escolhe-o em Ficheiro….",
    "{} answered with a web page and not with a IIIF document. Look for the IIIF or manifest link. If that link opens in your browser, save it there as a .json file and choose it with File….":
        "{} respondeu com uma página web e não com um documento IIIF. Procura a ligação IIIF ou manifesto. Se essa ligação abrir no teu navegador, guarda-a lá como ficheiro .json e escolhe-o em Ficheiro….",
    "The security certificate of {} could not be verified, so nothing was opened. Only the library can correct this.":
        "Não foi possível verificar o certificado de segurança de {}, por isso nada foi aberto. Só a biblioteca o pode corrigir.",
    "This file is not a IIIF document. In the browser, save the manifest itself and not the page that shows the map.":
        "Este ficheiro não é um documento IIIF. No navegador, guarda o próprio manifesto e não a página que mostra o mapa.",
    "File…": "Ficheiro…",
    "Open a manifest saved from the browser.": "Abrir um manifesto guardado a partir do navegador.",
    "Next page…": "Página seguinte…",
    "This page of the collection has {} entries. The last row opens the next page.":
        "Esta página da coleção tem {} entradas. A última linha abre a página seguinte.",
    "{} has nothing at this address. Check that it is complete.":
        "{} não tem nada neste endereço. Confirma se está completo.",
    "{} is not able to answer now. Try again later.":
        "{} não consegue responder agora. Tenta mais tarde.",
    "{} refused this request.": "{} recusou este pedido.",
    "Could not reach {}. Check the address and your internet connection.":
        "Não foi possível contactar {}. Verifica o endereço e a ligação à internet.",
    "The file could not be read or saved. Check that the folder exists, has free space and lets you write to it.":
        "Não foi possível ler ou guardar o ficheiro. Verifica se a pasta existe, tem espaço livre e permite escrever.",
    "Something unexpected went wrong. The technical details help to report it.":
        "Ocorreu um erro inesperado. Os detalhes técnicos ajudam a comunicá-lo.",
    "Technical details": "Detalhes técnicos",
    "Cancel": "Cancelar",
    "Cancelling…": "A cancelar…",
    "Downloading the image…": "A descarregar a imagem…",
    "Georeferencing the map…": "A georreferenciar o mapa…",
    "Only with points": "Só com pontos",
    "{} · map {} of {}": "{} · mapa {} de {}",
    "Allmaps has 1 map with points.": "O Allmaps tem 1 mapa com pontos.",
    "Allmaps has {} maps with points.": "O Allmaps tem {} mapas com pontos.",
    "No points were found so far.": "Ainda não foram encontrados pontos.",
    "The search is incomplete: only {} of {} images were checked. Search again to check them all.":
        "A procura está incompleta: só foram verificadas {} de {} imagens. Procura de novo para as verificar todas.",
    "Original: {} × {} px": "Original: {} × {} px",
    "Size: {} × {} px.": "Tamanho: {} × {} px.",
    "The library only sent {} × {} px, less than you asked for.":
        "A biblioteca só enviou {} × {} px, menos do que pediste.",
    "Map saved.": "Mapa guardado.",
    "Map saved, with {} points.": "Mapa guardado, com {} pontos.",
    "The next steps are in the Export points tab.":
        "Os passos seguintes estão no separador Exportar pontos.",
    "1. Open the map in the Georeferencer. Points that came with the map load on their own.\n2. Place or correct the points.\n3. Use File > Save GCP Points as, and keep the suggested name.\n4. Export the annotation here.":
        "1. Abre o mapa no Georreferenciador. Os pontos que vieram com o mapa carregam sozinhos.\n2. Coloca ou corrige os pontos.\n3. Usa Ficheiro > Guardar pontos GCP como, e mantém o nome sugerido.\n4. Exporta aqui a anotação.",
    "Downloaded map": "Mapa descarregado",
    "Download a map first": "Descarrega primeiro um mapa",
    "Open in the Georeferencer": "Abrir no Georreferenciador",
    "The image is no longer in its folder. Download the map again.":
        "A imagem já não está na pasta. Descarrega o mapa de novo.",
    "The Georeferencer could not be opened from here. The path of the map was copied: open Layer > Georeferencer and paste it in Open Raster.":
        "Não foi possível abrir o Georreferenciador a partir daqui. O caminho do mapa foi copiado: abre Camada > Georreferenciador e cola-o em Abrir Raster….",
    "Choose the points file first.": "Escolhe primeiro o ficheiro de pontos.",
    "Annotation saved with {} points. To see it in Allmaps, open viewer.allmaps.org and drag the file to the address box.":
        "Anotação guardada com {} pontos. Para a ver no Allmaps, abre viewer.allmaps.org e arrasta o ficheiro para a caixa do endereço.",
    "The search sends the addresses in the list to annotations.allmaps.org. View online needs no folder and gets its images from allmaps.xyz.":
        "A procura envia os endereços da lista para annotations.allmaps.org. Ver online não precisa de pasta e usa imagens de allmaps.xyz.",
    "Only for maps stored in Allmaps. Search Allmaps to find them.":
        "Só para mapas guardados no Allmaps. Procura-os no Allmaps.",
    "Filter by name": "Filtrar por nome",
    "Collection": "Coleção",
    "The list still shows what was opened before.":
        "A lista ainda mostra o que estava aberto antes.",
    "This online map was already in the project.": "Este mapa online já estava no projeto.",
    "The Export points tab now shows this map. To go back to {}, choose it there.":
        "O separador Exportar pontos mostra agora este mapa. Para voltares a {}, escolhe-o lá.",
    "Checked with Polynomial 1, because Thin Plate Spline goes through every point.":
        "Verificado com a Polinomial 1, porque a Thin Plate Spline passa por todos os pontos.",
    "Add more points to see their error. With so few, the transformation goes through all of them.":
        "Acrescenta pontos para veres o erro. Com tão poucos, a transformação passa por todos.",
    "The map came with {}, but the export will use {}.":
        "O mapa veio com {}, mas a exportação vai usar {}.",
    "The map came with a transformation that QGIS does not have. The export will use {}.":
        "O mapa veio com uma transformação que o QGIS não tem. A exportação vai usar {}.",
}


def _portuguese():
    name = QgsSettings().value("locale/userLocale", "") or QLocale.system().name()
    return str(name).lower().startswith("pt")


def tr(text, *args):
    text = PT.get(text, text) if _portuguese() else text
    return text.format(*args) if args else text
