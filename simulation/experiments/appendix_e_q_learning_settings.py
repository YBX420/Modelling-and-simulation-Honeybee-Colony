display(
    Markdown(
        f"Full training uses {RL['sizes']['full']['rounds']} rounds on {RL['train_draws']} scenarios. "
        f"The discount per inspection is {RL['discount']}, with a treatment cost of {RL['pulse_cost']}."
    )
)
plot_rl_policy()
