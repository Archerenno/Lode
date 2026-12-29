"""Settings shared by the valuation models."""

# Fraction taken off an estimated value to get the buy price (0.30 = 30%).
MARGIN_OF_SAFETY = 0.30

# Discounted cash flow model, as fractions (0.10 = 10%).
# Yearly growth of free cash flow over the projected years.
DCF_GROWTH_RATE = 0.10
# Yearly return asked for, used to discount future cash flow.
DCF_DISCOUNT_RATE = 0.15
# Yearly growth forever after the projected years. Keep below the discount rate.
DCF_TERMINAL_GROWTH_RATE = 0.025
