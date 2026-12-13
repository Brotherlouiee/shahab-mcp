"""Expose unique portal labels for stable references across list reordering."""
from shahab_mcp_core.adapter import GenericBankAdapter


def indexed(result, field):
    grouped = {}
    for item in result.data.get('items', []) if isinstance(result.data, dict) else []:
        label = item.get('title')
        if label and field in item:
            grouped.setdefault(label, set()).add(item[field])
    if isinstance(result.data, dict):
        result.data['unique_ids'] = {
            label: next(iter(ids)) for label, ids in grouped.items()
            if len(ids) == 1 and '.' not in label
        }
    return result


class BankAdapter(GenericBankAdapter):
    def _sitemap(self, refresh=False, limit=100, page_token=None):
        # Expose only configured entry points. Registration performs no HTTP.
        seeds = {}
        for route in ('home', 'services'):
            for url in self._urls(route):
                category = self._category(route, url)
                existing = next((p for p in self.registry.values('pages') if p.get('url') == url), None)
                page = existing or self.registry.put('pages', 'page', url, {
                    'title': route, 'source_route': route, 'category_id': category['category_id'],
                    'node_type': 'page', 'access_status': 'configured_not_fetched',
                    'source_url': url, 'parent_ids': []
                }, 'page_id')
                seeds[route] = page['page_id']
        result = super()._sitemap(refresh, limit, page_token)
        result.data['entry_pages'] = seeds
        return result

    def _categories(self, **kwargs):
        return indexed(super()._categories(**kwargs), 'category_id')

    def _services(self, **kwargs):
        return indexed(super()._services(**kwargs), 'service_id')

    def _documents(self, **kwargs):
        result = super()._documents(**kwargs)
        if isinstance(result.data, dict):
            grouped = {}
            for row in result.data.get('items', []):
                label = row['title'].removesuffix('.pdf')
                grouped.setdefault(label, set()).add(row['document_id'])
            result.data['unique_ids'] = {k: next(iter(v)) for k,v in grouped.items() if len(v)==1}
        return result

    def _branches(self, **kwargs):
        result = super()._branches(**kwargs)
        if result.status == 'not_found' and result.sources:
            result.status = 'partial'
            result.warnings.append('Branch form only or no matching rows. No form submitted.')
        return result

    def _faq(self, **kwargs):
        result = super()._faq(**kwargs)
        if result.status == 'not_found' and result.sources:
            result.status = 'partial'
            result.warnings.append('No verified matching answer in the FAQ index.')
        return result
