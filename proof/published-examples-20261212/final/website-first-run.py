from agentguard import BudgetExceeded, BudgetGuard

budget = BudgetGuard(max_calls=3)

for step in range(1, 6):
    try:
        budget.consume(calls=1)
    except BudgetExceeded:
        print(f"Stopped before operation {step}.")
        break
    print(f"Operation {step} allowed.")