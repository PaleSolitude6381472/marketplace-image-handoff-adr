import io
import json
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError

import pytest

from infrai_client import InfraiClient


@pytest.mark.parametrize("headers, expected_delay", [({"Retry-After": "2"}, 2.0), ({}, 0.5)])
def test_http_429_retries(headers, expected_delay):
    failure = HTTPError("https://api.infrai.cc/test", 429, "rate limited", headers,
                        io.BytesIO(json.dumps({"ok": False, "error": {"code": "RATE_LIMITED"}}).encode()))
    response = MagicMock()
    response.__enter__.return_value = response
    response.status = 200
    response.read.return_value = b'{"ok": true, "data": {"retried": true}}'
    with patch("infrai_client.request.urlopen", side_effect=[failure, response]) as send, patch("infrai_client.time.sleep") as sleep:
        assert InfraiClient(api_key="test")._call("GET", "/test") == {"retried": True}
    assert send.call_count == 2
    sleep.assert_called_once_with(expected_delay)
