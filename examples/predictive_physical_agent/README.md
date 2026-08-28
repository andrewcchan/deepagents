# Physical Phenomenon Prediction & Accuracy Agent

An example Deep Agent demonstrating how to **predict physical phenomena**, take optimization actions, **observe real-world physical outcomes**, and **quantify prediction accuracy**.

## Overview

This example covers two real-world physical decision domains:

1. **AC Precooling (`ac_precool`)**: Predicts indoor house thermal dynamics under solar heat load and electricity tariff structures. Precools the home when electricity rates are low (off-peak) to minimize air conditioning costs during peak tariff hours, then observes the actual indoor temperature and utility cost.
2. **Gas Price Optimization (`gas_price`)**: Predicts weekly fuel price cycle dynamics and vehicle tank consumption. Recommends the optimal day to fill up the tank, then observes actual pump prices and calculates prediction accuracy.

## Capabilities & Tools

- **`predict_physical_phenomenon`**: Models physical processes (thermodynamics / heat gain, price curves) to forecast outcomes and cost savings.
- **`simulate_action_and_observe`**: Simulates action execution in the environment and measures real-world physical feedback (incorporating environmental noise).
- **`calculate_prediction_accuracy`**: Calculates prediction accuracy metrics: Mean Absolute Error (MAE), Root Mean Squared Error (RMSE), and Overall Accuracy Percentage.

## Setup & Running

From the workspace root or example directory:

```bash
# Direct Evaluation (Runs simulation and accuracy metrics without LLM calls)
uv run --project libs/deepagents python examples/predictive_physical_agent/predictive_physical_agent.py --domain ac_precool --eval-only
uv run --project libs/deepagents python examples/predictive_physical_agent/predictive_physical_agent.py --domain gas_price --eval-only

# Run with LLM Agent
uv run --project libs/deepagents python examples/predictive_physical_agent/predictive_physical_agent.py --domain ac_precool --model anthropic:claude-sonnet-4-6
```

## Running Tests

```bash
uv run --project libs/deepagents pytest examples/predictive_physical_agent/tests/
```
