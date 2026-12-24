"""Funnel of participants at each stage of the study.

Saves ``output/figures/participant_progress.png``. Run with
``just participant-progress``.

"Data received" counts the houses with a thermostat folder in
``data/thermostat/`` and/or a ``data.csv`` in ``data/utility_bill/``, marked
with an asterisk; the caption's note gives how many have both, thermostat data
only, and bill data only. The other stages are
counts from the study's recruitment records.
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon

from utils.style import (
    FUNNEL_COLOR,
    FUNNEL_CONNECTOR_ALPHA,
    FUNNEL_LABEL_COLOR,
    TICK_SIZE,
    WIDE,
    apply_style,
)
from utils.utils import project_root, save_caption

OUTPUT = project_root() / "output" / "figures" / "participant_progress.png"

# Counts from the study's recruitment records.
OUTREACH = 5000  # more than
INTEREST_SURVEYS = 316
CONSENT_FORMS = 103
HOUSING_SURVEYS = 87
MANUAL_J = 71

BAR_THICKNESS = 0.8


def house_ids(folder: str, required_file: str | None = None) -> set[int]:
    """House numbers with a ``house_#####`` folder (holding ``required_file``)."""
    root = project_root() / "data" / folder
    return {
        int(path.name.removeprefix("house_"))
        for path in root.glob("house_*")
        if path.is_dir() and (required_file is None or (path / required_file).is_file())
    }


def main() -> None:
    thermostat = house_ids("thermostat")
    bill = house_ids("utility_bill", "data.csv")
    received = thermostat | bill
    stages = [
        ("Interest survey received", f"{INTEREST_SURVEYS}", INTEREST_SURVEYS),
        ("Consent form signed", f"{CONSENT_FORMS}", CONSENT_FORMS),
        ("Housing characteristics survey", f"{HOUSING_SURVEYS}", HOUSING_SURVEYS),
        ("Data received", f"{len(received)}*", len(received)),
        ("Manual J", f"{MANUAL_J}", MANUAL_J),
    ]

    apply_style()
    figure, axis = plt.subplots(figsize=WIDE)
    widest = max(value for _, _, value in stages)
    y = list(range(len(stages)))[::-1]
    for (_, label, value), level in zip(stages, y, strict=True):
        axis.barh(
            level,
            value,
            left=-value / 2,
            height=BAR_THICKNESS,
            color=FUNNEL_COLOR,
            linewidth=0,
        )
        axis.text(
            0,
            level,
            label,
            fontsize=TICK_SIZE,
            color="black",
            horizontalalignment="center",
            verticalalignment="center",
        )
    # Connectors from each bar's bottom edge to the next bar's top edge.
    half = BAR_THICKNESS / 2
    for (_, _, upper), (_, _, lower), level in zip(stages, stages[1:], y, strict=False):
        axis.add_patch(
            Polygon(
                [
                    (-upper / 2, level - half),
                    (upper / 2, level - half),
                    (lower / 2, level - 1 + half),
                    (-lower / 2, level - 1 + half),
                ],
                closed=True,
                facecolor=FUNNEL_COLOR,
                alpha=FUNNEL_CONNECTOR_ALPHA,
                linewidth=0,
            )
        )

    axis.set_yticks(
        y, [name for name, _, _ in stages], fontsize=TICK_SIZE, color=FUNNEL_LABEL_COLOR
    )
    axis.set_xlim(-widest / 2 * 1.02, widest / 2 * 1.02)
    axis.set_ylim(-0.6, len(stages) - 0.4)
    axis.xaxis.set_visible(False)
    axis.grid(visible=False)
    for side in ("top", "right", "bottom", "left"):
        axis.spines[side].set_visible(False)
    axis.tick_params(axis="y", length=0)

    figure.tight_layout()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(OUTPUT)
    plt.close(figure)
    print(f"Saved {OUTPUT.relative_to(project_root())}")

    both = len(thermostat & bill)
    save_caption(
        OUTPUT,
        f"From an outreach of more than {OUTREACH:,} people, {INTEREST_SURVEYS} "
        f"responded with interest. Of the {INTEREST_SURVEYS}, we selected "
        f"{CONSENT_FORMS} to join the study and {MANUAL_J} completed the entire "
        "process. *Houses with "
        f"thermostat data, utility-bill data, or both: {both} with both, "
        f"{len(thermostat - bill)} with thermostat data only, and "
        f"{len(bill - thermostat)} with bill data only.",
    )


if __name__ == "__main__":
    main()
