from .adapter_base import AdapterBase
from .catalog import CatalogMixin
from .content import ContentMixin

class GenericBankAdapter(AdapterBase, CatalogMixin, ContentMixin):
    """Read-only adapter using profile routes and selectors; bank rules live in the profile."""
    pass
