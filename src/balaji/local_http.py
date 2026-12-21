"""Local HTTP transport bypasses environment proxies and refuses redirects."""

from urllib import error, request


class RefuseRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise error.HTTPError(req.full_url, code, "Local HTTP redirect refused", headers, fp)


def open_local(req: request.Request, timeout: float):
    opener = request.build_opener(request.ProxyHandler({}), RefuseRedirect())
    return opener.open(req, timeout=timeout)
