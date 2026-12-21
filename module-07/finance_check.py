"""Reproduce Module 7 calculations. All monetary inputs in RUB thousands."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Year:
    tangible: int
    other_noncurrent: int
    stock: int
    cash: int
    other_current: int
    assets: int
    equity: int
    long_loans: int
    other_long: int
    short_loans: int
    payable: int
    other_short: int
    sales: int
    profit: int
    operating: int
    investment: int
    financing: int

    def calculate(self):
        ca = self.stock + self.cash + self.other_current
        cl = self.short_loans + self.payable + self.other_short
        assert self.tangible + self.other_noncurrent + ca == self.assets
        assert abs(self.equity + self.long_loans + self.other_long + cl - self.assets) <= 1  # displayed thousand-ruble lines
        return (ca, cl, ca - cl, ca / cl, self.cash / cl,
                self.equity / self.assets, self.profit / self.sales,
                (self.long_loans + self.short_loans) / self.equity)

y24 = Year(45835, 0, 11, 9983, 1626, 57455, 24338, 0, 30122, 0, 2933, 63,
           24381, 11771, 12425, -3903, -646)
y25 = Year(105210, 108, 6, 144, 1036, 106504, 32449, 39000, 29542, 3000, 2406, 107,
           30524, 7675, 12749, -64588, 42000)
assert y24.cash + y25.operating + y25.investment + y25.financing == y25.cash
assert y24.calculate()[2] == 8624 and y25.calculate()[2] == -4327
for year, row in [(2024, y24), (2025, y25)]:
    print(year, *(round(n, 4) for n in row.calculate()))
print('Sales growth, %:', round(100 * (y25.sales / y24.sales - 1), 2))
print('Profit change, %:', round(100 * (y25.profit / y24.profit - 1), 2))
alerts = round(10_000 * 0.0052)
cost = 80_000 + alerts * (4000 + 20 / 60 * 1500)
assert alerts == 52 and cost == 314000
print('Scenario cost in RUB:', round(cost), 'alerts:', alerts)
