"""Probe whether the old server offers the required local scene."""

from http.client import HTTPConnection
from threading import Thread

from experiments.vitriol.server import LabServer


with LabServer(0) as server:
    thread = Thread(target=server.serve_forever)
    thread.start()
    try:
        http = HTTPConnection("127.0.0.1", server.server_port, timeout=10)
        http.request("GET", "/field")
        response = http.getresponse()
        print("/field", response.status)
        response.read()
        http.close()
    finally:
        server.shutdown()
        thread.join()
    assert response.status == 200
