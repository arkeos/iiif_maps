def classFactory(iface):
    from .plugin import MapGeoreferencer
    return MapGeoreferencer(iface)
