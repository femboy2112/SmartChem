"""Only public example GETs may avoid the expensive scientific worker."""

from http.client import HTTPConnection
from threading import Thread

from experiments.vitriol import server


def test_declarations_preserve_authority_and_distinct_budgets(monkeypatch):
    calls = []

    def refuse(op, *args, **kwargs):
        calls.append(op)
        raise ValueError("solver path")

    monkeypatch.setattr(server, "execute", refuse)
    with server.LabServer(0, local_declarations=True) as http:
        thread = Thread(target=http.serve_forever)
        thread.start()

        def get(path, method="GET", **headers):
            conn = HTTPConnection("127.0.0.1", http.server_port)
            try:
                conn.request(method, "/api/" + path, headers=headers)
                return conn.getresponse().status
            finally:
                conn.close()

        try:
            assert get("demos", Origin="http://example.invalid") == 403
            assert get("demos", "POST", **{"X-Vitriol": "1"}) == 404
            with http.jobs:
                assert get("demos") == 429
            for path in (
                "demos",
                "field-example",
                "field-aqueous",
                "thermal-example",
                "world-catalog",
            ):
                assert get(path) == 200
            assert not calls
            assert get("graph") == 422
            assert calls == ["graph"]
        finally:
            http.shutdown()
            thread.join()
