# Python, Quarto (with its bundled Typst PDF engine), and every package come
# from .venv, pinned in uv.lock. These variables stop Quarto and Jupyter from
# picking up a Python or kernel installed elsewhere on the machine.

venv_python := justfile_directory() / if os_family() == "windows" { ".venv/Scripts/python.exe" } else { ".venv/bin/python" }
export QUARTO_PYTHON := venv_python
export JUPYTER_PATH := justfile_directory() / ".venv" / "share" / "jupyter"

# List available commands
default:
    @just --list

# Create .venv with the pinned Python and packages, and install pre-commit hooks
setup:
    uv sync --locked
    uv run --locked prek install --install-hooks

# Render the notebooks listed in _quarto.yml (those that need no house number) to output/notebooks/
render: setup
    uv run --locked quarto render

# Render one notebook. Usage: just render-one notebooks/metadata_analysis.qmd
render-one file: setup
    uv run --locked quarto render {{ file }}

# Live-preview the notebooks in a browser
preview: setup
    uv run --locked quarto preview

# Render a house's thermostat report to output/house_#####/. Usage: just thermostat-eda 52, or just thermostat-eda all
thermostat-eda house_id: setup
    @just _render-house {{ house_id }} eda

# Estimate a house's heating design load to output/house_#####/. Usage: just thermostat-design-load 52, or all instead of 52; options --exclude-anomalies and --exclude-small-samples
thermostat-design-load house_id *options: setup
    @just _render-house {{ house_id }} design_load {{ options }}

# Plot the R² of every house's design-load fit to output/figures/thermostat_design_load_r_squared.png; options as for thermostat-design-load
thermostat-design-load-r-squared *options: setup
    uv run --locked python -m figures.thermostat_design_load_r_squared {{ options }}

# Plot one house's 1R1C fit to output/figures/thermostat_design_load_fit.png; options --exclude-anomalies and, for a house with separate periods, --period before
thermostat-design-load-fit house_id *options: setup
    uv run --locked python -m figures.thermostat_design_load_fit {{ house_id }} {{ options }}

# Plot two days of one house's setpoint and indoor temperature, with the fitted night segments shaded, to output/figures/thermostat_data_selection.png; options --start YYYY-MM-DD and, for a house with separate periods, --period before
thermostat-data-selection house_id *options: setup
    uv run --locked python -m figures.thermostat_data_selection {{ house_id }} {{ options }}

# Plot monthly bill heat supply against ΔT with the balance point τ*, for one house, to output/figures/bill_threshold_fit.png; option --period before, for a house with separate periods
bill-threshold-fit house_id *options: setup
    uv run --locked python -m figures.bill_threshold_fit {{ house_id }} {{ options }}

# Plot the construction-year and floor-area histograms to output/figures/
metadata-histograms: setup
    uv run --locked python -m figures.metadata_histograms

# Plot the heating-output histogram and heating-type pie chart to output/figures/
heating-equipment: setup
    uv run --locked python -m figures.heating_equipment

# Map the IECC climate zones with each house's city to output/figures/climate_zone_map.png
climate-zone-map: setup
    uv run --locked python -m figures.climate_zone_map

# Pie chart of houses per IECC climate zone to output/figures/climate_zone_pie.png; pass --iecc 2015 for the 2015 zones
climate-zone-pie *options: setup
    uv run --locked python -m figures.climate_zone_pie {{ options }}

# Plot the number of participants at each study stage to output/figures/participant_progress.png
participant-progress: setup
    uv run --locked python -m figures.participant_progress

# Save all the paper figures, and their captions as LaTeX commands in captions.tex, to output/figures/. The numbers are the houses shown; the map is last because it needs a network connection
render-figures: participant-progress metadata-histograms heating-equipment climate-zone-pie (thermostat-data-selection "6") (thermostat-design-load-fit "1") thermostat-design-load-r-squared (bill-threshold-fit "27") climate-zone-map

# Render one house's utility-bill report to output/house_#####/. Usage: just bill-eda 1
bill-eda house_id: setup
    @just _render-bill {{ house_id }} eda

# Estimate a house's heating design load from its utility bills to output/house_#####/. Usage: just bill-design-load 1; options --exclude-small-samples and --shifted-dates
bill-design-load house_id *options: setup
    @just _render-bill {{ house_id }} design_load {{ options }}

# Plot the house, equipment, and design-load metadata to output/metadata_analysis.pdf
metadata-analysis: setup
    #!/usr/bin/env bash
    set -euo pipefail
    mkdir -p output
    uv run --locked quarto render notebooks/metadata_analysis.qmd --to typst --no-clean
    mv output/notebooks/metadata_analysis.pdf output/metadata_analysis.pdf
    rmdir output/notebooks 2>/dev/null || true
    echo ""
    echo "Done. The report is at: output/metadata_analysis.pdf"

# Render notebooks/thermostat/<notebook>.qmd per house; "all" renders every house, plus <notebook>_summary.qmd if it exists, and combines them into output/all_houses_<notebook>.pdf
_render-house house_id notebook *options:
    #!/usr/bin/env bash
    set -euo pipefail
    # Read by utils.design_load.RunOptions.
    export EXCLUDE_ANOMALIES=0 EXCLUDE_SMALL_SAMPLES=0
    for option in {{ options }}; do
        case "$option" in
            --exclude-anomalies) EXCLUDE_ANOMALIES=1 ;;
            --exclude-small-samples) EXCLUDE_SMALL_SAMPLES=1 ;;
            *)
                echo "Unknown option: $option (use --exclude-anomalies or --exclude-small-samples)" >&2
                exit 1
                ;;
        esac
    done
    # Houses with an envelope upgrade (utils/periods.py) get one design-load
    # report before it and one after; the other notebooks use the whole record.
    house_periods=""
    if [ "{{ notebook }}" = design_load ]; then
        house_periods=$(uv run --locked python -m utils.periods)
    fi
    # The names of a house's periods, or "-" for the whole record.
    periods_of() {
        local names
        names=$(awk -v id="$((10#$1))" '$1 == id { print $2 }' <<< "$house_periods")
        echo "${names:--}"
    }
    report_path() {
        local house suffix=""
        house="house_$(printf '%05d' "$((10#$1))")"
        [ "$2" = "-" ] || suffix="_$2"
        echo "output/$house/${house}_{{ notebook }}${suffix}.pdf"
    }
    # Explicit returns: errexit is off inside a function called from an `if`.
    render() {
        local report period="$2"
        report=$(report_path "$1" "$2")
        [ "$period" != "-" ] || period=""
        mkdir -p "$(dirname "$report")"
        HOUSE_ID=$1 PERIOD=$period uv run --locked quarto render notebooks/thermostat/{{ notebook }}.qmd --to typst --no-clean -M "subtitle:House $(printf '%05d' "$((10#$1))")${period:+ ($period)}" || return 1
        mv notebooks/thermostat/{{ notebook }}.pdf "$report" || return 1
        rm -rf output/notebooks/thermostat
    }
    if [ "{{ house_id }}" != "all" ]; then
        for period in $(periods_of "{{ house_id }}"); do
            render "{{ house_id }}" "$period"
            echo ""
            echo "Done. The report is at: $(report_path "{{ house_id }}" "$period")"
        done
        exit 0
    fi
    mkdir -p output/logs
    failed=()
    reports=()
    total=0
    for dir in data/thermostat/house_*/; do
        name=$(basename "$dir")
        id=$((10#${name#house_}))
        for period in $(periods_of "$id"); do
            total=$((total + 1))
            report=$(report_path "$id" "$period")
            run=$(basename "$report" .pdf)
            log="output/logs/$run.log"
            if render "$id" "$period" > "$log" 2>&1; then
                echo "$run: done"
                reports+=("$report")
            else
                echo "$run: FAILED (see $log)"
                failed+=("$run")
                rm -rf output/notebooks/thermostat
            fi
        done
    done
    echo ""
    echo "Rendered $((total - ${#failed[@]})) of $total reports to output/house_#####/."
    # A summary of the houses rendered in this run goes first in the combined PDF.
    summary=notebooks/thermostat/{{ notebook }}_summary.qmd
    if [ -f "$summary" ] && [ ${#reports[@]} -gt 0 ]; then
        ids=()
        for report in "${reports[@]}"; do
            name=$(basename "$(dirname "$report")")
            ids+=("$((10#${name#house_}))")
        done
        log="output/logs/summary_{{ notebook }}.log"
        if HOUSE_IDS="${ids[*]}" uv run --locked quarto render "$summary" --to typst --no-clean > "$log" 2>&1 \
            && mv notebooks/thermostat/{{ notebook }}_summary.pdf "output/all_houses_{{ notebook }}_summary.pdf"; then
            echo "Summary: done"
            reports=("output/all_houses_{{ notebook }}_summary.pdf" "${reports[@]}")
        else
            echo "Summary: FAILED (see $log)"
            failed+=("summary")
        fi
        rm -rf output/notebooks/thermostat
    fi
    if [ ${#reports[@]} -gt 0 ]; then
        uv run --locked python -m utils.merge_reports "output/all_houses_{{ notebook }}.pdf" "${reports[@]}"
    fi
    if [ ${#failed[@]} -gt 0 ]; then
        echo "Failed: ${failed[*]}"
        exit 1
    fi

# Render notebooks/bill/<notebook>.qmd for one house to output/house_#####/house_#####_bill_<notebook>.pdf; the design load of a house with separate periods gets one report per period
_render-bill house_id notebook *options:
    #!/usr/bin/env bash
    set -euo pipefail
    # Read by utils.design_load.RunOptions.
    export EXCLUDE_SMALL_SAMPLES=0 SHIFTED_DATES=0
    for option in {{ options }}; do
        case "$option" in
            --exclude-small-samples) EXCLUDE_SMALL_SAMPLES=1 ;;
            --shifted-dates) SHIFTED_DATES=1 ;;
            *)
                echo "Unknown option: $option (use --exclude-small-samples or --shifted-dates)" >&2
                exit 1
                ;;
        esac
    done
    number=$(printf '%05d' "$((10#{{ house_id }}))")
    # The names of the house's periods (utils/periods.py), or "-" for the whole
    # record. The EDA shows both periods in one report.
    periods="-"
    if [ "{{ notebook }}" = design_load ]; then
        periods=$(uv run --locked python -m utils.periods | awk -v id="$((10#{{ house_id }}))" '$1 == id { print $2 }')
    fi
    mkdir -p "output/house_$number"
    for period in ${periods:--}; do
        [ "$period" != "-" ] || period=""
        report="output/house_$number/house_${number}_bill_{{ notebook }}${period:+_$period}.pdf"
        HOUSE_ID={{ house_id }} PERIOD=$period uv run --locked quarto render notebooks/bill/{{ notebook }}.qmd --to typst --no-clean -M "subtitle:House $number${period:+ ($period)}"
        mv notebooks/bill/{{ notebook }}.pdf "$report"
        rm -rf output/notebooks/bill
        echo ""
        echo "Done. The report is at: $report"
    done

# List thermostat and weather files that don't follow the house's local clock (timezone in data/metadata/survey.csv). Usage: just check-clocks, or just check-clocks 64
check-clocks *house_ids: setup
    uv run --locked python -m utils.clock {{ house_ids }}

# Run code quality tools
check: setup
    echo "🚀 Checking lock file consistency with 'pyproject.toml'"
    uv lock --locked
    echo "🚀 Linting and formatting code"
    uv run prek run -a

# Delete built reports, Quarto's execution cache, and Ruff's cache
clean:
    rm -rf output .quarto .ruff_cache
