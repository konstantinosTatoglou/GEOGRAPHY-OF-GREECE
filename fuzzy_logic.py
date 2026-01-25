import numpy as np
import skfuzzy as fuzz
from skfuzzy import control as ctrl


def classify_user(score, time_taken):
    # Είσοδος με κλίμακα από 0 έως 6 και βήμα 1
    score_input = ctrl.Antecedent(np.arange(0, 7, 1), 'score')
    # Είσοδος με κλίμακα από 0 έως 1000 και βήμα 1
    time_input = ctrl.Antecedent(np.arange(0, 1001, 1), 'time')  # Time in seconds

    # Έξοδος με κλίμακα από 0 έως 100 και βήμα 1
    level_output = ctrl.Consequent(np.arange(0, 101, 1), 'level')

    # Ορισμός ασαφών συνόλων και συναρτήσεων συμμετοχής για το score_input
    score_input['low'] = fuzz.trimf(score_input.universe, [0, 0, 3])
    score_input['medium'] = fuzz.trimf(score_input.universe, [1, 3, 5])
    score_input['high'] = fuzz.trimf(score_input.universe, [3, 6, 6])

    # Ορισμός ασαφών συνόλων και συναρτήσεων συμμετοχής για το time_input
    time_input['short'] = fuzz.trimf(time_input.universe, [0, 20, 40])
    time_input['medium'] = fuzz.trimf(time_input.universe, [20, 40, 70])
    time_input['long'] = fuzz.trimf(time_input.universe, [40, 80, 1000])

    # Ορισμός ασαφών συνόλων και συναρτήσεων συμμετοχής για το level_output
    level_output['low'] = fuzz.trimf(level_output.universe, [0, 0, 40])
    level_output['medium'] = fuzz.trimf(level_output.universe, [30, 50, 70])
    level_output['high'] = fuzz.trimf(level_output.universe, [60, 100, 100])

    # Ορισμός ασαφών κανόνων
    rule1 = ctrl.Rule(score_input['low'] & time_input['short'], level_output['low'])
    rule2 = ctrl.Rule(score_input['low'] & time_input['medium'], level_output['low'])
    rule3 = ctrl.Rule(score_input['low'] & time_input['long'], level_output['low'])
    rule4 = ctrl.Rule(score_input['medium'] & time_input['short'], level_output['medium'])
    rule5 = ctrl.Rule(score_input['medium'] & time_input['medium'], level_output['medium'])
    rule6 = ctrl.Rule(score_input['medium'] & time_input['long'], level_output['medium'])
    rule7 = ctrl.Rule(score_input['high'] & time_input['short'], level_output['high'])
    rule8 = ctrl.Rule(score_input['high'] & time_input['medium'], level_output['high'])
    rule9 = ctrl.Rule(score_input['high'] & time_input['long'], level_output['medium'])

    # Δημιουργία συστήματος ελέγχου
    level_ctrl = ctrl.ControlSystem([rule1, rule2, rule3, rule4, rule5, rule6, rule7, rule8, rule9])
    level_sim = ctrl.ControlSystemSimulation(level_ctrl)

    # Εισαγωγή τιμών στις μεταβλητές
    level_sim.input['score'] = score
    level_sim.input['time'] = time_taken

    # Υπολογισμός αποτελέσματος
    level_sim.compute()
    level = level_sim.output['level']

    # Ταξινόμηση
    if level <= 40:
        classification = 'low'
    elif 40 < level <= 70:
        classification = 'medium'
    else:
        classification = 'high'

    # Λεξικό που περιέχει τους βαθμούς συμμετοχής
    reasons = {
        'score': {
            'low': fuzz.interp_membership(score_input.universe, score_input['low'].mf, score),
            'medium': fuzz.interp_membership(score_input.universe, score_input['medium'].mf, score),
            'high': fuzz.interp_membership(score_input.universe, score_input['high'].mf, score)
        },
        'time': {
            'short': fuzz.interp_membership(time_input.universe, time_input['short'].mf, time_taken),
            'medium': fuzz.interp_membership(time_input.universe, time_input['medium'].mf, time_taken),
            'long': fuzz.interp_membership(time_input.universe, time_input['long'].mf, time_taken)
        },
        'final_level': level
    }

    return classification, reasons


if __name__ == "__main__":
    # Test της συνάρτησης the classify_user
    score = 4
    time_taken = 30
    classification, reasons = classify_user(score, time_taken)
    print(f"Ο χρήστης με score {score} and χρόνο {time_taken} δευτερόλεπτα κατατάσσεται ως: {classification}")
    print(f"Reasons: {reasons}")
