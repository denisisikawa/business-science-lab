"""Check the published synthetic FP&A snapshot offline, without an AI endpoint."""
from html.parser import HTMLParser
from copy import deepcopy
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / 'docs/fpa-variance/index.html'
REFERENCE = PAGE.parent / 'evidence-reference.json'
SOURCE_URL = ('https://github.com/denisisikawa/orcamento-ia-databricks/blob/'
              'bec5160083af0833b732df63859c71534833d73b/results/part-one.json')
MONEY = {'actual_cents', 'budget_cents', 'variance_cents', 'explained_cents', 'unexplained_cents'}
EXPECTED = {'original': (5_940_000, 0), 'sem_evidencia': (5_340_000, 600_000)}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def strict_json(text):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, 'Duplicate JSON key: ' + key)
            result[key] = value
        return result

    def constant(value):
        raise ValueError('Non-finite JSON constant: ' + value)

    return json.loads(text, object_pairs_hook=pairs, parse_constant=constant)


class SnapshotReader(HTMLParser):
    def __init__(self):
        super().__init__()
        self.blocks = []
        self.links = []
        self.current = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'a':
            self.links.append(attrs.get('href'))
        if tag == 'script' and attrs.get('id') == 'source':
            require(attrs.get('type') == 'application/json', 'Source must be a JSON data block')
            require('src' not in attrs, 'Source must be embedded, not an external script')
            self.current = []
            self.blocks.append(self.current)

    def handle_data(self, text):
        if self.current is not None:
            self.current.append(text)

    def handle_endtag(self, tag):
        if tag == 'script':
            self.current = None


def cents(value):
    # bool and float can compare equal to integers in Python; reject them explicitly.
    require(type(value) is int and 0 <= value <= 2**53 - 1,
            'Money must be nonnegative integer cents within the JavaScript safe range')
    return value


def rows_total(rows, explained):
    require(type(rows) is list, 'Evidence must be an array')
    ids, items, total = set(), set(), 0
    for row in rows:
        keys = {'item', 'variance_cents'} | ({'id', 'classification'} if explained else set())
        require(type(row) is dict and set(row) == keys, 'Unexpected evidence fields')
        item = row['item']
        require(type(item) is str and item.strip() and item == item.strip(), 'Invalid item label')
        require(item not in items, 'Duplicate evidence item')
        items.add(item)
        if explained:
            key = row['id']
            require(type(key) is str and key.strip() and key == key.strip(), 'Invalid evidence identifier')
            require(key not in ids, 'Duplicate evidence identifier')
            ids.add(key)
            require(row['classification'] in ('pontual', 'recorrente'), 'Invalid classification')
        total += cents(row['variance_cents'])
    return total, items


def validate_snapshot(snapshot):
    keys = {'cases', 'csv_sha256', 'currency', 'execution', 'month', 'notebook_sha256',
            'package', 'schema_version', 'source'}
    require(type(snapshot) is dict and set(snapshot) == keys, 'Unexpected snapshot fields')
    require(type(snapshot['schema_version']) is int and snapshot['schema_version'] == 1,
            'Unsupported schema version')
    require((snapshot['currency'], snapshot['month'], snapshot['package'], snapshot['source'])
            == ('BRL', '2026-07', 'Software', 'synthetic fixture'), 'Unexpected financial scope')
    require(snapshot['execution'] == 'local notebook; no model endpoint', 'Unexpected execution claim')
    for name in ('csv_sha256', 'notebook_sha256'):
        require(type(snapshot[name]) is str and re.fullmatch('[0-9a-f]{64}', snapshot[name]),
                'Invalid source fingerprint')
    cases = snapshot['cases']
    require(type(cases) is dict and set(cases) == set(EXPECTED), 'Unexpected scenarios')
    for name, case in cases.items():
        require(type(case) is dict and set(case) == MONEY | {'evidence', 'unexplained_items'},
                'Unexpected case fields')
        for field in MONEY:
            cents(case[field])
        require(case['actual_cents'] - case['budget_cents'] == case['variance_cents'],
                'Actual minus budget does not reconcile')
        explained, known_items = rows_total(case['evidence'], True)
        unknown, unknown_items = rows_total(case['unexplained_items'], False)
        require(not known_items & unknown_items, 'An item is both explained and unexplained')
        require(explained == case['explained_cents'] and unknown == case['unexplained_cents'],
                'Evidence lines do not reconcile to subtotals')
        require(explained + unknown == case['variance_cents'], 'Subtotals do not reconcile to variance')
        # Financial expectations are independent of the copied JSON and of rendered prose.
        require((case['actual_cents'], case['budget_cents'], case['variance_cents'])
                == (10_540_000, 4_600_000, 5_940_000), 'Changed July financial baseline')
        require((explained, unknown) == EXPECTED[name], 'Changed evidence coverage')
    return snapshot


def validate_document(html, reference):
    validate_snapshot(reference)
    reader = SnapshotReader()
    reader.feed(html)
    reader.close()
    require(len(reader.blocks) == 1, 'Expected exactly one source JSON block')
    snapshot = validate_snapshot(strict_json(''.join(reader.blocks[0])))
    require(SOURCE_URL in reader.links, 'Missing immutable source reference')
    def canonical(data):
        data = deepcopy(data)
        for case in data['cases'].values():
            case['evidence'].sort(key=lambda row: row['id'])
            case['unexplained_items'].sort(key=lambda row: row['item'])
        return data

    require(canonical(snapshot) == canonical(reference), 'Published snapshot differs from the pinned reference')
    return snapshot


def main():
    validate_document(PAGE.read_text(encoding='utf-8'), strict_json(REFERENCE.read_text(encoding='utf-8')))
    print('PASS: two FP&A snapshots match the pinned source and independent financial expectations')
    print('PASS: exact cents, evidence subtotals and missing-note reconciliation; offline only')


if __name__ == '__main__':
    main()
