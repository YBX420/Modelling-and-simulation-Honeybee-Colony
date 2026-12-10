def plot_lyapunov(result):
    if result.get("cases"):
        fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.6), sharey=True, layout="constrained")
        protocol = result["followup_protocol"]
        reference_x = protocol["extended_years"] * 1.08
        for coupling, ax in zip(COUPLINGS, axes):
            for case, color in zip(
                (r for r in result["cases"] if r["coupling"] == coupling), plt.cm.tab10.colors
            ):
                years = [r["years"] for r in case["estimates"]]
                for i, style in enumerate(("-", "--")):
                    ax.plot(
                        years,
                        [r["exponents"][i] for r in case["estimates"]],
                        style,
                        color=color,
                        marker=".",
                    )
                if case["log_spectral_radius"] is not None:
                    ax.plot(reference_x, case["log_spectral_radius"], "s", mfc="none", mec=color, ms=5)
            ax.axhline(0, color=".4", ls=":")
            ax.set(
                title=coupling.replace("_", " ").title(),
                xlabel="Measurement window (years)",
                yscale="symlog",
            )
            ticks = [*protocol["measurement_years"], protocol["extended_years"], reference_x]
            ax.set_xticks(ticks, [*map(str, ticks[:-1]), "Jac."])
        axes[0].set_ylabel("Lyapunov exponent (per year)")
        fig.suptitle(
            f"After {protocol['warmup_years']} years of warm-up · solid 10⁻⁵ · dashed 10⁻⁶ · squares fixed-point exponents",
            fontsize=10,
        )
        show_figure(fig, "lyapunov")


plot_lyapunov(dynamics)
