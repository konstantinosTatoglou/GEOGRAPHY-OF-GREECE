import numpy as np
import skfuzzy as fuzz
import matplotlib.pyplot as plt
from skfuzzy import control as ctrl

def plot_fuzzy_membership():
    # Είσοδος με κλίμακα από 0 έως 6 και βήμα 1
    score_input = ctrl.Antecedent(np.arange(0, 7, 1), 'score')
    # Είσοδος με κλίμακα από 0 έως 1000 και βήμα 1
    time_input = ctrl.Antecedent(np.arange(0, 1001, 1), 'time')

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

    # Visualize these universes and membership functions
    fig, (ax0, ax1, ax2) = plt.subplots(ncols=3, figsize=(18, 6))

    ax0.plot(score_input.universe, score_input['low'].mf, 'b', linewidth=1.5, label='low')
    ax0.plot(score_input.universe, score_input['medium'].mf, 'g', linewidth=1.5, label='medium')
    ax0.plot(score_input.universe, score_input['high'].mf, 'r', linewidth=1.5, label='high')
    ax0.set_title('score_input')
    ax0.legend()

    ax1.plot(time_input.universe, time_input['short'].mf, 'b', linewidth=1.5, label='short')
    ax1.plot(time_input.universe, time_input['medium'].mf, 'g', linewidth=1.5, label='medium')
    ax1.plot(time_input.universe, time_input['long'].mf, 'r', linewidth=1.5, label='long')
    ax1.set_title('time_input')
    ax1.legend()

    ax2.plot(level_output.universe, level_output['low'].mf, 'b', linewidth=1.5, label='low')
    ax2.plot(level_output.universe, level_output['medium'].mf, 'g', linewidth=1.5, label='medium')
    ax2.plot(level_output.universe, level_output['high'].mf, 'r', linewidth=1.5, label='high')
    ax2.set_title('level_output')
    ax2.legend()

    plt.tight_layout()
    plt.show()

if __name__ == "__main__":
    plot_fuzzy_membership()
