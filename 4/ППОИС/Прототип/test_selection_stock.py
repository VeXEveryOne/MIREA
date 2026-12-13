"""Regressions for the stock budget shown in the coursework flowchart."""
from dataclasses import replace
from datetime import datetime, timezone
from decimal import Decimal
import unittest

from domain import Component, DomainError, Offer, Slot, resolve


class SelectionStockTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,12,12,tzinfo=timezone.utc)
        self.component=Component('ram','memory','RAM-16','RAM',Decimal('.1'))
        self.cheap=Offer('offer-a','ram','SUP-A',Decimal(100),5,self.now)

    def select(self,slots,offers=None):
        return resolve(slots,[self.component],offers or [self.cheap],self.now)

    def test_repeated_offer_cannot_reuse_the_same_stock(self):
        with self.assertRaises(DomainError):
            self.select([Slot(1,3,group_id='memory'),Slot(2,3,group_id='memory')])

    def test_second_position_can_use_another_offer(self):
        alternative=replace(self.cheap,id='offer-b',unit_price_rub=Decimal(110))
        rows=self.select([Slot(1,3,group_id='memory'),Slot(2,3,group_id='memory')],[alternative,self.cheap])
        self.assertEqual([r.offer.id for r in rows],['offer-a','offer-b'])

    def test_group_and_exact_position_share_the_offer_budget(self):
        rows=self.select([Slot(1,2,group_id='memory'),Slot(2,3,requested_component_id='ram')])
        self.assertEqual(sum(r.slot.quantity for r in rows),5)
        self.assertEqual(self.cheap.stock,5)  # No reservation or supplier mutation.

    def test_input_order_does_not_change_selection_priority(self):
        alternative=replace(self.cheap,id='offer-b',unit_price_rub=Decimal(110))
        slots=[Slot(1,3,group_id='memory'),Slot(2,3,group_id='memory')]
        first=self.select(slots,[self.cheap,alternative])
        second=self.select(reversed(slots),[alternative,self.cheap])
        self.assertEqual(first,second)


if __name__=='__main__':
    unittest.main()
