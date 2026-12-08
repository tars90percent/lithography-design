"""Training environment on top of the EUV scanner error budgets.

euvds/gym/plant.py             the machine: hidden state, forward model, sensors, fault library
euvds/gym/tasks_diagnose.py    diagnosis and repair (component and machine level)
euvds/gym/tasks_experiment.py  experiment design: which measurement to buy before diagnosing
euvds/gym/tasks_budget.py      budget closure: which design changes make the budgets close
euvds/gym/tasks_production.py  production: hold the machine in spec under drift, schedule maintenance
euvds/gym/tasks_review.py      design review: find planted defects in a budget document
euvds/gym/agents.py            random, greedy, oracle and the learners
euvds/gym/curriculum.py        the stages, the baselines and the training loop
euvds/gym/run_gym.py           command line: train, evaluate, write results and figures
euvds/gym/verify_gym.py        self-checks
euvds/gym/linear_policy_experiment.py   the linear production policy that was tried first and abandoned
"""
