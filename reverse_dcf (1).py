def bisection_search(valuation_function, lower, upper, target):

    lower_value = valuation_function(lower)
    upper_value = valuation_function(upper)

    if lower_value is None or upper_value is None:
        return None, None

    if target < min(lower_value, upper_value) or target > max(lower_value, upper_value):
        return None, None

    increasing = upper_value > lower_value

    for _ in range(100):
        midpoint = (lower + upper) / 2

        implied_value = valuation_function(midpoint)

        if abs(implied_value - target) < 0.0001:
            return midpoint, implied_value

        if increasing:
            if implied_value > target:
                upper = midpoint
            else:
                lower = midpoint
        else:
            if implied_value > target:
                lower = midpoint
            else:
                upper = midpoint

    return None, None

