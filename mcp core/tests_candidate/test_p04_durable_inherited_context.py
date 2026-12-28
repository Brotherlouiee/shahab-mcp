"""P04 regression for actual inherited Host signature (no network or DB)."""
import threading
import unittest
from unittest.mock import patch
from test_host_authority import Host
from p16_durable_host import DurableHost


class DurableInheritedContext(unittest.TestCase):
    def test_existing_host_dispatch_accepts_default_scope_keywords(self):
        h=object.__new__(DurableHost);h.lock=threading.RLock()
        with patch.object(Host,"_handle",return_value=False) as base:
            self.assertFalse(Host.handle(h,"offline-owner","open_flow",{}))
            base.assert_called_once_with("offline-owner","open_flow",{},catalog_context=None,selected_context=None)

    def test_trusted_scope_keywords_forward_to_existing_validator(self):
        h=object.__new__(DurableHost);h.lock=threading.RLock()
        a=("catalog",);b={"selected":"context"}
        with patch.object(Host,"_handle",return_value=False) as base:
            self.assertFalse(Host.handle(h,"offline-owner","open_flow",{},catalog_context=a,selected_context=b))
            base.assert_called_once_with("offline-owner","open_flow",{},catalog_context=a,selected_context=b)
