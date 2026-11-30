"""Shared HTTPS helper."""
import functools
import os
import ssl


@functools.lru_cache(maxsize=1)
def ssl_ctx():
    """Verified TLS even on python.org builds of macOS Python, which ship without root certificates."""
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        pass
    ctx = ssl.create_default_context()
    if not ctx.get_ca_certs() and os.path.exists("/etc/ssl/cert.pem"):
        ctx.load_verify_locations("/etc/ssl/cert.pem")
    return ctx
