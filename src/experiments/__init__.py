"""Public command-line entry points for the research pipeline.

Each module here is a thin forwarder. It hands its arguments, unchanged, to the existing command-line
entry point of the implementation (`src.run_session1` ... `src.run_session8`), so defaults, exit codes,
output locations and execution gates are exactly those of the implementation. No model, metric or
evaluation logic is defined in this package.

Modules:

    prepare_data            FD001 data preparation                          (run_session1)
    run_benchmark           baselines and the experiment engine             (run_session2)
    run_classical_models    random forest, gradient boosting, sensor ranks  (run_session3)
    run_deep_learning       LSTM/GRU, CNN/TCN, Transformer                  (run_session4/5/6)
    run_sensor_reduction    sensor-budget x architecture study, FD001       (run_session7)
    run_generalization      FD001-to-FD003 transfer and error analysis      (run_session8)

Run `python -m src.experiments.<module> --help` for the options. See docs/experiments.md for what each
command does, which of them write to tracked files, and which need explicit authorization.
"""
