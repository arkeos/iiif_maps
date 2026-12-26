def classFactory(iface):
    from .plugin import IiifGeorefBridge
    return IiifGeorefBridge(iface)
