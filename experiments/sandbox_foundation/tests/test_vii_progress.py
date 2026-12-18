"""HTTP restart authority. A file and its own hash are never a trusted prefix."""

from contextlib import contextmanager
from http.client import HTTPConnection
from threading import Thread

from experiments.vitriol import core, field, server


@contextmanager
def site():
    with server.LabServer(0) as lab:
        thread = Thread(target=lab.serve_forever)
        thread.start()

        def post(action, data):
            connection = HTTPConnection("127.0.0.1", lab.server_port, timeout=75)
            try:
                connection.request(
                    "POST",
                    "/api/field-" + action,
                    data,
                    {"Content-Type": "application/json", "X-Vitriol": "1"},
                )
                response = connection.getresponse()
                return response.status, core.decode(response.read())
            finally:
                connection.close()

        try:
            yield post
        finally:
            lab.shutdown()
            thread.join()


def resume(progress):
    return core.encode(
        {"resume": core.encode(progress).decode(), "pin": progress["sha256"]}
    )


def test_an_untrusted_pause_requires_replay_on_a_new_server():
    spec = field.example()
    for stage in spec["stages"]:
        stage["steps"] = 1
    start = {"spec": spec, "stages": 1, "checkpoint": None}
    with site() as post:
        status, progress = post("advance", core.encode(start))
        assert status == 200, progress
        assert progress["status"] == "PAUSED"
        status, complete = post("advance", resume(progress))
        assert status == 200, complete
        assert complete["status"] == "COMPLETE"
        assert complete["record_json"].encode() == core.encode(field.run(spec))
        start["checkpoint"] = progress["checkpoint"]
        assert post("advance", core.encode(start))[0] == 422
    with site() as post:
        assert post("advance", resume(progress))[0] == 422
        assert post("verify", core.encode(progress)) == (200, progress)
        assert post("advance", resume(progress)) == (200, complete)
        # A refreshed self-hash cannot grant a trusted continuation.
        forged = core.decode(core.encode(progress))
        forged["checkpoint"]["spec"]["dt_s"] *= 2
        assert post("advance", resume(forged))[0] == 422
        forged["sha256"] = core._sha(core.encode(forged["checkpoint"]))
        assert post("verify", core.encode(forged))[0] == 422
        assert post("advance", resume(forged))[0] == 422
