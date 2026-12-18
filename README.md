# Kaiwu Community

<img src="https://img.shields.io/badge/Python-3.10%2B-blue" alt="Python Version"> <img src="https://img.shields.io/badge/License-Apache%202.0-green" alt="License">

**Language**: [中文](https://github.com/qboson/kaiwu_community/blob/main/README_ZH.md) | [English](https://github.com/qboson/kaiwu_community/blob/main/README.md)

---

Kaiwu Community is a Python development toolkit designed specifically for QUBO (Quadratic Unconstrained Binary Optimization) problems, providing rapid modeling, flexible extension, and efficient solving capabilities.

## Installation

```bash
pip install kaiwu_community
```

**Requirements:**
* Python 3.10.x
* Make (for development builds)
* Virtualenv (optional, for environment isolation)

For more installation information, please refer to the [Installation Documentation](https://kaiwu-community.readthedocs.io/zh-cn/latest/source/getting_started/sdk_installation_instructions.html).

---

## Quick Start

### Learning Resources

* [Kaiwu SDK Help Center](https://kaiwu-community.readthedocs.io/zh-cn/latest/index.html) - View detailed documentation and learn QUBO modeling and solving
* [Example Code](https://github.com/qboson/kaiwu_community/blob/main/example/) - Browse complete code examples:
  * [TSP](https://github.com/qboson/kaiwu_community/blob/main/example/tsp_example.py)
  * [Knapsack](https://github.com/qboson/kaiwu_community/blob/main/example/knapsack_example.py)
  * [Graph Coloring](https://github.com/qboson/kaiwu_community/blob/main/example/graph_coloring_example.py)
  * [Max-Cut](https://github.com/qboson/kaiwu_community/blob/main/example/max_cut_example.py)

### Getting Help

* [Developer Community](https://kaiwu.qboson.com/portal.php) - Participate in community activities and connect with other developers
* [GitHub Issues](https://github.com/qboson/kaiwu_community/issues) - Submit issues or feature requests


### Example: Traveling Salesman Problem (TSP)

This example demonstrates how to solve the Traveling Salesman Problem using Kaiwu SDK Community, including the following steps:

* Build a TSP problem model using a distance matrix
* Define QUBO objective function and constraints
* Solve the model with a custom solver built on the base classes
* Validate the solution results

For the complete TSP example code, please see [example/tsp_example.py](https://github.com/qboson/kaiwu_community/blob/main/example/tsp_example.py).

For more detailed explanations, please refer to the [TSP Documentation](https://kaiwu-community.readthedocs.io/zh-cn/latest/source/getting_started/tsp.html).

---

## Application Scenarios

Kaiwu SDK is suitable for:

* **Combinatorial Optimization**: Traveling Salesman Problem (TSP), Knapsack Problem, Graph Coloring, Max-Cut
* **Machine Learning**: Feature Selection, Cluster Analysis, Model Compression
* **Quantum Computing Research**: QUBO Model Research, Solver Development, Quantum Algorithm Verification

---

## Contributing

Community contributions are welcome! 🎉

You can extend SDK functionality, such as new solver implementations, classical optimization algorithms, example programs, and documentation.

### Contribution Example

Quickly extend functionality by inheriting base classes:


```python
import numpy as np
import kaiwu

# Custom solver: inherit both base classes. QuboSolver converts the model to an
# Ising matrix and restores the variable values, IsingSolver drives the search
# through the _solve extension point.
class CustomSolver(kaiwu.core.IsingSolver, kaiwu.core.QuboSolver):
    def _solve(self, ising_matrix=None):
        # Return a (num_solutions, num_spins) array of spin configurations.
        # Here we just return the first configuration as a placeholder.
        return np.ones((1, ising_matrix.shape[0]))

# Modeling
x = kaiwu.core.ndarray((2,), "x", kaiwu.core.Binary)
qubo_model = kaiwu.core.QuboModel()
qubo_model.set_objective(-x[0] - 2 * x[1] + 3 * x[0] * x[1])

# Solving
solver = CustomSolver()
sol_dict, energy = solver.solve_qubo(qubo_model)
```

➡️ For detailed contribution guidelines, please refer to the [Contributing Guide](https://github.com/qboson/kaiwu_community/blob/main/CONTRIBUTING.md).

---

## License

This project is open-sourced under the **Apache License 2.0**. For details, please see the [LICENSE](https://github.com/qboson/kaiwu_community/blob/main/LICENSE) file.