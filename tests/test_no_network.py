import socket

import pytest
from curl_cffi import requests as curl_requests


@pytest.mark.parametrize("request_something", [
    lambda: curl_requests.Session().get("https://example.invalid"),
    lambda: socket.socket().connect(("127.0.0.1", 9)),
])
def test_network_is_blocked(request_something):
    with pytest.raises(pytest.fail.Exception, match="use the network"):
        request_something()
