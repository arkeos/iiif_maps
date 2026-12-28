# Map Georeferencer for IIIF: guia

[English](guide.en.md)

## 1. Encontrar o endereço IIIF de um mapa

Experimenta primeiro o endereço da página do mapa, tal como está no navegador. O plugin procura
lá o manifesto. Funciona com estas bibliotecas: Digital Commonwealth, David Rumsey, Stanford
(`purl.stanford.edu`), Internet Archive, Gallica, Biblioteca do Vaticano, e-rara e Biblioteca
Estatal da Baviera. Funciona também com qualquer página que tenha a ligação para o manifesto e
deixe o QGIS abri-la.

Se não resultar, procura na página o logótipo IIIF ou uma ligação chamada *manifesto IIIF* (*IIIF
manifest*), e copia o endereço dessa ligação.

O plugin abre estes tipos de endereço:

| Endereço | O que aparece |
| --- | --- |
| Página de um mapa | o mapa, quando o plugin encontra o manifesto |
| Manifesto | as imagens de um mapa, atlas ou livro |
| Coleção | uma lista de manifestos à escolha |
| `info.json` | uma só imagem |
| Anotação de georreferenciação | um mapa com os seus pontos de controlo |

Para experimentar, usa este:
`https://ark.digitalcommonwealth.org/ark:/50959/js956j09k/manifest`

## 2. Abrir o mapa

1. Escolhe **Raster > Map Georeferencer for IIIF > Abrir mapa IIIF…**.
2. Cola o endereço e carrega em **Carregar**.
3. Carrega em **Procurar pontos já existentes no Allmaps**. Se alguém já georreferenciou o
   mapa, a lista mostra quantos pontos tem. Isto envia os endereços da lista para
   annotations.allmaps.org.

![A lista de mapas, com os pontos encontrados no Allmaps](img/open-pt.png)

Numa coleção, seleciona uma linha e carrega em **Abrir**. As coleções longas vêm em páginas: a
última linha abre a seguinte.

## 3. Um mapa que já tem pontos

- **Adicionar ao projeto** descarrega o mapa e junta-o como camada georreferenciada. Cria um
  GeoTIFF (`.georef.tif`, EPSG:3857) na pasta escolhida, recortado pelo contorno desenhado no
  Allmaps.
- **Ver online** junta a camada sem descarregar nada. Precisa de ligação à internet, e as
  imagens vêm de allmaps.xyz.

![O mapa no projeto do QGIS](img/project-pt.png)

**Lado maior** define o tamanho da imagem descarregada. Uma imagem maior mostra mais pormenor e
ocupa mais memória.

## 4. Colocar ou corrigir os pontos

1. Carrega em **Descarregar mapa** e passa ao separador **Exportar pontos**.
2. Carrega em **Abrir no Georreferenciador**. Os pontos que vieram com o mapa carregam sozinhos.
3. Coloca ou corrige os pontos.
4. Usa **Ficheiro > Guardar pontos GCP como…** e mantém o nome sugerido.

![O mapa e os seus pontos no Georreferenciador](img/georeferencer-pt.png)

De volta ao plugin, **Erro dos pontos** mostra a que distância os pontos ficam da
transformação, e quais são os mais afastados. Um ponto com um erro muito maior do que os
outros está provavelmente no sítio errado.

## 5. Exportar para o Allmaps

Escolhe a transformação e carrega em **Exportar anotação…**. Para veres o resultado, abre
[viewer.allmaps.org](https://viewer.allmaps.org) e arrasta o ficheiro para a caixa do endereço.

![O separador Exportar pontos](img/export-pt.png)

Mantém o ficheiro `.iiif.json` junto da imagem: a exportação precisa dele.

## Quando alguma coisa não funciona

**A biblioteca não deixa o QGIS abrir o endereço, ou responde com uma página web.** Algumas
bibliotecas só respondem a um navegador. Nos nossos testes, a Library of Congress foi uma delas. Abre o endereço do
manifesto no navegador, guarda-o como ficheiro `.json` e escolhe-o em **Ficheiro…**. Isto
resulta quando as imagens em si estão abertas ao QGIS.

**A biblioteca enviou uma imagem mais pequena do que a pedida.** Algumas bibliotecas limitam o
tamanho de cada imagem. A National Library of Scotland envia cerca de 500 píxeis, o que é
pouco para colocar pontos. Se o mapa estiver no Allmaps, **Ver online** mostra-o com todo o
pormenor.

**O manifesto não tem imagens IIIF.** Alguns manifestos só descrevem um PDF.

**Não foi possível verificar o certificado de segurança.** O servidor da biblioteca não está
bem configurado. Só a biblioteca o pode corrigir.
