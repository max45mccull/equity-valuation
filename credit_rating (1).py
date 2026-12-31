credit_weights = {
    "int_coverage": 0.30,
    "fcff_debt": 0.30,
    "net_lev": 0.20,
    "current_ratio": 0.10,
    "ebitda_margin": 0.10
}

credit_spreads = {
    "AAA": .0050,
    "AA": .0075,
    "A": .0110,
    "BBB": .0175,
    "BB": .0300,
    "B": .0500,
    "CCC": .0900
}


def score_interest_coverage(int_coverage):
    if int_coverage is None:
        return 7
    elif int_coverage >= 15:
        return 7
    elif int_coverage >= 10:
        return 6
    elif int_coverage >= 6:
        return 5
    elif int_coverage >= 3:
        return 4
    elif int_coverage >= 2:
        return 3
    elif int_coverage >= 1:
        return 2
    else:
        return 1

def score_fcff_debt(fcff_debt):
    if fcff_debt is None:
        return 7
    elif fcff_debt >= 0.50:
        return 7
    elif fcff_debt >= 0.35:
        return 6
    elif fcff_debt >= 0.25:
        return 5
    elif fcff_debt >= 0.15:
        return 4
    elif fcff_debt >= 0.10:
        return 3
    elif fcff_debt >= 0.05:
        return 2
    else:
        return 1

def score_net_leverage(net_lev):
    if net_lev is None:
        return 1
    elif net_lev <= 0.5:
        return 7
    elif net_lev <= 1.0:
        return 6
    elif net_lev <= 2.0:
        return 5
    elif net_lev <= 3.0:
        return 4
    elif net_lev <= 4.0:
        return 3
    elif net_lev <= 6.0:
        return 2
    else:
        return 1

def score_current_ratio(current_ratio):
    if current_ratio is None:
        return 7
    elif current_ratio >= 2.5:
        return 7
    elif current_ratio >= 2.0:
        return 6
    elif current_ratio >= 1.5:
        return 5
    elif current_ratio >= 1.2:
        return 4
    elif current_ratio >= 1.0:
        return 3
    elif current_ratio >= 0.8:
        return 2
    else:
        return 1

def score_ebitda_margin(ebitda_margin):
    if ebitda_margin >= 0.30:
        return 7
    elif ebitda_margin >= 0.25:
        return 6
    elif ebitda_margin >= 0.20:
        return 5
    elif ebitda_margin >= 0.15:
        return 4
    elif ebitda_margin >= 0.10:
        return 3
    elif ebitda_margin >= 0.05:
        return 2
    else:
        return 1


def calculate_credit_score(int_coverage, fcff_debt, net_lev, current_ratio, ebitda_margin):

    credit_scores = {
    "int_coverage": score_interest_coverage(int_coverage),
    "fcff_debt": score_fcff_debt(fcff_debt),
    "net_lev": score_net_leverage(net_lev),
    "current_ratio": score_current_ratio(current_ratio),
    "ebitda_margin": score_ebitda_margin(ebitda_margin)
    }

    score = 0

    for key in credit_scores:
        score += (credit_scores[key] * credit_weights[key])

    return round(score, 2)

def assign_credit_rating(score):
    if score >= 6.50:
        return "AAA"
    elif score >= 5.50:
        return "AA"
    elif score >= 4.50:
        return "A"
    elif score >= 3.50:
        return "BBB"
    elif score >= 2.50:
        return "BB"
    elif score >= 1.50:
        return "B"
    else:
        return "CCC"

def apply_rating_caps(score, int_coverage, ebitda, debt, net_lev):
    if int_coverage is not None and int_coverage < 1:
        score = (min(3.00, score))
    if ebitda <= 0 and debt > 0:
        score = (min(2.00, score))
    if net_lev is not None and net_lev > 6:
        score = (min(3.00, score))

    return score


