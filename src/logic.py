import json
import numpy as np
from scipy.spatial import Delaunay
import warnings
warnings.filterwarnings('ignore')

class StabilizerCalculator:
    def __init__(self, params):
        self.params = params
        self.I_points, self.U_points = self._build_vah()
        # токи нагрузки для крайних значений Rн
        self.In_min = params['U_stab'] / params['R_load_max']
        self.In_max = params['U_stab'] / params['R_load_min']

    def _build_vah(self):
        num_points = self.params.get('num_points', 9)
        if num_points == 2:
            U_stab = self.params['U_stab']
            I1, R1, I2, R2 = self.params['I1'], self.params['R1'], self.params['I2'], self.params['R2']
            I_max = max(self.params['I_stab_max'] * 2.5, I2 * 1.5)
            I_vals = np.linspace(0, I_max, 1000)
            U_vals = np.where(I_vals <= I1, U_stab + I_vals * R1, U_stab + I1 * R1 + (I_vals - I1) * R2)
            return I_vals, U_vals
        else:
            return np.array(self.params['I_points']), np.array(self.params['U_points'])

    def _solve(self, E, R6, Rn):
        R_eq = (R6 * Rn) / (R6 + Rn)
        E_eq = E * Rn / (R6 + Rn)

        I_search = np.linspace(0, max(self.params['I_stab_max'] * 3, E/R6 if R6 > 0 else 1), 2000)
        U_vah = np.interp(I_search, self.I_points, self.U_points)
        U_circuit = E_eq - I_search * R_eq
        idx = np.argmin(np.abs(U_vah - U_circuit))
        Ist, Uout = I_search[idx], U_vah[idx]
        In = Uout / Rn if Rn > 0 else 0
        I6 = Ist + In
        Pr = (I6 ** 2) * R6
        Pst = Ist * Uout
        Ur = E - Uout
        return Ist, Uout, In, Pr, Pst, Ur

    def point_state(self, E, R6):
        failures = set()
        for Rn in [self.params['R_load_min'], self.params['R_load_max']]:
            Ist, Uout, In, Pr, Pst, Ur = self._solve(E, R6, Rn)
            if Pr > self.params['P_ballast_max']:
                failures.add('Pb.max')
            if Ist > self.params['I_stab_max']:
                failures.add('Iст.max')
            if Ist < self.params['I_stab_min']:
                failures.add('Iст.min')
            if abs(Uout - self.params['U_stab']) > (self.params['U_stab'] * self.params['dUh']):
                failures.add('dUh')
            if Pst > self.params['P_stab_max']:
                failures.add('Pст.max')
            if Ur > self.params['U_ballast_max']:
                failures.add('Uб.max')
        return list(failures)


def run_calculation(params):
    """
    Выполняет расчёт по переданному словарю параметров и сохраняет graph_data.json.
    """
    calc = StabilizerCalculator(params)

    E_min_plot = params['E_min'] * 0.5
    E_max_plot = params['E_max'] * 1.2
    R_min_plot = params['R_ballast_min'] * 0.2
    R_max_plot = params['R_ballast_max'] * 1.2

    E_vals = np.linspace(E_min_plot, E_max_plot, 60)
    R_vals = np.linspace(R_min_plot, R_max_plot, 60)
    E_grid, R_grid = np.meshgrid(E_vals, R_vals)
    points = np.column_stack((E_grid.ravel(), R_grid.ravel()))

    all_raw_states = [calc.point_state(e, r) for e, r in points]

    unique_combinations = []
    for state in all_raw_states:
        if state and state not in unique_combinations:
            unique_combinations.append(state)

    letters = "BCGIJQR SXИШbM"
    failure_types = []
    state_to_code = {tuple([]): 0}
    for i, combo in enumerate(unique_combinations):
        code = i + 1
        letter = letters[i] if i < len(letters) else f"Z{i}"
        failure_types.append({
            'code': code,
            'letter': letter,
            'description': f"Отказ: {', '.join(combo)}",
            'parameters': combo
        })
        state_to_code[tuple(combo)] = code

    state_codes = np.array([state_to_code[tuple(s)] for s in all_raw_states])

    tri = Delaunay(points)
    triangle_states = [int(np.bincount(state_codes[simp]).argmax()) for simp in tri.simplices]

    out_data = {
        'triangles': (points[tri.simplices]).tolist(),
        'states': triangle_states,
        'failure_types': failure_types,
        'params': params
    }

    with open('graph_data.json', 'w', encoding='utf-8') as f:
        json.dump(out_data, f, indent=2, ensure_ascii=False)

    print(f"Расчет завершен. Найдено {len(failure_types)} зон отказов.")


# Старая main() для совместимости, если запускаем скрипт отдельно
def main():
    with open('params.json', 'r', encoding='utf-8') as f:
        params = json.load(f)
    run_calculation(params)

if __name__ == '__main__':
    main()