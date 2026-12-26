import investing_PH as ip

# Growth of 15% equals the 15% discount rate, so they cancel:
#   present value = EPS * P/E = 2 * 10 = 20.00
#   buy price     = 20.00 * 0.70       = 14.00


def run(price):
    return ip.run("X", ttm_eps=2, expected_1y_growth=0.15, curr_price=price,
                  trailing_PE=10)


def test_passes_below_the_buy_price():
    assert run(13.99) == 1


def test_fails_above_the_buy_price():
    assert run(14.01) == 0
