"""Simplified Chinese texts. The keys are the English texts used in the code."""

TEXTS = {
    "Open IIIF map…": "打开 IIIF 地图…",
    "1. Open a map": "1. 打开地图",
    "2. Export points": "2. 导出控制点",
    "IIIF address": "IIIF 地址",
    "Page of the map, manifest or annotation": "地图页面、清单（manifest）或标注的地址",
    "Load": "加载",
    "Maps": "地图",
    "Search Allmaps for existing points": "在 Allmaps 中搜索已有控制点",
    "Folder": "文件夹",
    "Longest side": "最长边",
    " px": " px",
    "Download map": "下载地图",
    "Add to project": "添加到工程",
    "Only for maps that already have points. Search Allmaps to find them.":
        "仅适用于已有控制点的地图。请在 Allmaps 中搜索。",
    "Map added to the project.": "地图已添加到工程。",
    "Map added to the project. QGIS does not have the transformation chosen in Allmaps, so "
    "Polynomial 1 was used.":
        "地图已添加到工程。QGIS 不支持 Allmaps 中选择的变换，因此使用了多项式 1。",
    "The map could not be georeferenced with these points.": "无法使用这些控制点配准地图。",
    "This transformation needs at least {} points; the map has {}.":
        "此变换至少需要 {} 个控制点；该地图有 {} 个。",
    "Cancelled.": "已取消。",
    "Points file": "控制点文件",
    "Points saved in the Georeferencer": "在配准工具中保存的控制点",
    "Transformation": "变换",
    "Polynomial 1": "多项式 1",
    "Polynomial 2": "多项式 2",
    "Polynomial 3": "多项式 3",
    "Thin Plate Spline": "薄板样条法",
    "Export annotation…": "导出标注…",
    "Working…": "正在处理…",
    "{} ({} points)": "{}（{} 个控制点）",
    "{} maps found.": "找到 {} 幅地图。",
    "1 map found.": "找到 1 幅地图。",
    "Allmaps has no points for these maps.": "Allmaps 中没有这些地图的控制点。",
    "Choose a folder first.": "请先选择文件夹。",
    "Choose a map from the list.": "请从列表中选择一幅地图。",
    "The downloaded file is not an image that QGIS can read.":
        "下载的文件不是 QGIS 能够读取的图像。",
    "This manifest has no IIIF images.": "此清单中没有 IIIF 图像。",
    "This annotation does not say which image it belongs to.": "此标注未说明它属于哪幅图像。",
    "No georeferenced maps were found.": "未找到已配准的地图。",
    "This collection has no manifests.": "此合集中没有清单。",
    "This is a collection with {} entries. Open one to see its maps.":
        "这是一个包含 {} 个条目的合集。打开其中一个即可查看其地图。",
    "Open": "打开",
    "Back to the collection": "返回合集",
    "View online": "在线查看",
    "Allmaps cannot show this map online.": "Allmaps 无法在线显示此地图。",
    "Online map added to the project. It needs an internet connection.":
        "在线地图已添加到工程。需要互联网连接。",
    "Add to project needs about {} GB of memory at this size.":
        "按此尺寸，“添加到工程”大约需要 {} GB 内存。",
    "Error of the points": "控制点误差",
    "Save the points in the Georeferencer to see their error.":
        "请在配准工具中保存控制点，以查看其误差。",
    "{} on average. Largest: {}. The numbers are the IDs in the Georeferencer.":
        "平均 {}。最大：{}。编号为配准工具中的 ID。",
    "point {} ({})": "点 {}（{}）",
    "Enter an address that starts with http:// or https://.":
        "请输入以 http:// 或 https:// 开头的地址。",
    "The points file could not be read.": "无法读取控制点文件。",
    "The points file has no coordinate system. Save the points again in the Georeferencer.":
        "控制点文件没有坐标系。请在配准工具中重新保存控制点。",
    "The map information (.iiif.json) is not next to the points file. Download the map with "
    "this plugin first.":
        "控制点文件旁边没有地图信息文件（.iiif.json）。请先用本插件下载地图。",
    "This transformation needs at least {} points; the file has {}.":
        "此变换至少需要 {} 个控制点；该文件有 {} 个。",
    "This address did not return a IIIF document. On the library's page, look for the IIIF or "
    "manifest link.":
        "此地址未返回 IIIF 文档。请在图书馆的页面上查找 IIIF 或 manifest 链接。",
    "{} does not allow access to this address.": "{} 不允许访问此地址。",
    "{} does not let QGIS open this address. If it opens in your browser, save the page there "
    "as a .json file and choose it with File….":
        "{} 不允许 QGIS 打开此地址。如果浏览器可以打开，请在浏览器中将页面保存为 .json 文件，然后"
        "通过“文件…”选择它。",
    "No IIIF manifest was found in the page that {} sent. Look there for the IIIF or manifest "
    "link. If that link opens in your browser, save it there as a .json file and choose it "
    "with File….":
        "在 {} 发送的页面中未找到 IIIF 清单。请在该页面上查找 IIIF 或 manifest 链接。如果浏览器可"
        "以打开该链接，请将其保存为 .json 文件，然后通过“文件…”选择它。",
    "The security certificate of {} could not be verified, so nothing was opened. Only the "
    "library can correct this.":
        "无法验证 {} 的安全证书，因此未打开任何内容。只有图书馆才能解决此问题。",
    "This file is not a IIIF document. In the browser, save the manifest itself and not the "
    "page that shows the map.":
        "此文件不是 IIIF 文档。请在浏览器中保存清单本身，而不是显示地图的页面。",
    "File…": "文件…",
    "Open a manifest saved from the browser.": "打开从浏览器保存的清单。",
    "Next page…": "下一页…",
    "This page of the collection has {} entries. The last row opens the next page.":
        "合集的这一页有 {} 个条目。最后一行可打开下一页。",
    "{} has nothing at this address. Check that it is complete.":
        "{} 在此地址没有任何内容。请检查地址是否完整。",
    "{} is not able to answer now. Try again later.": "{} 目前无法响应。请稍后再试。",
    "{} refused this request.": "{} 拒绝了此请求。",
    "Could not reach {}. Check the address and your internet connection.":
        "无法连接 {}。请检查地址和互联网连接。",
    "The file could not be read or saved. Check that the folder exists, has free space and "
    "lets you write to it.":
        "无法读取或保存文件。请检查文件夹是否存在、是否有可用空间以及是否允许写入。",
    "Something unexpected went wrong. The technical details help to report it.":
        "发生意外错误。技术详情有助于报告此问题。",
    "Technical details": "技术详情",
    "Cancel": "取消",
    "Cancelling…": "正在取消…",
    "Downloading the image…": "正在下载图像…",
    "Georeferencing the map…": "正在配准地图…",
    "Only with points": "仅显示有控制点的地图",
    "{} · map {} of {}": "{} · 第 {} 幅，共 {} 幅",
    "Allmaps has 1 map with points.": "Allmaps 中有 1 幅地图带有控制点。",
    "Allmaps has {} maps with points.": "Allmaps 中有 {} 幅地图带有控制点。",
    "No points were found so far.": "目前尚未找到控制点。",
    "The search is incomplete: only {} of {} images were checked. Search again to check them "
    "all.":
        "搜索未完成：仅检查了 {} 幅图像，共 {} 幅。请再次搜索以检查全部图像。",
    "Original: {} × {} px": "原始尺寸：{} × {} px",
    "Size: {} × {} px.": "尺寸：{} × {} px。",
    "The library only sent {} × {} px, less than you asked for.":
        "图书馆仅发送了 {} × {} px，小于您请求的尺寸。",
    "Map saved.": "地图已保存。",
    "Map saved, with {} points.": "地图已保存，包含 {} 个控制点。",
    "The next steps are in the Export points tab.": "后续步骤见“导出控制点”选项卡。",
    "1. Open the map in the Georeferencer. Points that came with the map load on their own.\n"
    "2. Place or correct the points.\n3. Use File > Save GCP Points as, and keep the suggested "
    "name.\n4. Export the annotation here.":
        "1. 在配准工具中打开地图。地图自带的控制点会自动加载。\n2. 添加或修正控制点。\n3. 使用“文"
        "件 > 地面控制点另存为”，并保留建议的文件名。\n4. 在此处导出标注。",
    "Downloaded map": "已下载的地图",
    "Download a map first": "请先下载地图",
    "Open in the Georeferencer": "在配准工具中打开",
    "The image is no longer in its folder. Download the map again.":
        "图像已不在其文件夹中。请重新下载地图。",
    "The Georeferencer could not be opened from here. The path of the map was copied: open "
    "Layer > Georeferencer and paste it in Open Raster.":
        "无法从此处打开配准工具。地图路径已复制：请打开“图层 > 配准工具”，并将路径粘贴到“打开栅格"
        "”中。",
    "Choose the points file first.": "请先选择控制点文件。",
    "Annotation saved with {} points. To see it in Allmaps, open viewer.allmaps.org and drag "
    "the file to the address box.":
        "标注已保存，包含 {} 个控制点。要在 Allmaps 中查看，请打开 viewer.allmaps.org，并将文件拖"
        "到地址框中。",
    "The search sends the addresses in the list to annotations.allmaps.org. View online needs "
    "no folder and gets its images from allmaps.xyz.":
        "搜索会将列表中的地址发送到 annotations.allmaps.org。“在线查看”不需要文件夹，图像来自 "
        "allmaps.xyz。",
    "Only for maps stored in Allmaps. Search Allmaps to find them.":
        "仅适用于存储在 Allmaps 中的地图。请在 Allmaps 中搜索。",
    "Filter by name": "按名称筛选",
    "Collection": "合集",
    "The list still shows what was opened before.": "列表仍显示之前打开的内容。",
    "This online map was already in the project.": "此在线地图已在工程中。",
    "The Export points tab now shows this map. To go back to {}, choose it there.":
        "“导出控制点”选项卡现在显示此地图。要返回 {}，请在该选项卡中选择。",
    "Checked with Polynomial 1, because Thin Plate Spline goes through every point.":
        "使用多项式 1 检查，因为薄板样条法会经过所有控制点。",
    "Add more points to see their error. With so few, the transformation goes through all of "
    "them.":
        "请添加更多控制点以查看误差。控制点太少时，变换会经过所有控制点。",
    "The map came with {}, but the export will use {}.": "地图自带的变换为 {}，但导出将使用 {}。",
    "The map came with a transformation that QGIS does not have. The export will use {}.":
        "地图自带的变换是 QGIS 不支持的。导出将使用 {}。",
}
