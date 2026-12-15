"""Reject structural corruption before computing revenue-assurance results."""
import csv
import json
import re
import tempfile
import unittest
from pathlib import Path

from simulator import generate
from sandbox_engine import reconcile

class InputContractTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.reset()

    def reset(self):
        generate(self.root, customers=2, months=2, seed=42, anomaly_rate=0)

    def edit(self, name, change):
        path = self.root / (name+'.csv')
        with path.open(newline='',encoding='utf-8') as stream:
            reader=csv.DictReader(stream)
            fields=reader.fieldnames
            rows=list(reader)
        change(rows)
        with path.open('w',newline='',encoding='utf-8') as stream:
            writer=csv.DictWriter(stream,fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)

    def invalid(self, table, change, reason):
        self.reset()
        self.edit(table,change)
        with self.assertRaisesRegex(ValueError,reason):
            reconcile(self.root)

    def test_duplicate_keys_are_rejected_not_overwritten(self):
        for table in ('products','contract_items','service_usage','invoice_items'):
            with self.subTest(table=table):
                self.invalid(table,lambda rows:rows.append(rows[0].copy()),'duplicate_key')

    def test_invoice_id_and_item_period_are_independently_unique(self):
        self.invalid('invoice_items',lambda rows:rows[1].update(invoice_item_id=rows[0]['invoice_item_id']),'duplicate_key_invoice_item_id')
        self.invalid('invoice_items',lambda rows:rows.append(dict(rows[0],invoice_item_id='new-invoice-id')),'duplicate_key_item_id_period')

    def test_parent_references_fail_clearly(self):
        cases=[('contract_items',{'product_id':'unknown'},'unknown_product'),
               ('service_usage',{'item_id':'unknown'},'unknown_item'),
               ('invoice_items',{'item_id':'unknown'},'unknown_item')]
        for table,change,reason in cases:
            with self.subTest(table=table):
                self.invalid(table,lambda rows:rows[0].update(change),reason)

    def test_invoice_without_usage_evidence_cannot_be_silently_ignored(self):
        self.invalid('invoice_items',lambda rows:rows[0].update(period='2025-03'),'missing_usage_evidence')

    def test_periods_must_be_real_months(self):
        for table in ('service_usage','invoice_items'):
            for value in ('2025-13','2025-1','0000-01','2025-01-01'):
                with self.subTest(table=table,value=value):
                    self.invalid(table,lambda rows:rows[0].update(period=value),'invalid_period')

    def test_money_and_quantities_have_explicit_integer_domains(self):
        cases=[('contract_items','unit_price_cents','1.5','invalid_unit_price'),
               ('contract_items','unit_price_cents','-1','invalid_unit_price'),
               ('contract_items','unit_price_cents','0','nonpositive_unit_price'),
               ('contract_items','quantity','0','nonpositive_quantity'),
               ('contract_items','quantity','NaN','invalid_quantity'),
               ('products','unit_price_cents','0','nonpositive_unit_price'),
               ('service_usage','delivered_quantity','-1','invalid_delivered'),
               ('invoice_items','billed_cents','1.00','invalid_billed'),
               ('invoice_items','billed_cents','-1','invalid_billed')]
        for table,field,value,reason in cases:
            with self.subTest(table=table,field=field,value=value):
                self.invalid(table,lambda rows:rows[0].update({field:value}),reason)

    def test_missing_attributes_and_invalid_models_fail(self):
        self.invalid('products',lambda rows:rows[0].update(billing_model='other'),'invalid_billing_model')
        self.invalid('contract_items',lambda rows:rows[0].update(contract_id=' '),'missing_contract_id')
        self.invalid('contract_items',lambda rows:rows[0].update(item_id=' padded '),'noncanonical_item_id')

    def test_csv_headers_and_shape_fail_even_without_facts(self):
        cases=[('item_id,period\n','invalid_headers'),
               ('item_id,period,delivered_quantity,period\n','invalid_headers'),
               ('item_id,period,delivered_quantity\nitem,2025-01\n','malformed_csv_row'),
               ('item_id,period,delivered_quantity\nitem,2025-01,1,extra\n','malformed_csv_row')]
        for content,reason in cases:
            with self.subTest(reason=reason,content=content):
                self.reset()
                (self.root/'service_usage.csv').write_text(content,encoding='utf-8')
                with self.assertRaisesRegex(ValueError,reason):
                    reconcile(self.root)

    def test_missing_billing_and_zero_charge_remain_business_findings(self):
        self.edit('invoice_items',lambda rows:rows.pop(0))
        result=reconcile(self.root)
        self.assertEqual(len(result['rows']),1)
        self.assertEqual(result['rows'][0]['defect'],'MISSING_BILLING')
        self.reset()
        self.edit('invoice_items',lambda rows:rows[0].update(billed_cents='0'))
        result=reconcile(self.root)
        self.assertEqual(len(result['rows']),1)
        self.assertEqual(result['rows'][0]['defect'],'UNDERBILLING')
        self.assertGreater(result['rows'][0]['gap'],0)

    def test_customer_and_contract_keys_are_unique(self):
        for table in ('customers','contracts'):
            with self.subTest(table=table):
                self.invalid(table,lambda rows:rows.append(rows[0].copy()),'duplicate_key')

    def test_contract_customer_reference_is_required(self):
        self.invalid('contracts',lambda rows:rows[0].update(customer_id='unknown'),'unknown_customer')
        self.invalid('contracts',lambda rows:rows[0].update(customer_id=' padded '),'noncanonical_customer_id')

    def test_contract_item_reference_is_required(self):
        self.invalid('contract_items',lambda rows:rows[0].update(contract_id='unknown'),'unknown_contract')

    def test_contract_months_are_valid(self):
        for field in ('start_period','end_period'):
            for value in ('2025-13','2025-1','0000-01','2025-01-01'):
                with self.subTest(field=field,value=value):
                    self.invalid('contracts',lambda rows:rows[0].update({field:value}),'invalid_'+field)

    def test_reversed_contract_range_fails(self):
        self.invalid('contracts',lambda rows:rows[0].update(start_period='2025-03',end_period='2025-01'),'invalid_period_range')

    def test_usage_before_contract_start_fails(self):
        self.invalid('contracts',lambda rows:rows[0].update(start_period='2025-02'),'outside_contract_period')

    def test_usage_after_contract_end_fails(self):
        self.invalid('contracts',lambda rows:rows[0].update(end_period='2025-01'),'outside_contract_period')

    def test_single_month_contract_includes_its_boundary(self):
        # Restrict the complete fixture to January; both ends are inclusive.
        self.edit('contracts',lambda rows:[row.update(start_period='2025-01',end_period='2025-01') for row in rows])
        for table in ('service_usage','invoice_items'):
            self.edit(table,lambda rows:rows.__setitem__(slice(None),[row for row in rows if row['period']=='2025-01']))
        result=reconcile(self.root)
        self.assertGreater(result['expected'],0)
        self.assertEqual(result['actual'],result['expected'])
        self.assertEqual(result['rows'],[])

    def zero_metered_case(self, keep_invoice):
        with (self.root/'contract_items.csv').open(newline='',encoding='utf-8') as stream:
            item=next(csv.DictReader(stream))
        item_id,product_id,period=item['item_id'],item['product_id'],'2025-01'
        self.edit('products',lambda rows:[r.update(billing_model='metered') for r in rows if r['product_id']==product_id])
        self.edit('service_usage',lambda rows:[r.update(delivered_quantity='0') for r in rows if r['item_id']==item_id and r['period']==period])
        def invoice_change(rows):
            if keep_invoice:
                for r in rows:
                    if r['item_id']==item_id and r['period']==period:
                        r['billed_cents']='0'
            else:
                rows[:]=[r for r in rows if (r['item_id'],r['period'])!=(item_id,period)]
        self.edit('invoice_items',invoice_change)
        result=reconcile(self.root)
        self.assertEqual(result['expected'],result['actual'])
        self.assertEqual(result['rows'],[])
        with (self.root/'service_usage.csv').open(newline='',encoding='utf-8') as stream:
            received=len(list(csv.DictReader(stream)))
        return result,received

    def test_zero_metered_usage_without_invoice_counts_as_processed(self):
        result,received=self.zero_metered_case(keep_invoice=False)
        self.assertEqual(result['events'],received)

    def test_zero_metered_usage_with_zero_invoice_counts_once(self):
        result,received=self.zero_metered_case(keep_invoice=True)
        self.assertEqual(result['events'],received)

    def test_local_and_browser_sources_are_identical(self):
        project=Path(__file__).resolve().parents[1]
        html=(project.parent/'docs/revenueguard-sandbox/index.html').read_text(encoding='utf-8')
        for constant,filename in [('ENGINE','sandbox_engine.py'),('SOURCE','simulator.py')]:
            with self.subTest(source=constant):
                match=re.search(r'const\s+'+constant+r'\s*=\s*',html)
                self.assertIsNotNone(match)
                embedded,_=json.JSONDecoder().raw_decode(html[match.end():])
                self.assertEqual(embedded,(project/filename).read_text(encoding='utf-8'))

if __name__=='__main__':
    unittest.main()
